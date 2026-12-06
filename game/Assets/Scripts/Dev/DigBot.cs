using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace LostEth
{
    /// <summary>
    /// Plays the game through its normal controls as fast as the machine allows and logs milestones: what it earned,
    /// when it bought each upgrade, when it found seed words. Used to tune pacing and to make sure nothing gets stuck.
    /// </summary>
    public class DigBot : MonoBehaviour
    {
        public bool Done;
        Game G;
        Player P;
        Tools T;
        In.BotInput I;
        float limit, lastLog, real0, stuckT, lastSnap;
        readonly float snaps = float.Parse(AutoTest.Arg("-snaps") ?? "0", System.Globalization.CultureInfo.InvariantCulture);
        int f0, trips, stuckCount, lost, missed, burnedOk;
        Vector3 lastPos;
        readonly HashSet<string> said = new HashSet<string>();
        string Clock => $"{(int)G.PlayTime / 60:00}:{(int)G.PlayTime % 60:00}";
        void Say(string s, bool once = true)
        {
            if (!once || said.Add(s)) Debug.Log($"LOST [{Clock}] {s}  (${G.Coins:0}, earned ${G.Earned:0})");
        }

        public IEnumerator Run(float minutes)
        {
            G = Game.I;
            P = G.Player;
            T = Tools.I;
            I = In.Bot;
            limit = minutes * 60;
            Menus.I.SendMessage("Dev");
            yield return null;
            Time.captureDeltaTime = 1 / 30f;
            real0 = Time.realtimeSinceStartup;
            f0 = Time.frameCount;
            G.Bought += u => Say($"bought {u.id} {G.Lv(u.id)}", false);
            int words = 0;
            while (G.PlayTime < limit && !G.Finished)
            {
                Shop();
                if (G.Pack.Any(x => Game.Unpack(x).d.Has(Tag.Stick)) || G.Tray.Count(x => Game.Unpack(x).d.Has(Tag.Stick)) >= 3 && !G.Has("valscan"))
                {
                    yield return Home();
                    yield return Read();
                }
                if (G.CountFinds(d => d != null && (d.Has(Tag.CatFood) || d.Has(Tag.Part))) > 0)
                {
                    yield return Home();
                    yield return Deliver();
                }
                var crate = Loose.I.All.FirstOrDefault(x => (x.def.Has(Tag.Crate) || x.def.Has(Tag.Safe) && G.Keys > 0) && !Heap.Inside(x.transform.position) && !x.Busy);
                if (crate) yield return Pry(crate);
                yield return Tidy();
                if (G.Has("blackhole") && trips % 3 == 0) yield return HoleTrip();
                else if (G.Has("vacuum") && trips % 4 != 0) yield return VacuumTrip();
                else yield return HandTrip();
                trips++;
                if (G.WordCount != words)
                {
                    words = G.WordCount;
                    Say($"seed words {words}/12", false);
                }
                Say($"reached the {Defs.LayerName[Defs.LayerAt((float)Stats.Get("deepest"))]} layer");
                foreach (var m in new[] { 10, 50, 200, 1000, 5000, 20000, 100000, 1000000 })
                    if (G.Earned >= m) Say($"earned ${m}");
                if (snaps > 0 && G.PlayTime - lastSnap > snaps)
                {
                    lastSnap = G.PlayTime;
                    var at = GetComponent<AutoTest>();
                    yield return at.Frames(3);
                    at.Snap($"play_{(int)G.PlayTime / 60:00}m{(int)G.PlayTime % 60:00}");
                }
                if (G.PlayTime - lastLog > 120)
                {
                    lastLog = G.PlayTime;
                    Debug.Log($"LOST [{Clock}] ... ${G.Coins:0} earned ${G.Earned:0} trips {trips} burned {Stats.Get("burned")} pos {P.transform.position} " +
                              $"fps {(Time.frameCount - f0) / (Time.realtimeSinceStartup - real0):0} stuck {stuckCount} lost {lost} missed {missed} ok {burnedOk} levels {G.Level.Values.Sum()} " +
                              $"loose {Loose.I.All.Count} objs {FindObjectsByType<Transform>(FindObjectsSortMode.None).Length} ui {Count(Hud.I.Root)} " +
                              $"burn {Stats.Get("earned_burn"):0} read {Stats.Get("earned_read"):0} crate {Stats.Get("earned_crate"):0} rate {G.Rate:0} tray {G.Tray.Count} keys {G.Keys} robot {Robot.Installed}/{Robot.PartsFound} partsheld {G.CountFinds(d => d != null && d.Has(Tag.Part))} deepest {Stats.Get("deepest"):0} pit {PitLow():0.0}");
                }
            }
            Say("time limit", false);
            Debug.Log("LOST loose " + string.Join(" ", Loose.I.All.GroupBy(p => (p.def.name, Heap.Inside(p.transform.position), p.gold, p.Busy))
                                                     .OrderByDescending(g => g.Count()).Take(12).Select(g => $"{g.Key}x{g.Count()}")));
            Debug.Log("LOST loose at " + string.Join(" ", Loose.I.All.Take(15).Select(p => $"{p.def.name}{p.transform.position}")));
            Debug.Log("LOST levels " + string.Join(" ", G.Level.Select(l => l.Key + l.Value)));
            Debug.Log("LOST stats " + string.Join(" ", Stats.All.Select(l => $"{l.Key}={l.Value:0}")));
            Time.captureDeltaTime = 0;
            Done = true;
        }

        static int Count(UnityEngine.UIElements.VisualElement e)
        {
            int n = 1;
            foreach (var c in e.Children()) n += Count(c);
            return n;
        }

        // ---- buying ------------------------------------------------------------------------------------
        static readonly string[] Wish = { "vacuum", "carry", "eff", "tank", "throw", "mouth", "suction", "blow", "nozzle", "walk", "backpack",
                                          "hopper", "streak", "finds", "drones", "dcap", "dspeed", "gas", "lamp", "springs", "lift", "slots", "readspd", "pulse",
                                          "grapple", "reach", "miner", "mspeed", "magnet", "magcap", "magstr", "magrad", "deep", "goldvac", "multi",
                                          "dorder", "prange", "luck", "crypt", "radio", "torch", "torchspd", "crack", "muscles", "turbo", "eddy",
                                          "valscan", "valfetch", "jetpack", "blackhole", "bhsize", "merge" };
        void Shop()
        {
            for (int pass = 0; pass < 20; pass++)
            {
                Up best = null;
                double bp = double.MaxValue;
                foreach (var id in Wish)
                {
                    var u = Upgrades.Get(id);
                    if (u == null || !G.Open(u) || G.Lv(id) >= u.max) continue;
                    double p = u.Price(G.Lv(id));
                    if (id == "vacuum") p *= .5f; // saves for the vacuum first
                    if (p < bp)
                    {
                        bp = p;
                        best = u;
                    }
                }
                if (best == null || !G.CanBuy(best) || !G.Buy(best)) return;
            }
        }

        // ---- moving ------------------------------------------------------------------------------------
        void Aim(Vector3 at)
        {
            var d = at - P.Cam.transform.position;
            P.Yaw = Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
            P.Pitch = Mathf.Clamp(-Mathf.Atan2(d.y, new Vector2(d.x, d.z).magnitude) * Mathf.Rad2Deg, -85, 85);
        }
        IEnumerator WalkTo(Vector3 to, float within, float timeout = 25)
        {
            float t = 0;
            stuckT = 0;
            lastPos = P.transform.position;
            while (t < timeout)
            {
                var d = to - P.transform.position;
                d.y = 0;
                if (d.magnitude < within) break;
                P.Yaw = Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
                P.Pitch = 10;
                I.move = new Vector2(0, 1);
                I.sprint = d.magnitude > 3;
                // hop when blocked
                stuckT += Time.deltaTime;
                if (stuckT > .6f)
                {
                    I.jump = (P.transform.position - lastPos).magnitude < .4f;
                    if (I.jump) stuckCount++;
                    lastPos = P.transform.position;
                    stuckT = 0;
                }
                else I.jump = false;
                t += Time.deltaTime;
                yield return null;
            }
            I.move = Vector2.zero;
            I.jump = I.sprint = false;
            if (t >= timeout) Say($"gave up walking to {to} from {P.transform.position}", false);
        }
        IEnumerator Press(System.Action down, System.Action up, int frames = 1)
        {
            down();
            for (int i = 0; i < frames; i++) yield return null;
            up();
            yield return null;
        }
        /// <summary>Out of the pit: on the deck already, or up the nearest ladder.</summary>
        IEnumerator Home()
        {
            bool onDeck = !Heap.Inside(P.transform.position) && P.transform.position.y > -.4f;
            if (onDeck) yield break;
            // up on the heap near the deck edge: just walk over
            if (P.transform.position.y > -.4f && P.transform.position.z < 4)
            {
                yield return WalkTo(new Vector3(P.transform.position.x, 0, -1.5f), .5f, 6);
                if (!Heap.Inside(P.transform.position)) yield break;
            }
            if (P.transform.position.y > -1.6f && P.transform.position.z < 4)
            {
                // a shallow hole by the deck: just walk up and over the lip
                yield return WalkTo(new Vector3(P.transform.position.x, 0, -1.5f), .5f, 6);
                if (!Heap.Inside(P.transform.position)) yield break;
            }
            var l = Ladder.Nearest(P.transform.position);
            var foot = l.transform.position + l.transform.forward * .7f;
            var start = P.transform.position;
            yield return WalkTo(new Vector3(foot.x, P.transform.position.y, foot.z), .35f, 40);
            var atFoot = P.transform.position;
            float t = 0;
            while (P.transform.position.y < .05f && t < 15)
            {
                P.Yaw = l.transform.eulerAngles.y + 180;
                P.Pitch = -20;
                I.move = new Vector2(0, 1);
                t += Time.deltaTime;
                yield return null;
            }
            for (float k = 0; k < .5f; k += Time.deltaTime) yield return null;
            I.move = Vector2.zero;
            if (P.transform.position.y < -.5f) Say($"could not climb out at {P.transform.position} (from {start}, foot {atFoot}, ladder {l.transform.position})", false);
            else Say("climbed a ladder");
        }

        // ---- digging -----------------------------------------------------------------------------------
        /// <summary>A pile top near the deck that hands can lift, favouring valuable and close.</summary>
        int PickColumn(float range, System.Func<PieceDef, bool> ok, bool sticks = false)
        {
            int best = -1;
            float bs = float.MinValue;
            var me = P.transform.position;
            // with a lamp, work one pit beside a ladder, the way a player chasing the next layer would
            bool pit = G.Has("lamp");
            var site = new Vector3(2, 0, 9);
            for (int k = 0; k < 400; k++)
            {
                var p = pit ? site + new Vector3(Random.Range(-9f, 9f), 0, Random.Range(-6.5f, 9f))
                            : new Vector3(Random.Range(-range, range), 0, 2.4f + Random.Range(0, range * .8f));
                int c = Heap.At(p);
                if (c < 0) continue;
                var top = Heap.I.TopOf(c);
                if (top.def == null || !ok(top.def)) continue;
                float h = Heap.I.Height(c);
                // once there's a lamp, dig down like a player chasing the next layer
                float depth = pit ? Mathf.Max(0, -h) * 4f : -Mathf.Max(0, -h - 1) * 2;
                float s = (sticks && top.def.Has(Tag.Stick) ? 500 : top.def.value) * (top.gold ? 6 : 1) - Vector3.Distance(me, Heap.Centre(c)) * .05f + depth + Random.value * .2f;
                if (s > bs)
                {
                    bs = s;
                    best = c;
                }
            }
            return best;
        }
        IEnumerator HandTrip()
        {
            if (T.Current != Tool.Hands) T.Select(Tool.Hands);
            int c = PickColumn(G.Has("vacuum") ? 16 : 10, d => d.kg <= T.Carry && (!d.Has(Tag.Safe) || G.Keys > 0), true);
            if (c < 0)
            {
                yield return null;
                yield break;
            }
            var top = Heap.Centre(c);
            top.y = Heap.I.Height(c);
            var stand = top + (new Vector3(P.transform.position.x, top.y, P.transform.position.z) - top).normalized * 1.6f;
            yield return WalkTo(stand, .6f);
            // look at it and grab
            for (int i = 0; i < 6 && !T.Held; i++)
            {
                Aim(new Vector3(top.x, Heap.I.Height(c) + .1f, top.z));
                yield return null;
                if (T.LookPiece && T.LookPiece.def.Has(Tag.Crate))
                {
                    I.use = true;
                    for (float t = 0; t < 2; t += Time.deltaTime) yield return null;
                    I.use = false;
                    Say("pried open a crate", false);
                    continue;
                }
                if (T.LookPiece && T.LookPiece.def.Has(Tag.Safe) && G.Keys > 0)
                {
                    yield return Press(() => I.use = I.useDown = true, () => I.use = I.useDown = false);
                    Say("opened a safe", false);
                    continue;
                }
                yield return Press(() => I.fire = I.fireDown = true, () => I.fire = I.fireDown = false);
            }
            if (!T.Held) yield break;
            yield return Home();
            if (T.Held && T.Held.def.Has(Tag.Stick)) yield return Read();
            else if (T.Held && (T.Held.def.Has(Tag.CatFood) || T.Held.def.Has(Tag.Part))) yield return Deliver();
            else yield return BurnHeld();
        }
        /// <summary>Cat food to Nonce, robot parts to the workbench.</summary>
        IEnumerator Deliver()
        {
            for (int pass = 0; pass < 2; pass++)
            {
                bool food = T.Held ? T.Held.def.Has(Tag.CatFood) : G.CountFinds(d => d != null && d.Has(Tag.CatFood)) > 0;
                bool part = T.Held ? T.Held.def.Has(Tag.Part) : G.CountFinds(d => d != null && d.Has(Tag.Part)) > 0;
                if (!food && !part) yield break;
                Usable who = part && !(T.Held && T.Held.def.Has(Tag.CatFood)) ? Robot.I : Cat.I;
                if (!who) yield break;
                for (int tries = 0; tries < 3; tries++)
                {
                    var at = who.transform.position;
                    yield return WalkTo(at, 1.4f, 20);
                    Aim(who.GetComponentInChildren<Collider>() ? who.GetComponentInChildren<Collider>().bounds.center : at + Vector3.up * .3f);
                    yield return null;
                    yield return null;
                    if (T.Looking == who)
                    {
                        int fed = G.CatFed;
                        yield return Press(() => I.use = I.useDown = true, () => I.use = I.useDown = false);
                        Say(food ? $"fed Nonce ({G.CatFed} tins)" : $"fitted a robot part ({Robot.PartsFound} found)", false);
                        break;
                    }
                }
            }
            if (T.Held && (T.Held.def.Has(Tag.CatFood) || T.Held.def.Has(Tag.Part))) T.Drop(true);
        }
        IEnumerator Read()
        {
            var term = Terminal.I.transform;
            yield return WalkTo(term.position + term.forward * 1.7f, .4f);
            Aim(Terminal.I.Screen.bounds.center);
            yield return null;
            yield return null;
            if (T.Looking is Terminal && !T.Looking.CanUse)
            {
                for (float t = 0; t < 4 && !T.Looking.CanUse; t += Time.deltaTime) yield return null; // reader full: wait a moment
            }
            if (T.Looking is Terminal && T.Looking.CanUse)
            {
                yield return Press(() => I.use = I.useDown = true, () => I.use = I.useDown = false);
                Say($"plugged in a stick ({Stats.Get("read"):0} read so far)", false);
            }
            else
            {
                Say($"could not plug in a stick: looking at {(T.Looking ? T.Looking.name : "nothing")}", false);
                T.Drop(true);
            }
        }
        IEnumerator BurnHeld()
        {
            var mouth = Burner.I.Mouth.position;
            yield return WalkTo(mouth + Vector3.forward * 2.6f, .5f);
            if (!T.Held)
            {
                lost++;
                yield break; // dropped on the way
            }
            var piece = T.Held;
            Aim(mouth + Vector3.up * .25f);
            yield return null;
            yield return Press(() => I.fire = I.fireDown = true, () => I.fire = I.fireDown = false);
            for (float t = 0; t < .8f; t += Time.deltaTime) yield return null;
            if (piece.gameObject.activeSelf && piece.def != null)
            {
                missed++;
                if (missed < 6) Say($"missed with {piece.def.name} ({piece.def.kg} kg), it is at {piece.transform.position}", false);
            }
            else burnedOk++;
        }
        /// <summary>Crates the Burner spat out onto the deck: pry them open where they lie.</summary>
        IEnumerator Pry(Piece crate)
        {
            yield return Home();
            if (T.Held) T.Drop(true);
            T.Select(Tool.Hands);
            yield return WalkTo(crate.transform.position, 1.6f, 15);
            Aim(crate.transform.position);
            yield return null;
            yield return null;
            if (T.LookPiece != crate)
            {
                Say($"could not see the crate at {crate.transform.position}", false);
                yield break;
            }
            if (crate.def.Has(Tag.Safe))
            {
                yield return Press(() => I.use = I.useDown = true, () => I.use = I.useDown = false);
                Say("opened a safe on the deck", false);
                yield break;
            }
            I.use = true;
            for (float t = 0; t < 2.2f && crate && crate.gameObject.activeSelf && crate.def != null && crate.def.Has(Tag.Crate); t += Time.deltaTime)
            {
                Aim(crate.transform.position);
                yield return null;
            }
            I.use = false;
            Say("pried open a crate on the deck", false);
        }
        static float PitLow()
        {
            float lo = 99;
            for (float x = -10; x <= 14; x += 1)
                for (float z = 3; z <= 26; z += 1)
                {
                    int c = Heap.At(new Vector3(x, 0, z));
                    if (c >= 0) lo = Mathf.Min(lo, Heap.I.Height(c));
                }
            return lo;
        }
        /// <summary>Pick up the small finds lying on the deck (crate loot) and post them into the tray through the Burner.</summary>
        readonly HashSet<Piece> skip = new HashSet<Piece>();
        IEnumerator Tidy()
        {
            for (int n = 0; n < 4; n++)
            {
                var p = Loose.I.All.FirstOrDefault(x => x && x.def != null && Game.Trayable(x.def) && !x.Busy && !Heap.Inside(x.transform.position) && !skip.Contains(x)
                                                       && x.transform.position.y > -.4f && x.rb && x.rb.linearVelocity.sqrMagnitude < .1f);
                if (!p) yield break;
                yield return Home();
                if (T.Held) T.Drop(true);
                T.Select(Tool.Hands);
                yield return WalkTo(p.transform.position, 1.3f, 12);
                for (int i = 0; i < 4 && !T.Held && p && p.gameObject.activeSelf; i++)
                {
                    Aim(p.transform.position);
                    yield return null;
                    yield return Press(() => I.fire = I.fireDown = true, () => I.fire = I.fireDown = false);
                }
                if (!T.Held)
                {
                    Say($"could not pick up the {p.def.name} at {p.transform.position}", false);
                    skip.Add(p);
                    yield break;
                }
                Say($"picked up a {T.Held.def.name} from the deck", false);
                yield return BurnHeld();
            }
        }
        /// <summary>Stand at the rim and throw black holes (and The Merge) into the pit.</summary>
        IEnumerator HoleTrip()
        {
            yield return Home();
            yield return WalkTo(new Vector3(2, 0, 1.2f), .6f);
            T.Select(Tool.BlackHole);
            for (int i = 0; i < 4; i++)
            {
                var c = Heap.At(new Vector3(2, 0, 12));
                var at = new Vector3(2 + Random.Range(-5f, 5f), c >= 0 ? Heap.I.Height(c) : -10, 12 + Random.Range(-2f, 6f));
                Aim(at);
                yield return null;
                if (G.Has("merge") && T.MergeCool <= 0)
                {
                    yield return Press(() => I.alt = I.altDown = true, () => I.alt = I.altDown = false);
                    Say("called The Merge", false);
                    for (float t = 0; t < 5; t += Time.deltaTime) yield return null;
                }
                yield return Press(() => I.fire = I.fireDown = true, () => I.fire = I.fireDown = false);
                for (float t = 0; t < 2.8f; t += Time.deltaTime) yield return null;
            }
            T.Select(Tool.Hands);
        }
        IEnumerator VacuumTrip()
        {
            T.Select(Tool.Vacuum);
            int c = PickColumn(14, d => d.kg <= T.Suction);
            if (c < 0)
            {
                yield return null;
                yield break;
            }
            var top = Heap.Centre(c);
            top.y = Heap.I.Height(c);
            var stand = top + (new Vector3(P.transform.position.x, top.y, P.transform.position.z) - top).normalized * 2.2f;
            yield return WalkTo(stand, .8f);
            I.fire = I.fireDown = true;
            float spin = 0;
            for (float t = 0; t < 10 && G.Tank.Count < T.TankMax; t += Time.deltaTime)
            {
                spin += Time.deltaTime;
                Aim(top + new Vector3(Mathf.Sin(spin * 1.3f) * 1.5f, -.2f, Mathf.Cos(spin * 1.1f) * 1.5f));
                I.fireDown = false;
                yield return null;
            }
            I.fire = false;
            yield return Home();
            var mouth = Burner.I.Mouth.position;
            yield return WalkTo(mouth + Vector3.forward * 3.5f, .6f);
            if (P.transform.position.y < -.5f) Say($"vacuum trip: still in the pit at {P.transform.position}", false);
            I.alt = I.altDown = true;
            for (float t = 0; t < 15 && G.Tank.Count > 0; t += Time.deltaTime)
            {
                Aim(mouth + Vector3.up * .1f);
                yield return null;
            }
            I.alt = I.altDown = false;
            for (float t = 0; t < .5f; t += Time.deltaTime) yield return null;
        }
    }
}
