using System.Linq;
using System.Collections.Generic;
using UnityEngine;

namespace LostEth
{
    /// <summary>Something on the deck the player can press [E] at.</summary>
    public abstract class Usable : MonoBehaviour
    {
        public abstract string Prompt { get; }
        public virtual bool CanUse => true;
        public abstract void Use();
    }

    public enum Tool { Hands, Vacuum, Magnet, Torch, BlackHole }

    /// <summary>
    /// Everything the player does with their hands and tools: picking pieces off the heap, carrying, throwing, the
    /// backpack, the vacuum, the magnet, the torch, the grappling hook and the X-ray pulse.
    /// </summary>
    public class Tools : MonoBehaviour
    {
        public static Tools I;
        public Player pl;
        public Tool Current;
        public Piece Held;
        public Usable Looking;
        public Piece LookPiece;
        public int LookCol = -1;
        /// <summary>What the crosshair says: the name of the piece and whether you can lift it.</summary>
        public string LookText, LookSub;
        public bool LookBad;
        public float Progress;
        public string ProgressText;
        public bool Slow => Held && Held.def.kg > 25;
        public LineRenderer Rope;
        Transform model;
        readonly Dictionary<Tool, Transform> models = new Dictionary<Tool, Transform>();
        float swap, recoil, packTap = -9, blowT, suckT, magT, pulseCool;
        readonly List<int> cols = new List<int>();
        readonly List<Piece> sucking = new List<Piece>(), clump = new List<Piece>(), near = new List<Piece>();
        Vector3 sway;

        void Awake() => I = this;

        public int Owned
        {
            get {
                int n = 0;
                foreach (Tool t in System.Enum.GetValues(typeof(Tool)))
                    if (Owns(t)) n++;
                return n;
            }
        }
        public bool Owns(Tool t) => t switch {
            Tool.Hands => true,
            Tool.Vacuum => Game.I.Has("vacuum"),
            Tool.Magnet => Game.I.Has("magnet"),
            Tool.Torch => Game.I.Has("torch"),
            Tool.BlackHole => Game.I.Has("blackhole"),
            _ => false
        };
        public static string Name(Tool t) => t switch {
            Tool.Hands => "Hands", Tool.Vacuum => "Scrap vacuum", Tool.Magnet => "Magnet", Tool.Torch => "Cutting torch", _ => "Black hole"
        };

        public float Carry => Game.I.Has("muscles") ? 400 : Game.I.Val("carry");
        public float Suction => Game.I.Has("turbo") ? 400 : Game.I.Val("suction");
        public float Reach => 3.4f;
        public int TankMax => (int)Game.I.Val("tank");
        public float MagLoad
        {
            get {
                float s = 0;
                foreach (var p in clump) s += p.def.kg;
                return s;
            }
        }
        public int ClumpCount => clump.Count;
        public string ClumpInfo() => clump.Count == 0 ? "none" : string.Join(" | ", clump.Take(3).Select(p => $"{p.def.name} at {p.transform.position} kin={p.rb.isKinematic} act={p.gameObject.activeInHierarchy} ren={p.GetComponentInChildren<Renderer>()?.enabled} v={p.rb.linearVelocity}")) + $" fp={FieldPoint}";
        public float MagMax => Game.I.Val("magstr") + (Game.I.Has("eddy") ? 500 : 0);

        public void Select(Tool t)
        {
            if (t == Current || !Owns(t)) return;
            if (Held && t != Tool.Hands) Drop(false);
            ReleaseClump(false);
            Current = t;
            swap = 1;
            Sfx.Play("equip", .4f);
            Hud.I?.Poke();
        }

        void Update()
        {
            MergeCool -= Time.deltaTime;
            if (Game.I.InMenu || Game.I.Paused || Cine.Playing || Build.Active)
            {
                if (Rope) Rope.enabled = false;
                return;
            }
            // switching tools
            int s = In.Scroll;
            if (s != 0)
            {
                int n = System.Enum.GetValues(typeof(Tool)).Length, i = (int)Current;
                for (int k = 0; k < n; k++)
                {
                    i = (i + s + n) % n;
                    if (Owns((Tool)i)) break;
                }
                Select((Tool)i);
            }
            int slot = In.Slot;
            if (slot >= 0 && slot < 5) Select((Tool)slot);

            Look();
            switch (Current)
            {
                case Tool.Hands: Hands(); break;
                case Tool.Vacuum: Vacuum(); break;
                case Tool.Magnet: Magnet(); break;
                case Tool.Torch: Torch(); break;
                case Tool.BlackHole: BlackHoles(); break;
            }
            Pack();
            Grapple();
            Pulse();
            if (In.UseDown && Looking && Looking.CanUse)
            {
                Looking.Use();
                In.Buzz(.1f, .15f, .06f);
            }
            if (Current != Tool.Torch && !(Current == Tool.Hands && Held == null && LookPiece && LookPiece.def.Has(Tag.Crate) && In.Use)) Progress = 0;
            View();
        }

        static readonly RaycastHit[] rayHits = new RaycastHit[16];
        // ---- what are we looking at? -------------------------------------------------------------
        void Look()
        {
            var ray = pl.Aim;
            Looking = null;
            LookPiece = null;
            LookCol = -1;
            LookText = LookSub = null;
            LookBad = false;
            float best = Reach + .6f;
            // the first piece along the ray, and the first machine, even if a dropped piece lies in front of it
            int n = Physics.RaycastNonAlloc(ray, rayHits, 6, Refs.AimMask, QueryTriggerInteraction.Collide);
            for (int i = 1; i < n; i++)
                for (int j = i; j > 0 && rayHits[j].distance < rayHits[j - 1].distance; j--)
                    (rayHits[j], rayHits[j - 1]) = (rayHits[j - 1], rayHits[j]);
            for (int i = 0; i < n; i++)
            {
                var h = rayHits[i];
                if (h.collider.transform.IsChildOf(pl.transform)) continue;
                var p = h.collider.GetComponent<Piece>();
                if (p)
                {
                    if (p == Held || p.Busy) continue;
                    if (!LookPiece && h.distance < best)
                    {
                        LookPiece = p;
                        best = h.distance;
                    }
                    continue;
                }
                var u = h.collider.GetComponentInParent<Usable>();
                if (u && h.distance < 4.5f) Looking = u;
                if (!h.collider.isTrigger || u) break;
            }
            if (Looking && LookPiece && Held == null && Current == Tool.Hands && Looking.CanUse) LookPiece = null; // a machine you can use wins
            if (!Looking && !LookPiece && Current == Tool.Hands && Held == null)
            {
                int c = Heap.I.Aim(ray, Reach + .5f, out var hit);
                if (c >= 0 && (hit - ray.origin).magnitude < Reach + .5f) LookCol = c;
            }
            Heap.I.Hot(Current == Tool.Hands && Held == null ? LookCol : -1);
            if (Current != Tool.Hands || Held) return;
            PieceDef d = null;
            bool gold = false;
            if (LookPiece)
            {
                d = LookPiece.def;
                gold = LookPiece.gold;
            }
            else if (LookCol >= 0)
            {
                var t = Heap.I.TopOf(LookCol);
                d = t.def;
                gold = t.gold;
            }
            if (d == null) return;
            LookText = (gold ? "Golden " + d.title.ToLowerInvariant() : d.title);
            LookBad = d.kg > Carry;
            LookSub = LookBad ? $"{Kg(d.kg)}: too heavy (you lift {Kg(Carry)})" : $"{Kg(d.kg)}   {Hud.Money(d.value * (gold ? 40 : 1) * Burner.Yield)}";
            if (d.Has(Tag.Crate)) LookSub = LookPiece ? In.Say("Hold [E] to pry it open") : "Pick it up and pry it open";
            if (d.Has(Tag.Safe)) LookSub = Game.I.Keys > 0 ? In.Say("[E] Open it with a key") : Game.I.Has("torch") ? "Cut it open with the torch" : "Locked tight. A cutting torch would do it";
            if (LookPiece && LookPiece.gold) LookSub += "   ×40";
        }
        public static string Kg(float kg) => kg < 1 ? Mathf.RoundToInt(kg * 1000) + " g" : (kg < 10 ? kg.ToString("0.#") : kg.ToString("0")) + " kg";

        // ---- hands ---------------------------------------------------------------------------------
        void Hands()
        {
            if (Held)
            {
                if (In.FireDown) Throw();
                else if (In.AltDown) Drop(true);
                return;
            }
            // crates are pried open where they lie
            if (LookPiece && LookPiece.def.Has(Tag.Crate) && In.Use)
            {
                Progress += Time.deltaTime / 1.6f;
                ProgressText = "Prying it open";
                Sfx.Loop("pry", .5f);
                if (Progress >= 1)
                {
                    Progress = 0;
                    Finds.Open(LookPiece);
                }
                return;
            }
            if (LookPiece && LookPiece.def.Has(Tag.Safe) && In.UseDown && Game.I.Keys > 0)
            {
                Game.I.Keys--;
                Finds.Open(LookPiece);
                return;
            }
            if (!In.FireDown) return;
            if (LookPiece)
            {
                if (LookPiece.def.kg > Carry)
                {
                    TooHeavy(LookPiece.def);
                    return;
                }
                Grab(LookPiece);
            }
            else if (LookCol >= 0)
            {
                var t = Heap.I.TopOf(LookCol);
                if (t.def.kg > Carry)
                {
                    TooHeavy(t.def);
                    return;
                }
                var p = Loose.I.Pop(LookCol);
                Fx.Dust(p.transform.position, 6);
                Grab(p);
            }
        }
        /// <summary>The first message in a bottle holds a seed word.</summary>
        static void Bottle(PieceDef d)
        {
            if (d.name != "MessageBottle" || Game.I.Words[Game.WordFrom("bottle")]) return;
            Hud.I?.Toast("There's a note rolled up inside the bottle: one of your seed words!", "word");
            Game.I.Word(Game.WordFrom("bottle"));
        }
        void TooHeavy(PieceDef d)
        {
            Sfx.Play("strain", .6f);
            Hud.I?.Toast($"Too heavy. {d.title} weighs {Kg(d.kg)}: upgrade Carry strength at the Exchange.", "carry");
            recoil = .6f;
            In.Buzz(.3f, .1f, .15f);
        }
        float heldT;
        public void Grab(Piece p)
        {
            Held = p;
            heldT = 0;
            p.owner = this;
            p.gameObject.layer = Refs.Held;
            p.rb.useGravity = false;
            p.rb.linearDamping = 8;
            p.rb.angularDamping = 6;
            Sfx.Play("grab", .5f, p.transform.position);
            Sfx.Hit(p.def.kind, p.transform.position, .4f);
            Stats.Add("picked");
            Bottle(p.def);
            Tips.Did("pick");
            if (p.def.Has(Tag.Stick)) Tips.Show("stick");
            if (p.def.Has(Tag.Crate)) Tips.Show("crate");
            if (p.gold) Tips.Show("gold");
        }
        void Let(Piece p)
        {
            p.owner = null;
            p.gameObject.layer = Refs.Pieces;
            p.rb.useGravity = true;
            p.rb.linearDamping = .05f;
            p.rb.angularDamping = .3f;
        }
        public void Drop(bool gentle)
        {
            if (!Held) return;
            var p = Held;
            Held = null;
            Let(p);
            if (gentle) p.rb.linearVelocity = pl.Vel * .5f;
        }
        void Throw()
        {
            var p = Held;
            Held = null;
            Let(p);
            float v = Game.I.Val("throw") * Mathf.Lerp(1, .55f, Mathf.InverseLerp(5, 90, p.def.kg));
            var dir = (pl.Cam.transform.forward + Vector3.up * .12f).normalized;
            p.rb.linearVelocity = pl.Vel * .6f + dir * v;
            p.rb.angularVelocity = Random.insideUnitSphere * 6;
            p.thrownAt = Time.time;
            recoil = 1;
            float heavy = Mathf.InverseLerp(5, 60, p.def.kg);
            pl.Kick = .45f + heavy * .5f; // a fridge shoves you back more than a can does
            if (heavy > .3f) Cam.Shake(.12f + heavy * .15f);
            Sfx.Play("throw", .5f + heavy * .2f, null, (1.1f - heavy * .3f) * Random.Range(.95f, 1.05f));
            Stats.Add("thrown");
            Tips.Did("throw");
        }
        Vector3 HoldPoint => pl.Cam.transform.position + pl.Cam.transform.forward * (1.3f + (Held ? Held.def.Box.extents.magnitude * .8f : 0)) +
                             pl.Cam.transform.right * .15f - pl.Cam.transform.up * .25f;

        void FixedUpdate()
        {
            if (Held)
            {
                if (!Held.gameObject.activeSelf || Held.owner != this)
                {
                    Held = null;
                    return;
                }
                var rb = Held.rb;
                var to = HoldPoint - rb.worldCenterOfMass;
                heldT += Time.fixedDeltaTime;
                if (to.magnitude > (heldT < .8f ? 7 : 3.5f))
                {
                    Drop(true);
                    return;
                }
                rb.linearVelocity = to / Time.fixedDeltaTime * .35f;
                var want = Quaternion.Euler(0, pl.Yaw, 0);
                var dq = want * Quaternion.Inverse(rb.rotation);
                dq.ToAngleAxis(out float ang, out var axis);
                if (ang > 180) ang -= 360;
                if (Mathf.Abs(ang) > .5f) rb.angularVelocity = axis * (ang * Mathf.Deg2Rad * 4);
            }
            // pieces flying up the vacuum hose
            var noz = Nozzle;
            for (int i = sucking.Count - 1; i >= 0; i--)
            {
                var p = sucking[i];
                if (!p.gameObject.activeSelf)
                {
                    sucking.RemoveAt(i);
                    continue;
                }
                var to = noz - p.transform.position;
                float d = to.magnitude;
                if (d < .55f)
                {
                    sucking.RemoveAt(i);
                    Swallow(p);
                    continue;
                }
                p.rb.linearVelocity = to / d * Mathf.Min(22, 6 + 40 / (d + .5f));
                p.transform.localScale = Vector3.one * Mathf.Lerp(.35f, 1, Mathf.Clamp01(d / 2.5f));
            }
            // the magnet's clump circles its field point
            var fp = FieldPoint;
            for (int i = clump.Count - 1; i >= 0; i--)
            {
                var p = clump[i];
                if (!p.gameObject.activeSelf || p.owner != this)
                {
                    clump.RemoveAt(i);
                    continue;
                }
                // each piece keeps its own spot on a slowly turning ball, so the clump reads as a heap of metal, not one piece
                float r = .3f + .06f * Mathf.Sqrt(clump.Count);
                float u = (i + .5f) / clump.Count, ph = i * 2.39996f + Time.time * 1.3f;
                float y = 1 - 2 * u, ring = Mathf.Sqrt(1 - y * y);
                var spot = fp + new Vector3(Mathf.Cos(ph) * ring, y * .8f, Mathf.Sin(ph) * ring) * r;
                var to = spot - p.rb.worldCenterOfMass;
                p.rb.linearVelocity = Vector3.Lerp(p.rb.linearVelocity, to * 7, .25f);
                p.rb.angularVelocity = Vector3.Lerp(p.rb.angularVelocity, new Vector3(1.3f, 2.1f, .7f), .05f);
            }
        }

        // ---- the backpack -------------------------------------------------------------------------
        void Pack()
        {
            if (!In.PackDown) return;
            bool dbl = Time.time - packTap < .35f;
            packTap = Time.time;
            if (Held)
            {
                if (!Game.I.Has("backpack"))
                {
                    Hud.I?.Toast("No backpack yet. Buy one at the Scrap Exchange.", "backpack");
                    return;
                }
                if (!Game.I.Stash(Held))
                {
                    Hud.I?.Toast("Backpack full.");
                    Sfx.Play("deny", .5f);
                    return;
                }
                var p = Held;
                Held = null;
                Let(p);
                Fx.Puff(p.transform.position, 3);
                Loose.I.Release(p);
                Sfx.Play("stash", .55f);
                Tips.Did("pack");
                packTap = -9;
                return;
            }
            if (Game.I.Pack.Count == 0)
            {
                if (Game.I.Has("backpack")) Hud.I?.Toast("Your backpack is empty.");
                return;
            }
            if (dbl)
            {
                // tip it all out
                int n = Game.I.Pack.Count;
                for (int i = 0; i < n; i++) Out(Game.I.Pack.Count - 1, true);
                Sfx.Play("unpack", .6f);
                return;
            }
            Invoke(nameof(OutOne), .36f);
        }
        void OutOne()
        {
            if (Time.time - packTap < .35f || Held || Game.I.Pack.Count == 0) return;
            var p = Out(Game.I.Pack.Count - 1, false);
            Grab(p);
        }
        Piece Out(int i, bool fling)
        {
            var (d, g) = Game.Unpack(Game.I.Pack[i]);
            Game.I.Pack.RemoveAt(i);
            Game.I.Poke();
            var at = pl.Cam.transform.position + pl.Cam.transform.forward * 1.2f + Random.insideUnitSphere * .2f;
            var p = Loose.I.Spawn(d, g, at, Random.rotation);
            if (fling) p.rb.linearVelocity = pl.Cam.transform.forward * Random.Range(4, 7) + Random.insideUnitSphere * 2 + Vector3.up * 2;
            return p;
        }

        // ---- vacuum --------------------------------------------------------------------------------
        Vector3 Nozzle => pl.Cam.transform.position + pl.Cam.transform.forward * .9f - pl.Cam.transform.up * .25f + pl.Cam.transform.right * .2f;
        bool Wants(PieceDef d, bool gold)
        {
            if (d.kg > Suction) return false;
            if (gold && !Game.I.On("goldvac")) return false;
            if (d.Keep && !(Game.I.On("finds") && Game.I.Has("backpack"))) return false;
            if (d.Has(Tag.Crate) || d.Has(Tag.Safe) || d.Has(Tag.Wallet)) return false;
            return true;
        }
        void Vacuum()
        {
            bool full = Game.I.Tank.Count + sucking.Count >= TankMax;
            if (In.Fire && !full)
            {
                Sfx.Loop("vacuum", .55f, 1 + sucking.Count * .02f);
                recoil = Mathf.Max(recoil, .15f);
                suckT -= Time.deltaTime;
                Fx.Suck(Nozzle, pl.Cam.transform.forward);
                float reach = Game.I.Val("nozzle") * (Game.I.Has("turbo") ? 1.5f : 1);
                if (suckT <= 0)
                {
                    suckT = .045f;
                    var from = pl.Cam.transform.position;
                    // loose pieces first
                    Loose.I.Near(from + pl.Cam.transform.forward * reach * .5f, reach * .6f, near);
                    foreach (var p in near)
                        if (sucking.Count < 10 && Wants(p.def, p.gold) && Game.I.Tank.Count + sucking.Count < TankMax &&
                            Vector3.Angle(p.transform.position - from, pl.Cam.transform.forward) < 25)
                            Suck(p);
                    Heap.I.Cone(from, pl.Cam.transform.forward, reach, 20, cols);
                    int took = 0;
                    foreach (int c in cols)
                    {
                        if (took >= 2 || sucking.Count >= 12 || Game.I.Tank.Count + sucking.Count >= TankMax) break;
                        var t = Heap.I.TopOf(c);
                        if (!Wants(t.def, t.gold)) continue;
                        var p = Loose.I.Pop(c);
                        Suck(p);
                        took++;
                    }
                }
            }
            else if (In.Fire && full)
            {
                if (In.FireDown)
                {
                    Hud.I?.Toast(In.Say("Tank full. Blow it out into the Burner with [RMB]."), "tank");
                    Sfx.Play("deny", .5f);
                }
            }
            if (In.Alt && Game.I.Tank.Count > 0)
            {
                blowT -= Time.deltaTime;
                Sfx.Loop("blow", .5f);
                if (blowT <= 0)
                {
                    blowT = 1 / Game.I.Val("blow");
                    int k = (int)Game.I.Val("multi");
                    for (int j = 0; j < k && Game.I.Tank.Count > 0; j++)
                    {
                        var (d, g) = Game.Unpack(Game.I.Tank[Game.I.Tank.Count - 1]);
                        Game.I.Tank.RemoveAt(Game.I.Tank.Count - 1);
                        float side = (j - (k - 1) * .5f) * .35f;
                        var p = Loose.I.Spawn(d, g, Nozzle + pl.Cam.transform.forward * .5f + pl.Cam.transform.right * side, Random.rotation);
                        p.rb.linearVelocity = pl.Cam.transform.forward * 17 + Vector3.up * 1.5f + pl.Vel * .5f + Random.insideUnitSphere * .6f;
                        p.rb.angularVelocity = Random.insideUnitSphere * 8;
                        p.thrownAt = Time.time;
                        p.col.enabled = true;
                    }
                    recoil = .5f;
                    Sfx.Play("pop", .3f, null, Random.Range(.9f, 1.2f));
                    Game.I.Poke();
                }
            }
        }
        void Suck(Piece p)
        {
            p.owner = this;
            p.col.enabled = false;
            p.rb.useGravity = false;
            sucking.Add(p);
        }
        void Swallow(Piece p)
        {
            p.col.enabled = true;
            p.rb.useGravity = true;
            if (p.def.Keep && Game.I.On("finds") && Game.I.Stash(p))
            {
                Hud.I?.Toast($"{p.def.title} → backpack");
                Sfx.Play("stash", .5f);
            }
            else Game.I.Tank.Add((p.gold ? "*" : "") + p.def.name);
            Loose.I.Release(p);
            Sfx.Play("gulp", .22f, null, Random.Range(.85f, 1.25f));
            Stats.Add("vacuumed");
            Bottle(p.def);
            Tips.Did("vacuum");
            if (Game.I.Tank.Count >= TankMax) Tips.Show("tank");
            Game.I.Poke();
        }

        // ---- magnet --------------------------------------------------------------------------------
        /// <summary>Where the magnet's clump gathers: in front of you, but never down inside the heap where it can't be seen.</summary>
        Vector3 FieldPoint
        {
            get
            {
                var p = pl.Cam.transform.position + pl.Cam.transform.forward * 3.4f;
                if (Heap.Inside(p)) p.y = Mathf.Max(p.y, Heap.I.Ground(p) + 1.1f);
                return p;
            }
        }
        bool Metal(PieceDef d) => (d.Magnetic || Game.I.Has("eddy") && d.nonFerrous) && !d.Has(Tag.Wallet);
        void Magnet()
        {
            if (In.Fire)
            {
                Sfx.Loop("magnet", .5f, 1 + clump.Count * .015f);
                Fx.Field(FieldPoint);
                magT -= Time.deltaTime;
                if (magT <= 0 && clump.Count < Game.I.Val("magcap"))
                {
                    magT = .07f;
                    float r = Game.I.Val("magrad");
                    var ray = pl.Aim;
                    Vector3 centre = FieldPoint;
                    if (Physics.Raycast(ray, out var h, 18, Refs.SolidMask)) centre = h.point;
                    // loose metal nearby joins
                    Loose.I.Near(centre, r, near);
                    foreach (var p in near)
                        if (Metal(p.def) && clump.Count < Game.I.Val("magcap") && MagLoad + p.def.kg <= MagMax) Stick(p);
                    // and metal is torn out of the heap, even from a few pieces down
                    Heap.I.Cone(centre + Vector3.up * 6, Vector3.down, Mathf.Sqrt(r * r + 36), Mathf.Atan2(r, 6) * Mathf.Rad2Deg, cols);
                    int took = 0, depth = (int)Game.I.Val("deep");
                    foreach (int c in cols)
                    {
                        if (took >= 2 || clump.Count >= Game.I.Val("magcap")) break;
                        var t = Heap.I.TopOf(c);
                        if (Metal(t.def))
                        {
                            if (MagLoad + t.def.kg > MagMax) continue;
                            Stick(Loose.I.Pop(c));
                            took++;
                        }
                        else if (Heap.I.Dig(c, depth, d => Metal(d) && MagLoad + d.kg <= MagMax, out var f))
                        {
                            var p = Loose.I.Spawn(f.def, f.gold, f.pos, f.rot, f.scale);
                            Stats.Add("dug");
                            Fx.Dust(f.pos, 8);
                            Stick(p);
                            took++;
                        }
                    }
                }
            }
            else if (clump.Count > 0) ReleaseClump(true);
            if (In.AltDown && clump.Count > 0) ReleaseClump(false);
        }
        void Stick(Piece p)
        {
            p.owner = this;
            p.gameObject.layer = Refs.Held;
            p.rb.useGravity = false;
            clump.Add(p);
            Sfx.Play("clank", .35f, p.transform.position, Random.Range(.9f, 1.15f));
            Tips.Did("magnet");
        }
        void ReleaseClump(bool fling)
        {
            if (clump.Count == 0) return;
            foreach (var p in clump)
            {
                if (!p.gameObject.activeSelf || p.owner != this) continue;
                Let(p);
                if (fling)
                {
                    p.rb.linearVelocity = pl.Cam.transform.forward * 15 + Vector3.up * 2 + Random.insideUnitSphere * 1.5f;
                    p.thrownAt = Time.time;
                }
            }
            if (fling)
            {
                Sfx.Play("fling", .6f);
                recoil = 1;
                pl.Kick = .6f;
            }
            clump.Clear();
        }

        // ---- torch -------------------------------------------------------------------------------
        void Torch()
        {
            if (!In.Fire)
            {
                Progress = 0;
                return;
            }
            Sfx.Loop("torch", .55f);
            Fx.Sparks(pl.Cam.transform.position + pl.Cam.transform.forward * 1.4f);
            var target = LookPiece;
            if (!target && Physics.Raycast(pl.Aim, out var h, 3, 1 << Refs.Pieces)) target = h.collider.GetComponent<Piece>();
            if (target && (target.def.Has(Tag.Safe) || target.def.Has(Tag.Crate)))
            {
                Progress += Time.deltaTime / (target.def.Has(Tag.Safe) ? 5 : 1.2f) * Game.I.Val("torchspd");
                ProgressText = "Cutting";
                if (Progress >= 1)
                {
                    Progress = 0;
                    Finds.Open(target);
                }
                return;
            }
            var w = Looking ? Looking.GetComponent<Wreck>() : null;
            if (w && w.Cuttable)
            {
                Progress += Time.deltaTime / 8 * Game.I.Val("torchspd");
                ProgressText = "Cutting into the wreck";
                if (Progress >= 1)
                {
                    Progress = 0;
                    w.Use();
                }
            }
        }

        // ---- black hole ----------------------------------------------------------------------------
        float bhCool;
        public float MergeCool;
        void BlackHoles()
        {
            bhCool -= Time.deltaTime;
            // The Merge, on the other button, once you own it
            if (In.AltDown && Game.I.Has("merge"))
            {
                if (MergeCool > 0)
                {
                    Hud.I?.Toast($"The Merge is charging: {MergeCool:0} s.", "blackhole");
                    Sfx.Play("deny", .4f);
                }
                else if (Physics.Raycast(pl.Aim, out var mh, 400, Refs.SolidMask, QueryTriggerInteraction.Ignore) && Heap.Inside(mh.point))
                {
                    MergeCool = Merge.Cooldown;
                    Merge.Call(mh.point);
                    recoil = 1;
                }
                else Hud.I?.Toast("Aim The Merge at the heap.", "blackhole");
            }
            if (!In.FireDown || bhCool > 0) return;
            bhCool = 5f;
            var go = new GameObject("Black hole");
            var b = go.AddComponent<BlackHole>();
            go.transform.position = Nozzle + pl.Cam.transform.forward;
            b.vel = pl.Cam.transform.forward * 18 + Vector3.up * 2;
            recoil = 1;
            pl.Kick = 1f;
            Cam.Shake(.35f);
            In.Buzz(.4f, .5f, .2f);
            Sfx.Play("bh_fire", .7f);
        }

        // ---- grappling hook ------------------------------------------------------------------------
        void Grapple()
        {
            if (Rope)
            {
                Rope.enabled = pl.Hook.HasValue;
                if (pl.Hook.HasValue)
                {
                    Rope.SetPosition(0, Nozzle - pl.Cam.transform.right * .4f);
                    Rope.SetPosition(1, pl.Hook.Value);
                }
            }
            if (!In.GrappleDown) return;
            if (!Game.I.Has("grapple"))
            {
                Hud.I?.Toast("You have no grappling hook yet. It's in the Exchange under Player.", "grapple");
                return;
            }
            if (pl.Hook.HasValue)
            {
                pl.Hook = null;
                return;
            }
            if (Physics.Raycast(pl.Aim, out var h, Game.I.Val("reach"), Refs.SolidMask, QueryTriggerInteraction.Ignore))
            {
                pl.Hook = h.point;
                Sfx.Play("grapple", .6f);
                Fx.Dust(h.point, 6);
                Tips.Did("grapple");
            }
            else Sfx.Play("deny", .4f);
        }

        // ---- X-ray pulse ---------------------------------------------------------------------------
        void Pulse()
        {
            pulseCool -= Time.deltaTime;
            if (!In.PulseDown) return;
            if (!Game.I.Has("pulse"))
            {
                Hud.I?.Toast("The X-ray pulse is in the Exchange under Search.", "pulse");
                return;
            }
            if (pulseCool > 0) return;
            pulseCool = 3;
            float r = Game.I.Val("prange");
            var me = pl.transform.position;
            Fx.Ring(me, r);
            Sfx.Play("pulse", .7f);
            int found = 0;
            int R = Mathf.CeilToInt(r / Heap.Cell);
            int c0 = Heap.At(me);
            if (c0 < 0) c0 = Heap.At(new Vector3(me.x, 0, Mathf.Max(me.z, Heap.Origin.z + .3f)));
            if (c0 >= 0)
            {
                int x0 = c0 % Heap.W, z0 = c0 / Heap.W;
                for (int z = Mathf.Max(0, z0 - R); z <= Mathf.Min(Heap.D - 1, z0 + R); z += 1)
                    for (int x = Mathf.Max(0, x0 - R); x <= Mathf.Min(Heap.W - 1, x0 + R); x += 1)
                    {
                        int c = x + z * Heap.W;
                        var cp = Heap.Centre(c);
                        if ((new Vector2(cp.x - me.x, cp.z - me.z)).sqrMagnitude > r * r) continue;
                        int k = Heap.I.Peek(c, 8, d => d.Keep, out var t);
                        if (k >= 0 && found < 60)
                        {
                            Hud.I?.Mark(new Vector3(cp.x, Heap.I.Height(c) - k * .25f, cp.z), t.def, 14);
                            found++;
                        }
                        else if (k < 0 && Heap.I.TopOf(c).gold && found < 60)
                        {
                            Hud.I?.Mark(Heap.I.TopOf(c).pos, null, 14);
                            found++;
                        }
                    }
            }
            foreach (var p in Loose.I.All)
                if ((p.def.Keep || p.gold) && (p.transform.position - me).sqrMagnitude < r * r && found++ < 80)
                    Hud.I?.Mark(p.transform.position, p.gold ? null : p.def, 14);
            Hud.I?.Toast(found == 0 ? "Nothing special nearby." : $"Pulse: {found} find{(found == 1 ? "" : "s")} nearby.");
            Stats.Add("pulses");
        }

        // ---- the tool in your hands -----------------------------------------------------------------
        void View()
        {
            swap = Mathf.MoveTowards(swap, 0, Time.deltaTime * 4);
            recoil = Mathf.MoveTowards(recoil, 0, Time.deltaTime * 5);
            var want = Current == Tool.Hands ? null : Model(Current);
            if (model != want)
            {
                if (model) model.gameObject.SetActive(false);
                model = want;
                if (model) model.gameObject.SetActive(true);
            }
            if (!model) return;
            var look = In.Look;
            sway = Vector3.Lerp(sway, new Vector3(-look.x, -look.y, 0) * .004f, Time.deltaTime * 8);
            float bob = pl.Grounded && pl.Moving ? Mathf.Sin(Time.time * 10) * .012f : 0;
            model.localPosition = new Vector3(.28f, -.27f - swap * .4f + bob, .55f - recoil * .08f) + sway;
            float shake = Current == Tool.Vacuum && In.Fire || Current == Tool.Torch && In.Fire ? .6f : 0;
            model.localRotation = Quaternion.Euler(-recoil * 8 + Random.Range(-shake, shake), -4 + Random.Range(-shake, shake), 0);
        }
        Transform Model(Tool t)
        {
            if (models.TryGetValue(t, out var m)) return m;
            var pf = Resources.Load<GameObject>("Prefabs/Tool_" + t);
            if (!pf)
            {
                models[t] = null;
                return null;
            }
            var go = Instantiate(pf, pl.Cam.transform);
            foreach (var r in go.GetComponentsInChildren<Renderer>())
            {
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                r.gameObject.layer = Refs.Held;
            }
            go.SetActive(false);
            return models[t] = go.transform;
        }

        public void Clear()
        {
            if (Held) Drop(true);
            ReleaseClump(false);
            foreach (var p in sucking)
                if (p.gameObject.activeSelf) Loose.I.Release(p);
            sucking.Clear();
            Current = Tool.Hands;
        }
    }
}
