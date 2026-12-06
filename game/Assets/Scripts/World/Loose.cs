using System.Collections.Generic;
using UnityEngine;

namespace LostEth
{
    /// <summary>Every loose piece, pooled. Pieces resting far away melt back into the heap so physics stays cheap.</summary>
    public class Loose : MonoBehaviour
    {
        public static Loose I;
        public static int Cap = 600;
        static MaterialPropertyBlock props;
        public static MaterialPropertyBlock Props => props ??= new MaterialPropertyBlock();
        public readonly List<Piece> All = new List<Piece>();
        readonly Dictionary<int, Stack<Piece>> pool = new Dictionary<int, Stack<Piece>>();
        public Material Mat;
        int scan;

        void Awake() => I = this;

        public Piece Spawn(PieceDef d, bool gold, Vector3 pos, Quaternion rot, float scale = 1)
        {
            if (!pool.TryGetValue(d.id, out var st)) pool[d.id] = st = new Stack<Piece>();
            Piece p = st.Count > 0 ? st.Pop() : Make(d);
            p.gold = gold;
            p.owner = null;
            p.born = Time.time;
            p.rest = 0;
            p.thrownAt = -9;
            p.layer = Heap.Layer(pos.y);
            p.seed = Heap.Shade(pos) / 255f;
            var t = p.transform;
            t.SetPositionAndRotation(pos, rot);
            t.localScale = Vector3.one * scale;
            p.gameObject.SetActive(true);
            p.rb.isKinematic = false;
            p.rb.linearVelocity = Vector3.zero;
            p.rb.angularVelocity = Vector3.zero;
            p.col.enabled = true;
            p.Glow(false);
            All.Add(p);
            return p;
        }

        Piece Make(PieceDef d)
        {
            var go = new GameObject(d.name) { layer = Refs.Pieces };
            go.transform.parent = transform;
            var p = go.AddComponent<Piece>();
            p.def = d;
            p.mf = go.AddComponent<MeshFilter>();
            p.mf.sharedMesh = d.Mesh;
            p.mr = go.AddComponent<MeshRenderer>();
            p.mr.sharedMaterial = Mat;
            var b = d.Box;
            var e = b.extents;
            string n = d.name;
            if (n == "Tire" || n == "BicycleWheel" || n == "ShipWheel")
            {
                var c = go.AddComponent<CapsuleCollider>();
                c.direction = 0;
                c.center = b.center;
                c.radius = Mathf.Max(e.y, e.z) * .95f;
                c.height = Mathf.Max(e.x * 2, c.radius * 2);
                p.col = c;
            }
            else if (n.Contains("Can") && n != "GasCan" || n == "OilDrum" || n == "Barrel" || n == "PropaneTank" || n == "ZincBucket" ||
                     n == "PaintCan" || n == "PlasticBottle" || n == "CatFood")
            {
                var c = go.AddComponent<CapsuleCollider>();
                c.direction = 1;
                c.center = b.center;
                c.radius = Mathf.Max(e.x, e.z) * .92f;
                c.height = Mathf.Max(e.y * 2, c.radius * 2);
                p.col = c;
            }
            else
            {
                var c = go.AddComponent<BoxCollider>();
                c.center = b.center;
                c.size = Vector3.Max(b.size * .92f, Vector3.one * .04f);
                p.col = c;
            }
            p.col.sharedMaterial = n == "Tire" || n == "RubberDuck" ? Refs.Slick : Refs.Rubble;
            p.rb = go.AddComponent<Rigidbody>();
            p.rb.mass = Mathf.Clamp(d.kg, .3f, 90);
            p.rb.linearDamping = .05f;
            p.rb.angularDamping = .3f;
            p.rb.interpolation = RigidbodyInterpolation.Interpolate;
            p.rb.collisionDetectionMode = CollisionDetectionMode.ContinuousSpeculative;
            p.rb.maxDepenetrationVelocity = 4;
            return p;
        }

        public void Release(Piece p)
        {
            if (!p || !p.gameObject.activeSelf) return;
            All.Remove(p);
            p.owner = null;
            p.gameObject.SetActive(false);
            p.transform.parent = transform;
            pool[p.def.id].Push(p);
        }

        /// <summary>Take the top piece off a column and make it real, exactly where it was drawn.</summary>
        public Piece Pop(int c)
        {
            var t = Heap.I.Take(c);
            var p = Spawn(t.def, t.gold, t.pos, t.rot, t.scale);
            Stats.Add("dug");
            return p;
        }

        void FixedUpdate()
        {
            // pieces that fall out of the world come back to the deck
            for (int i = All.Count - 1; i >= 0; i--)
            {
                var p = All[i];
                if (p.transform.position.y < Heap.Bottom - 8)
                {
                    p.rb.linearVelocity = Vector3.zero;
                    p.transform.position = World.Rescue + Random.insideUnitSphere * 1.5f + Vector3.up * 2;
                }
            }
        }

        void Update()
        {
            if (All.Count == 0 || !Game.I || !Game.I.Player) return;
            var me = Game.I.Player.transform.position;
            int n = Mathf.Min(All.Count, 40);
            int over = All.Count - Cap;
            for (int k = 0; k < n; k++)
            {
                scan = (scan + 1) % All.Count;
                var p = All[scan];
                if (p.Busy) continue;
                if (p.rb.IsSleeping() || p.rb.linearVelocity.sqrMagnitude < .02f) p.rest += Time.deltaTime * (All.Count / (float)n);
                else p.rest = 0;
                if (p.rest < 3 || p.def.Keep || p.gold) continue;
                var pos = p.transform.position;
                float d = (pos - me).sqrMagnitude;
                if (!Heap.Inside(pos))
                {
                    // junk left lying about on the deck gets swept up once you've wandered off
                    if (p.rest > 45 && d > 10 * 10)
                    {
                        Release(p);
                        over--;
                        if (scan >= All.Count) scan = 0;
                    }
                    continue;
                }
                if (over > 0 && d > 100 || d > 30 * 30 || p.rest > 40 && d > 12 * 12)
                {
                    int c = Heap.At(pos);
                    if (c < 0 || pos.y > Heap.I.Height(c) + 1.5f) continue;
                    Heap.I.Absorb(c, p.def);
                    Release(p);
                    over--;
                    k++;
                    if (scan >= All.Count) scan = 0;
                }
            }
        }

        /// <summary>Loose pieces within a radius.</summary>
        public void Near(Vector3 c, float r, List<Piece> into)
        {
            into.Clear();
            float r2 = r * r;
            foreach (var p in All)
                if (!p.Busy && (p.transform.position - c).sqrMagnitude < r2) into.Add(p);
        }
    }
}
