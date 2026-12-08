using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace LostEth
{
    /// <summary>
    /// The landfill. A field of half-metre columns, each with a height. The piece on top of a column is decided by a
    /// hash of where it is and how deep, so the heap holds millions of pieces without storing any of them. Taking a
    /// piece lowers its column, and anything steeper than the slope limit slides in. The tops are drawn with GPU
    /// instancing; under them lies a ground mesh that is also what you walk on.
    /// </summary>
    [DefaultExecutionOrder(-50)]
    public class Heap : MonoBehaviour
    {
        public static Heap I;
        public const float Cell = .5f;
        public const int W = 320, D = 256, CS = 32, CW = W / CS, CD = D / CS;
        public static readonly Vector3 Origin = new Vector3(-80, 0, 2);
        public const float Bottom = -Defs.Floor;
        /// <summary>Neighbouring columns never differ by more than this, so every slope can be walked up.</summary>
        public const float Slope = .42f;

        public float[] h;
        public uint Seed = 1;
        public long Left, Start;
        public static float ViewDistance = 110, Detail = 1;
        public Material PieceMat, GroundMat;

        struct Inst
        {
            public Vector4 a; // position, yaw
            public Vector4 b; // tilt x, tilt z, scale, flags
        }
        Inst[] inst;
        short[] defOf;
        GraphicsBuffer instBuf, visBuf;
        uint[] vis;
        // WebGL 2 and OpenGL ES (older Android phones) have no structured buffers in the shader the heap uses: there the
        // pieces go up in float textures instead (see Heap.shader)
        static bool? texMode;
        static bool TexMode => texMode ??= !SystemInfo.supportsComputeShaders ||
                                           SystemInfo.graphicsDeviceType == UnityEngine.Rendering.GraphicsDeviceType.OpenGLES3;
        const int TexW = 4096; // one chunk (CS * CS * 2 pieces, two texels each) is exactly one row
        Texture2D instTex, visTex;
        float[] visF;
        readonly List<Texture2D> rowTex = new List<Texture2D>();
        readonly bool[] dirtyMesh = new bool[CW * CD], dirtyInst = new bool[CW * CD];
        readonly List<int>[,] lists = new List<int>[CW * CD, 2];
        readonly Mesh[] meshes = new Mesh[CW * CD];
        readonly MeshCollider[] cols = new MeshCollider[CW * CD];
        bool anyInst = true, uploadAll = true;
        int hot = -1;
        /// <summary>Things that were put somewhere on purpose: the wallet, trophies.</summary>
        public readonly Dictionary<int, (float y, string def)> Planted = new Dictionary<int, (float, string)>();

        public event Action<int, PieceDef> Taken;

        void Awake()
        {
            I = this;
            h = new float[W * D];
            inst = new Inst[W * D * 2];
            defOf = new short[W * D * 2];
            for (int c = 0; c < CW * CD; c++)
                for (int k = 0; k < 2; k++) lists[c, k] = new List<int>();
        }

        // ---- shape ------------------------------------------------------------------------------
        /// <summary>A fresh landfill: gentle mounds, a ramp of rubbish up to the deck, and a valley to the sea.</summary>
        public void Generate(uint seed)
        {
            Seed = seed;
            Planted.Clear();
            var rng = new System.Random((int)seed);
            float ox = rng.Next(1000), oz = rng.Next(1000);
            for (int z = 0; z < D; z++)
                for (int x = 0; x < W; x++)
                {
                    var p = Pos(x, z);
                    float n = Mathf.PerlinNoise(ox + p.x * .022f, oz + p.z * .022f);
                    float n2 = Mathf.PerlinNoise(ox + 50 + p.x * .07f, oz + p.z * .07f);
                    float mound = Mathf.Max(0, n - .42f) * 16 + n2 * .7f;
                    // flush with the deck along the near edge, rising into the far piles
                    float edge = Mathf.SmoothStep(0, 1, (p.z - 2) / 26);
                    float far = Mathf.SmoothStep(0, 1, (p.z - 60) / 60) * 5;
                    float side = Mathf.SmoothStep(0, 1, (Mathf.Abs(p.x) - 55) / 25) * 4;
                    h[x + z * W] = -.15f + edge * (mound + far + side);
                }
            Relax();
            Start = Left = Count();
            // your wallet: deep in the old harbour, somewhere you will have to go looking
            int wx = 40 + rng.Next(W - 80), wz = 90 + rng.Next(D - 110);
            Planted[wx + wz * W] = (Bottom + 2.2f + (float)rng.NextDouble() * 2.5f, "HardWallet");
            Rebuild();
        }
        public void Load(float[] heights, uint seed, long left, long start, Dictionary<int, (float, string)> planted)
        {
            Seed = seed;
            Array.Copy(heights, h, h.Length);
            Left = left;
            Start = start;
            Planted.Clear();
            foreach (var kv in planted) Planted[kv.Key] = kv.Value;
            Rebuild();
        }
        void Relax()
        {
            for (int it = 0; it < 6; it++)
                for (int i = 0; i < h.Length; i++) Settle(i, false);
        }
        long Count()
        {
            double s = 0;
            var mt = new float[Defs.Layers];
            for (int l = 0; l < Defs.Layers; l++) mt[l] = Defs.MeanThick(l);
            foreach (float y in h)
            {
                float top = y;
                for (int l = Defs.Layers - 1; l >= 0; l--)
                {
                    float a = -(l == Defs.Layers - 1 ? Defs.Floor : Defs.LayerTop[l + 1]), b = l == 0 ? top : Mathf.Min(top, -Defs.LayerTop[l]);
                    if (b > a) s += (b - a) / mt[l];
                }
            }
            return (long)s;
        }

        public static Vector3 Pos(int x, int z) => Origin + new Vector3((x + .5f) * Cell, 0, (z + .5f) * Cell);
        public static bool Inside(Vector3 p) => p.x >= Origin.x && p.z >= Origin.z && p.x < Origin.x + W * Cell && p.z < Origin.z + D * Cell;
        public static int At(Vector3 p)
        {
            int x = Mathf.FloorToInt((p.x - Origin.x) / Cell), z = Mathf.FloorToInt((p.z - Origin.z) / Cell);
            return x < 0 || z < 0 || x >= W || z >= D ? -1 : x + z * W;
        }
        public static Vector3 Centre(int c) => Pos(c % W, c / W);
        public float Height(int c) => h[c];
        /// <summary>The smoothed surface you walk on.</summary>
        public float Ground(Vector3 p)
        {
            float fx = (p.x - Origin.x) / Cell - .5f, fz = (p.z - Origin.z) / Cell - .5f;
            int x0 = Mathf.Clamp(Mathf.FloorToInt(fx), 0, W - 1), z0 = Mathf.Clamp(Mathf.FloorToInt(fz), 0, D - 1);
            int x1 = Mathf.Min(x0 + 1, W - 1), z1 = Mathf.Min(z0 + 1, D - 1);
            float tx = Mathf.Clamp01(fx - x0), tz = Mathf.Clamp01(fz - z0);
            return Mathf.Lerp(Mathf.Lerp(h[x0 + z0 * W], h[x1 + z0 * W], tx), Mathf.Lerp(h[x0 + z1 * W], h[x1 + z1 * W], tx), tz);
        }
        public static float Depth(float y) => Mathf.Max(0, -y);
        public static int Layer(float y) => Defs.LayerAt(Depth(y));

        // ---- what lies where --------------------------------------------------------------------
        static uint Hash(uint a, uint b)
        {
            uint s = a * 747796405u + b * 2891336453u + 0x9E3779B9u;
            s = ((s >> (int)((s >> 28) + 4)) ^ s) * 277803737u;
            return (s >> 22) ^ s;
        }
        /// <summary>A piece's own shade seed (0-255) from where it lies, so it keeps its look once picked up.</summary>
        public static uint Shade(Vector3 p) => Hash((uint)Mathf.RoundToInt(p.x * 64) * 73856093u ^ (uint)Mathf.RoundToInt(p.z * 64) * 19349663u,
                                                     (uint)Mathf.RoundToInt(p.y * 64)) & 255u;
        static float U(uint h) => (h & 0xFFFFFF) / 16777216f;
        uint Key(int c, float y) => Hash((uint)c ^ Seed * 0x45d9f3b, (uint)Mathf.FloorToInt((y + 64) * 10));

        public struct Top
        {
            public PieceDef def;
            public bool gold;
            public Vector3 pos;
            public Quaternion rot;
            public float scale;
        }
        /// <summary>The piece lying on top of column c right now.</summary>
        public Top TopOf(int c)
        {
            float y = h[c];
            uint k = Key(c, y);
            PieceDef d;
            if (Planted.TryGetValue(c, out var pl) && y <= pl.y + .3f) d = Defs.Get(pl.def);
            else d = Defs.Pick(Layer(y - .05f), U(k));
            uint k2 = Hash(k, 7);
            var t = new Top { def = d, gold = d.value > 0 && !d.Keep && U(k2) < GoldChance };
            var cp = Centre(c);
            float jx = (U(Hash(k, 1)) - .5f) * .22f, jz = (U(Hash(k, 2)) - .5f) * .22f;
            t.rot = Quaternion.Euler((U(Hash(k, 3)) - .5f) * 50, U(Hash(k, 4)) * 360, (U(Hash(k, 5)) - .5f) * 50);
            t.scale = .92f + U(Hash(k, 6)) * .16f;
            float half = d.Box.extents.y * t.scale;
            t.pos = new Vector3(cp.x + jx, y - half * .35f + .04f, cp.z + jz);
            return t;
        }
        public static float GoldChance = 1 / 350f;

        // ---- digging ----------------------------------------------------------------------------
        /// <summary>Take the top piece of a column. The column drops and anything too steep around it slides.</summary>
        public Top Take(int c)
        {
            var t = TopOf(c);
            if (Planted.TryGetValue(c, out var pl) && h[c] <= pl.y + .3f) Planted.Remove(c);
            float th = Mathf.Max(t.def.thick, .025f);
            h[c] = Mathf.Max(Bottom, h[c] - th);
            Left = Math.Max(0, Left - 1);
            Touch(c);
            Settle(c, true);
            Taken?.Invoke(c, t.def);
            return t;
        }
        /// <summary>Whether there is anything left to take here.</summary>
        public bool Empty(int c) => h[c] <= Bottom + .01f;
        /// <summary>Put a piece back into the heap (a resting loose piece far from anyone).</summary>
        public void Absorb(int c, PieceDef d)
        {
            h[c] = Mathf.Min(h[c] + d.thick, 30);
            Left++;
            Touch(c);
            Settle(c, true);
        }
        /// <summary>Take a whole sphere out of the heap at once (black holes and The Merge). Returns the pieces.</summary>
        public int Carve(Vector3 centre, float r, List<PieceDef> got, int cap = 100000, float lowest = -Defs.Floor)
        {
            int n = 0;
            int cx = Mathf.FloorToInt((centre.x - Origin.x) / Cell), cz = Mathf.FloorToInt((centre.z - Origin.z) / Cell), R = Mathf.CeilToInt(r / Cell);
            for (int z = Mathf.Max(0, cz - R); z <= Mathf.Min(D - 1, cz + R); z++)
                for (int x = Mathf.Max(0, cx - R); x <= Mathf.Min(W - 1, cx + R); x++)
                {
                    int c = x + z * W;
                    var p = Pos(x, z);
                    float dx = p.x - centre.x, dz = p.z - centre.z, d2 = dx * dx + dz * dz;
                    if (d2 > r * r) continue;
                    float floor = Mathf.Max(Mathf.Max(Bottom, lowest), centre.y - Mathf.Sqrt(r * r - d2));
                    int guard = 0;
                    while (h[c] > floor + .01f && n < cap && guard++ < 400)
                    {
                        var t = TopOf(c);
                        if (Planted.TryGetValue(c, out var pl) && h[c] <= pl.y + .3f) Planted.Remove(c);
                        h[c] = Mathf.Max(Bottom, h[c] - Mathf.Max(t.def.thick, .025f));
                        got?.Add(t.def);
                        n++;
                    }
                    Touch(c);
                }
            Left = Math.Max(0, Left - n);
            for (int z = Mathf.Max(0, cz - R - 1); z <= Mathf.Min(D - 1, cz + R + 1); z++)
                for (int x = Mathf.Max(0, cx - R - 1); x <= Mathf.Min(W - 1, cx + R + 1); x++)
                    Settle(x + z * W, true);
            return n;
        }

        /// <summary>Test helper: a stable cone-shaped pit down to <paramref name="y"/> (walls just under the slope limit).</summary>
        public void Pit(Vector3 centre, float r, float y)
        {
            float k = Slope / Cell * .95f;
            for (int z = 0; z < D; z++)
                for (int x = 0; x < W; x++)
                {
                    var p = Pos(x, z);
                    float d = new Vector2(p.x - centre.x, p.z - centre.z).magnitude;
                    float target = Mathf.Max(Bottom, y + Mathf.Max(0, d - r) * k);
                    int c = x + z * W;
                    if (h[c] <= target) continue;
                    Left = Math.Max(0, Left - (long)((h[c] - target) * 40));
                    h[c] = target;
                    Touch(c);
                }
        }

        readonly Queue<int> slide = new Queue<int>();
        readonly HashSet<int> queued = new HashSet<int>();
        /// <summary>Let the neighbours of a column slide into it until nothing is steeper than the slope limit.</summary>
        void Settle(int c0, bool spread)
        {
            slide.Enqueue(c0);
            queued.Add(c0);
            int guard = 0;
            while (slide.Count > 0 && guard++ < 6000)
            {
                int c = slide.Dequeue();
                queued.Remove(c);
                int x = c % W, z = c / W;
                for (int i = 0; i < 4; i++)
                {
                    int nx = x + (i == 0 ? 1 : i == 1 ? -1 : 0), nz = z + (i == 2 ? 1 : i == 3 ? -1 : 0);
                    if (nx < 0 || nz < 0 || nx >= W || nz >= D) continue;
                    int n = nx + nz * W;
                    float d = h[n] - h[c];
                    if (d > Slope)
                    {
                        float m = (d - Slope) * .5f + .01f;
                        h[n] -= m;
                        h[c] += m;
                        if (spread)
                        {
                            Touch(n);
                            Touch(c);
                            if (m > .12f) Slid?.Invoke(n, c, m);
                        }
                        if (!queued.Contains(n) && spread)
                        {
                            slide.Enqueue(n);
                            queued.Add(n);
                        }
                        if (!queued.Contains(c))
                        {
                            slide.Enqueue(c);
                            queued.Add(c);
                        }
                    }
                }
            }
            slide.Clear();
            queued.Clear();
        }
        /// <summary>Rubbish slid from one column to another, enough to be worth a sound and some dust.</summary>
        public event Action<int, int, float> Slid;

        void Touch(int c)
        {
            int x = c % W, z = c / W;
            int ch = x / CS + z / CS * CW;
            dirtyInst[ch] = true;
            dirtyMesh[ch] = true;
            anyInst = true;
            // the ground mesh's corners are shared with the next chunk
            if (x % CS == 0 && x > 0) dirtyMesh[ch - 1] = true;
            if (z % CS == 0 && z > 0) dirtyMesh[ch - CW] = true;
            if (x % CS == 0 && z % CS == 0 && x > 0 && z > 0) dirtyMesh[ch - CW - 1] = true;
        }
        /// <summary>The column the player is looking at, drawn with a highlight.</summary>
        public void Hot(int c)
        {
            if (c == hot) return;
            if (hot >= 0) Touch(hot);
            hot = c;
            if (c >= 0) Touch(c);
        }

        // ---- building the ground meshes -----------------------------------------------------------
        void Rebuild()
        {
            for (int ch = 0; ch < CW * CD; ch++)
            {
                dirtyMesh[ch] = dirtyInst[ch] = true;
                if (!meshes[ch])
                {
                    var go = new GameObject("Heap " + ch) { layer = gameObject.layer };
                    go.transform.parent = transform;
                    go.isStatic = false;
                    var m = meshes[ch] = new Mesh { name = "heap" + ch };
                    m.MarkDynamic();
                    go.AddComponent<MeshFilter>().sharedMesh = m;
                    var r = go.AddComponent<MeshRenderer>();
                    r.sharedMaterial = GroundMat;
                    r.shadowCastingMode = ShadowCastingMode.On;
                    cols[ch] = go.AddComponent<MeshCollider>();
                    cols[ch].sharedMaterial = Refs.Rubble;
                }
            }
            anyInst = true;
            uploadAll = true;
        }
        Vector3[] verts;
        Vector3[] norms;
        Vector2[] uvs;
        Color[] tints;
        int[] tris;
        void BuildMesh(int ch)
        {
            const int N = CS + 1;
            if (verts == null)
            {
                verts = new Vector3[N * N];
                norms = new Vector3[N * N];
                uvs = new Vector2[N * N];
                tints = new Color[N * N];
                tris = new int[CS * CS * 6];
                int t = 0;
                for (int z = 0; z < CS; z++)
                    for (int x = 0; x < CS; x++)
                    {
                        int i = x + z * N;
                        tris[t++] = i;
                        tris[t++] = i + N;
                        tris[t++] = i + 1;
                        tris[t++] = i + 1;
                        tris[t++] = i + N;
                        tris[t++] = i + N + 1;
                    }
            }
            int bx = ch % CW * CS, bz = ch / CW * CS;
            for (int z = 0; z < N; z++)
                for (int x = 0; x < N; x++)
                {
                    int gx = bx + x, gz = bz + z;
                    // a corner is the average of the columns around it
                    float s = 0;
                    int n = 0;
                    for (int dz = -1; dz <= 0; dz++)
                        for (int dx = -1; dx <= 0; dx++)
                        {
                            int cx = gx + dx, cz = gz + dz;
                            if (cx < 0 || cz < 0 || cx >= W || cz >= D) continue;
                            s += h[cx + cz * W];
                            n++;
                        }
                    float y = s / Mathf.Max(1, n) - .06f;
                    var p = Origin + new Vector3(gx * Cell, y, gz * Cell);
                    verts[x + z * N] = p;
                    uvs[x + z * N] = new Vector2(p.x, p.z);
                    float depth = Depth(y);
                    int l = Defs.LayerAt(depth);
                    float f = l < Defs.Layers - 1 ? Mathf.InverseLerp(Defs.LayerTop[l + 1] - 1, Defs.LayerTop[l + 1], depth) : 0;
                    var tint = Color.Lerp(Defs.LayerTint[l], Defs.LayerTint[Mathf.Min(l + 1, Defs.Layers - 1)], f);
                    tint.a = Mathf.Clamp01(depth / Defs.Floor);
                    tints[x + z * N] = tint;
                }
            for (int z = 0; z < N; z++)
                for (int x = 0; x < N; x++)
                {
                    float hl = verts[Mathf.Max(0, x - 1) + z * N].y, hr = verts[Mathf.Min(N - 1, x + 1) + z * N].y;
                    float hd = verts[x + Mathf.Max(0, z - 1) * N].y, hu = verts[x + Mathf.Min(N - 1, z + 1) * N].y;
                    norms[x + z * N] = new Vector3(hl - hr, 2 * Cell, hd - hu).normalized;
                }
            var m = meshes[ch];
            m.vertices = verts;
            m.normals = norms;
            m.uv = uvs;
            m.colors = tints;
            if (m.GetIndexCount(0) == 0) m.triangles = tris;
            m.RecalculateBounds();
            cols[ch].sharedMesh = null;
            cols[ch].sharedMesh = m;
        }

        // ---- instances --------------------------------------------------------------------------
        void BuildInst(int ch)
        {
            for (int k = 0; k < 2; k++) lists[ch, k].Clear();
            int bx = ch % CW * CS, bz = ch / CW * CS;
            int b = ch * CS * CS;
            for (int z = 0; z < CS; z++)
                for (int x = 0; x < CS; x++)
                {
                    int c = bx + x + (bz + z) * W, s = (b + x + z * CS) * 2;
                    if (Empty(c))
                    {
                        defOf[s] = defOf[s + 1] = -1;
                        continue;
                    }
                    var t = TopOf(c);
                    var q = t.rot.eulerAngles;
                    uint fl = (t.gold ? 1u : 0) | (c == hot ? 2u : 0) | Shade(t.pos) << 2;
                    inst[s].a = new Vector4(t.pos.x, t.pos.y, t.pos.z, t.rot.eulerAngles.y * Mathf.Deg2Rad);
                    inst[s].b = new Vector4(Ang(q.x), Ang(q.z), t.scale, fl);
                    defOf[s] = (short)t.def.id;
                    lists[ch, 0].Add(s);
                    // a smaller piece half-buried next to it, to make the pile look packed
                    uint k = Hash(Key(c, h[c] - .2f), 99);
                    var fd = Defs.Pick(Layer(h[c] - .25f), U(k));
                    if (fd.Keep || fd.thick > .35f)
                    {
                        defOf[s + 1] = -1;
                        continue;
                    }
                    var cp = Centre(c);
                    float a = U(Hash(k, 1)) * 6.283f;
                    inst[s + 1].a = new Vector4(cp.x + Mathf.Cos(a) * .2f, h[c] - fd.Box.extents.y * .6f, cp.z + Mathf.Sin(a) * .2f, U(Hash(k, 2)) * 6.283f);
                    inst[s + 1].b = new Vector4((U(Hash(k, 3)) - .5f) * 1.4f, (U(Hash(k, 4)) - .5f) * 1.4f, .9f, (Hash(k, 6) & 255u) << 2);
                    defOf[s + 1] = (short)fd.id;
                    lists[ch, 1].Add(s + 1);
                }
        }
        static float Ang(float d) => (d > 180 ? d - 360 : d) * Mathf.Deg2Rad;

        // ---- drawing ----------------------------------------------------------------------------
        // three bands of detail: full meshes up close, half beyond 16 m, a fifth beyond 34 m (where only the top layer shows)
        const int Bands = 3;
        readonly List<int>[] band = { new List<int>(), new List<int>(), new List<int>() };
        int[] starts, counts, cursor;
        Vector3 lastCam = Vector3.one * 1e6f;
        Quaternion lastRot;
        MaterialPropertyBlock mpb;
        MaterialPropertyBlock[] mpbs;
        public int Drawn { get; private set; }
        /// <summary>Pieces and triangles in each band of detail last frame (for the test bot).</summary>
        public void Reupload() { uploadAll = true; anyInst = true; for (int ch = 0; ch < CW * CD; ch++) dirtyInst[ch] = true; }
        public string Debug(Vector3 p)
        {
            int c = At(p);
            if (c < 0) return "outside";
            var t = TopOf(c);
            int x = c % W, z = c / W, ch = x / CS + z / CS * CW, s = (ch * CS * CS + x % CS + z % CS * CS) * 2;
            return $"c={c} h={h[c]:0.00} top={t.def.name} pos={t.pos} def0={defOf[s]} inst0={inst[s].a} in0={lists[ch, 0].Contains(s)} def1={defOf[s + 1]} dirty={dirtyInst[ch]} mesh={(t.def.Mesh ? t.def.Mesh.name : "null")}";
        }
        public string Stat()
        {
            if (counts == null) return "no draw yet";
            int T = Defs.All.Count;
            var o = "";
            for (int b = 0; b < Bands; b++)
            {
                long n = 0, tr = 0;
                for (int t = 0; t < T; t++)
                {
                    var m = Defs.All[t].Lod(b);
                    n += counts[b * T + t];
                    tr += counts[b * T + t] * (m ? (long)m.GetIndexCount(0) / 3 : 0);
                }
                o += $"{(b == 0 ? "near" : b == 1 ? "mid" : "far")} {n} pieces {tr / 1e6:0.0}M tris  ";
            }
            return o;
        }

        void LateUpdate()
        {
            int meshBudget = 6;
            for (int ch = 0; ch < CW * CD && meshBudget > 0; ch++)
                if (dirtyMesh[ch])
                {
                    dirtyMesh[ch] = false;
                    BuildMesh(ch);
                    meshBudget--;
                }
            var cam = Camera.main;
            if (!cam || PieceMat == null) return;
            if (vis == null)
            {
                if (TexMode)
                {
                    instTex = Tex(TexW, inst.Length * 2 / TexW, TextureFormat.RGBAFloat);
                    visTex = Tex(TexW, inst.Length / TexW, TextureFormat.RFloat);
                    visF = new float[inst.Length];
                }
                else
                {
                    instBuf = new GraphicsBuffer(GraphicsBuffer.Target.Structured, inst.Length, 32);
                    visBuf = new GraphicsBuffer(GraphicsBuffer.Target.Structured, inst.Length, 4);
                }
                vis = new uint[inst.Length];
                mpb = new MaterialPropertyBlock();
                starts = new int[Defs.All.Count * Bands];
                counts = new int[Defs.All.Count * Bands];
            }
            bool moved = (cam.transform.position - lastCam).sqrMagnitude > 4 || Quaternion.Angle(cam.transform.rotation, lastRot) > 12;
            if (anyInst)
            {
                anyInst = false;
                int rows = 0;
                bool rowCopy = TexMode && (SystemInfo.copyTextureSupport & CopyTextureSupport.Basic) != 0;
                for (int ch = 0; ch < CW * CD; ch++)
                    if (dirtyInst[ch])
                    {
                        dirtyInst[ch] = false;
                        BuildInst(ch);
                        if (uploadAll) continue;
                        if (!TexMode) instBuf.SetData(inst, ch * CS * CS * 2, ch * CS * CS * 2, CS * CS * 2);
                        else if (rowCopy && rows < 12)
                        {
                            // copy just this chunk's row through a one-row texture
                            if (rows == rowTex.Count) rowTex.Add(Tex(TexW, 1, TextureFormat.RGBAFloat));
                            var r = rowTex[rows++];
                            r.SetPixelData(inst, 0, ch * CS * CS * 2);
                            r.Apply(false);
                            Graphics.CopyTexture(r, 0, 0, 0, 0, TexW, 1, instTex, 0, 0, 0, ch);
                        }
                        else uploadAll = true;
                    }
                if (uploadAll)
                {
                    if (TexMode)
                    {
                        instTex.SetPixelData(inst, 0);
                        instTex.Apply(false);
                    }
                    else instBuf.SetData(inst);
                    uploadAll = false;
                }
                moved = true;
            }
            if (moved)
            {
                lastCam = cam.transform.position;
                lastRot = cam.transform.rotation;
                Cull(cam);
            }
            Draw(cam);
        }

        readonly Plane[] planes = new Plane[6];
        void Cull(Camera cam)
        {
            foreach (var l in band) l.Clear();
            GeometryUtility.CalculateFrustumPlanes(cam.projectionMatrix * cam.worldToCameraMatrix, planes);
            // widen the view a little so turning doesn't show empty chunks for a frame
            for (int i = 0; i < 4; i++) planes[i].distance += 6;
            var cp = cam.transform.position;
            float midD = 16 * Detail, farD = 34 * Detail;
            for (int ch = 0; ch < CW * CD; ch++)
            {
                var min = Origin + new Vector3(ch % CW * CS * Cell, Bottom - 2, ch / CW * CS * Cell);
                var b = new Bounds();
                b.SetMinMax(min, min + new Vector3(CS * Cell, 44, CS * Cell));
                float d = Mathf.Sqrt(b.SqrDistance(cp));
                if (d > ViewDistance || !GeometryUtility.TestPlanesAABB(planes, b)) continue;
                band[d < midD ? 0 : d < farD ? 1 : 2].Add(ch);
            }
            // a counting sort: how many of each kind in each band, where each starts, then drop every piece in its place
            int T = Defs.All.Count;
            Array.Clear(counts, 0, counts.Length);
            for (int bd = 0; bd < Bands; bd++)
                foreach (int ch in band[bd])
                    for (int k = 0; k < (bd < 2 ? 2 : 1); k++)
                        foreach (int s in lists[ch, k]) counts[bd * T + defOf[s]]++;
            int at = 0;
            for (int i = 0; i < T * Bands; i++)
            {
                starts[i] = at;
                at += counts[i];
            }
            if (cursor == null || cursor.Length != T * Bands) cursor = new int[T * Bands];
            Array.Copy(starts, cursor, T * Bands);
            for (int bd = 0; bd < Bands; bd++)
                foreach (int ch in band[bd])
                    for (int k = 0; k < (bd < 2 ? 2 : 1); k++)
                        foreach (int s in lists[ch, k]) vis[cursor[bd * T + defOf[s]]++] = (uint)s;
            if (at > 0 && TexMode)
            {
                for (int i = 0; i < at; i++) visF[i] = vis[i];
                visTex.SetPixelData(visF, 0);
                visTex.Apply(false);
            }
            else if (at > 0) visBuf.SetData(vis, 0, 0, at);
            Drawn = at;
        }

        void Draw(Camera cam)
        {
            var bounds = new Bounds(Origin + new Vector3(W * Cell / 2, 0, D * Cell / 2), new Vector3(W * Cell + 20, 120, D * Cell + 20));
            for (int pass = 0; pass < Bands; pass++)
                for (int t = 0; t < Defs.All.Count; t++)
                {
                    int n = counts[pass * Defs.All.Count + t];
                    var mesh = Defs.All[t].Lod(pass);
                    if (n == 0 || !mesh) continue;
                    if (mpbs == null) mpbs = new MaterialPropertyBlock[Defs.All.Count * Bands];
                    var p = mpbs[pass * Defs.All.Count + t] ??= new MaterialPropertyBlock();
                    if (TexMode)
                    {
                        p.SetTexture("_InstTex", instTex);
                        p.SetTexture("_VisTex", visTex);
                    }
                    else
                    {
                        p.SetBuffer("_Inst", instBuf);
                        p.SetBuffer("_Vis", visBuf);
                    }
                    p.SetInt("_Base", starts[pass * Defs.All.Count + t]);
                    var rp = new RenderParams(PieceMat) {
                        matProps = p, worldBounds = bounds, layer = gameObject.layer, receiveShadows = true,
                        shadowCastingMode = pass < 2 && Refs.HeapShadows ? ShadowCastingMode.On : ShadowCastingMode.Off,
                    };
                    Graphics.RenderMeshPrimitives(rp, mesh, 0, n);
                }
        }

        static Texture2D Tex(int w, int h, TextureFormat f) =>
            new Texture2D(w, h, f, false, true) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp, name = "Heap data" };

        void OnDestroy()
        {
            instBuf?.Release();
            visBuf?.Release();
            if (instTex) Destroy(instTex);
            if (visTex) Destroy(visTex);
            foreach (var r in rowTex) Destroy(r);
        }

        // ---- looking at the heap -----------------------------------------------------------------
        /// <summary>The column whose top piece is closest to a ray, near where the ray meets the ground.</summary>
        public int Aim(Ray r, float reach, out Vector3 hit)
        {
            hit = default;
            if (!Physics.Raycast(r, out var h0, reach, Refs.SolidMask, QueryTriggerInteraction.Ignore) || !h0.collider.transform.IsChildOf(transform))
                return -1;
            hit = h0.point;
            int c0 = At(h0.point);
            if (c0 < 0) return -1;
            int best = -1;
            float bd = 1e9f;
            int x0 = c0 % W, z0 = c0 / W;
            for (int dz = -1; dz <= 1; dz++)
                for (int dx = -1; dx <= 1; dx++)
                {
                    int x = x0 + dx, z = z0 + dz;
                    if (x < 0 || z < 0 || x >= W || z >= D) continue;
                    int c = x + z * W;
                    if (Empty(c)) continue;
                    var t = TopOf(c);
                    var v = t.pos - r.origin;
                    float along = Vector3.Dot(v, r.direction);
                    float off = (v - r.direction * along).magnitude - t.def.Box.extents.magnitude * .6f;
                    if (off < bd)
                    {
                        bd = off;
                        best = c;
                    }
                }
            return best;
        }
        /// <summary>Columns whose centres lie within a cone, nearest first.</summary>
        public void Cone(Vector3 from, Vector3 dir, float range, float angle, List<int> into)
        {
            into.Clear();
            float cos = Mathf.Cos(angle * Mathf.Deg2Rad);
            int R = Mathf.CeilToInt(range / Cell);
            int cx = Mathf.FloorToInt((from.x - Origin.x) / Cell), cz = Mathf.FloorToInt((from.z - Origin.z) / Cell);
            for (int z = Mathf.Max(0, cz - R); z <= Mathf.Min(D - 1, cz + R); z++)
                for (int x = Mathf.Max(0, cx - R); x <= Mathf.Min(W - 1, cx + R); x++)
                {
                    int c = x + z * W;
                    if (Empty(c)) continue;
                    var p = Pos(x, z);
                    p.y = h[c];
                    var v = p - from;
                    float m = v.magnitude;
                    if (m > range || m < .01f) continue;
                    if (Vector3.Dot(v / m, dir) < cos) continue;
                    into.Add(c);
                }
            into.Sort((a, b) => (Centre(a) - from).sqrMagnitude.CompareTo((Centre(b) - from).sqrMagnitude));
        }
        /// <summary>Look a few pieces down a column for one that matches, as the magnet does.</summary>
        public bool Dig(int c, int depthPieces, Func<PieceDef, bool> want, out Top found)
        {
            float y = h[c];
            found = default;
            for (int i = 0; i < depthPieces && y > Bottom; i++)
            {
                float keep = h[c];
                h[c] = y;
                var t = TopOf(c);
                h[c] = keep;
                if (want(t.def))
                {
                    found = t;
                    if (i > 0) found.pos.y = Mathf.Min(found.pos.y, h[c]);
                    // the piece is pulled out from below; the pile above it settles down by its thickness
                    if (Planted.TryGetValue(c, out var pl) && y <= pl.y + .3f) Planted.Remove(c);
                    h[c] = Mathf.Max(Bottom, h[c] - t.def.thick);
                    Left = Math.Max(0, Left - 1);
                    Touch(c);
                    Settle(c, true);
                    Taken?.Invoke(c, t.def);
                    return true;
                }
                y -= Mathf.Max(t.def.thick, .025f);
            }
            return false;
        }
        /// <summary>Look down a column without touching it. Returns how many pieces down the match lies.</summary>
        public int Peek(int c, int depthPieces, Func<PieceDef, bool> want, out Top found)
        {
            float y = h[c], keep = h[c];
            found = default;
            for (int i = 0; i < depthPieces && y > Bottom; i++)
            {
                h[c] = y;
                var t = TopOf(c);
                h[c] = keep;
                if (want(t.def))
                {
                    found = t;
                    return i;
                }
                y -= Mathf.Max(t.def.thick, .025f);
            }
            return -1;
        }
        /// <summary>The deepest point dug so far.</summary>
        public float Lowest()
        {
            float m = 0;
            foreach (float y in h) m = Mathf.Min(m, y);
            return m;
        }
    }
}
