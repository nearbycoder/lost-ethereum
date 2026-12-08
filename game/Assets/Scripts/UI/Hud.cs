using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;

namespace LostEth
{
    /// <summary>Everything drawn over the game while playing: money, goal, crosshair, tools, meters, toasts and markers.</summary>
    [DefaultExecutionOrder(-20)]
    public class Hud : MonoBehaviour
    {
        public static Hud I;
        public VisualElement Root, Play;
        Label coins, left, leftSub, lookT, lookS, prompt, goalT, goalS, wordsT, packT, keysT, gainT, streakT, gasT, meterT, progT, savedT;
        VisualElement cashCard;
        VisualElement cross, look, goal, meter, meterFill, prog, progFill, streak, streakFill, gas, toasts, marks, tools, bigWord, ach, tipCard, flash;
        readonly List<VisualElement> slots = new List<VisualElement>();
        double shown, gainAcc;
        float gainT0, savedT0 = -9, flashA;
        int lastSlots = -1;

        public static bool Floats = true, Hidden;
        /// <summary>Filming: only what happens in the world shows (pay pop-ups, flashes, the seed word plate).</summary>
        public static bool Trailer;
        bool trailerWas;
        VisualElement barT, barB, fade;
        void Awake()
        {
            I = this;
            gameObject.AddComponent<TouchPad>(); // hides itself away from phones and tablets
        }

        /// <summary>Interface size: small, medium or large.</summary>
        public static void Scale(int i)
        {
            if (!I) return;
            var d = I.GetComponent<UIDocument>().panelSettings;
            float k = new[] { .85f, 1, 1.2f }[Mathf.Clamp(i, 0, 2)];
            d.referenceResolution = Vector2Int.RoundToInt(new Vector2(1920, 1080) / k);
        }
        /// <summary>Black bars for scripted moments.</summary>
        public void Bars(bool on)
        {
            barT?.EnableInClassList("on", on);
            barB?.EnableInClassList("on", on);
            Play?.EnableInClassList("cine", on);
        }
        public void FadeTo(float a)
        {
            if (fade != null) fade.style.opacity = a;
        }

        void Start()
        {
            var doc = GetComponent<UIDocument>();
            Root = doc.rootVisualElement;
            Root.AddToClassList("root");
            Play = Root.El("fill", "hud");
            flash = Play.El("fill", "flash");
            marks = Play.El("fill", "marks");

            // goal, top-left
            goal = Play.El("card goal", "goal");
            var gr = goal.El("row");
            gr.Icon("target", "icon gi");
            var gc = gr.El("grow");
            goalT = gc.Text("", "gt h");
            goalS = gc.Text("", "gs");
            var wr = goal.El("row words");
            wr.Icon("key", "icon wi");
            wordsT = wr.Text("", "wt");

            // money and the counter, top-right
            var money = Play.El("money", "money");
            var mr = money.El("card row cash");
            cashCard = mr;
            mr.El("coin");
            coins = mr.Text("0", "coins h");
            gainT = money.Text("", "gain h");
            var lc = money.El("card left");
            left = lc.Text("", "lt h");
            leftSub = lc.Text("pieces of junk left", "ls");

            // the middle of the screen
            cross = Play.El("cross", "cross");
            look = Play.El("look", "look");
            lookT = look.Text("", "lt h");
            lookS = look.Text("", "ls");
            prompt = Play.Text("", "prompt", "prompt");
            prog = Play.El("prog", "prog");
            progT = prog.Text("", "pt");
            progFill = prog.El("bar").El("fill");

            // streak and gas spike, right of centre
            streak = Play.El("streak", "streak");
            streakT = streak.Text("", "st h");
            streakFill = streak.El("bar").El("fill");
            gas = Play.El("gas", "gas");
            gasT = gas.Text("", "h");

            // tools along the bottom
            var bottom = Play.El("bottom", "bottom");
            meter = bottom.El("meter");
            meterT = meter.Text("", "mt");
            meterFill = meter.El("bar").El("fill");
            tools = bottom.El("row tools");

            // backpack and keys, bottom-left
            var bag = Play.El("bag row", "bag");
            bag.Icon("backpack", "icon");
            packT = bag.Text("", "h");
            bag.Icon("key", "icon k");
            keysT = bag.Text("", "h");

            toasts = Play.El("toasts", "toasts");
            savedT = Play.Text("Saved", "saved h", "saved");
            bigWord = Play.El("bigword", "bigword");
            ach = Play.El("ach row", "ach");
            tipCard = Play.El("tipcard", "tipcard");

            barT = Root.El("bars top");
            barB = Root.El("bars bot");
            fade = Root.El("fill fade", "fade");
            fade.style.opacity = 0;
            Game.I.Changed += Refresh;
            In.Changed += Refresh;
            Refresh();
        }

        public static string Money(double v)
        {
            if (v < 0) return "-" + Money(-v);
            if (v < .05) return "$0";
            if (v < 1000) return "$" + (v < 10 ? v.ToString("0.0") : v.ToString("0"));
            if (v < 1e6) return "$" + v.ToString("#,0");
            string[] u = { "M", "B", "T", "Qa", "Qi" };
            int i = 0;
            v /= 1e6;
            while (v >= 1000 && i < u.Length - 1)
            {
                v /= 1000;
                i++;
            }
            return "$" + v.ToString(v < 10 ? "0.00" : v < 100 ? "0.0" : "0") + u[i];
        }
        public static string Count(long n) => n.ToString("#,0");

        public void Poke() => Refresh();

        void Refresh()
        {
            if (Root == null) return;
            var g = Game.I;
            bool pack = g.Has("backpack");
            packT.text = pack ? $"{g.Pack.Count}/{g.PackSize}" : "";
            packT.Show(pack);
            packT.parent.Q(className: "icon")?.Show(pack);
            packT.parent.Show(pack || g.Keys > 0); // nothing to count yet: no empty box
            keysT.text = g.Keys.ToString();
            keysT.parent.Q(className: "k")?.Show(g.Keys > 0);
            keysT.Show(g.Keys > 0);
            wordsT.text = $"Seed phrase  {g.WordCount}/12";
            int owned = System.Enum.GetValues(typeof(Tool)).Cast<Tool>().Count(t => Tools.I && Tools.I.Owns(t));
            if (owned != lastSlots)
            {
                lastSlots = owned;
                tools.Clear();
                slots.Clear();
                foreach (Tool t in System.Enum.GetValues(typeof(Tool)))
                {
                    if (!Tools.I || !Tools.I.Owns(t)) continue;
                    var s = tools.El("slot");
                    s.userData = t;
                    s.Text(((int)t + 1).ToString(), "n");
                    s.Icon("t_" + t.ToString().ToLowerInvariant());
                    s.Text(Tools.Name(t), "nm");
                    slots.Add(s);
                }
            }
            Goal();
        }

        /// <summary>The one thing to do next, always on screen, so nobody wonders what the game wants.</summary>
        void Goal()
        {
            var g = Game.I;
            string t, s;
            if (Stats.Get("burned") < 3)
            {
                t = "Burn some junk";
                s = In.Say("Pick up a piece with [LMB], walk to the Burner and throw it in with [LMB].");
            }
            else if (!g.Has("vacuum") && g.Coins < 200)
            {
                t = "Save up $200 for the scrap vacuum";
                s = $"{Money(g.Coins)} of $200. Bigger pieces pay more.";
            }
            else if (!g.Has("vacuum"))
            {
                t = "Buy the scrap vacuum";
                s = In.Say("Open the Scrap Exchange with [TAB], or walk up to the kiosk.");
            }
            else if (Stats.Get("read") < 1)
            {
                t = "Find a USB stick";
                s = "They're small and colourful. Read them at the Stick Reader beside the Burner.";
            }
            else if (g.WordCount < 12)
            {
                t = "Recover your 12 seed words";
                s = g.Flags.Contains("walletfound") ? "You found the wallet. Now find the words that unlock it." : NextHint();
            }
            else if (!g.Finished)
            {
                t = "Find your hardware wallet";
                s = "Its signal is marked. It's deep in the Old harbour.";
            }
            else
            {
                t = "You did it. 7,500 ETH.";
                s = "Keep digging if you like: the heap is still there.";
            }
            goalT.text = t;
            goalS.text = s;
        }
        string NextHint()
        {
            var g = Game.I;
            for (int i = 0; i < 12; i++)
                if (!g.Words[i] && (i < 5 || i == 5 && Stats.Get("read") > 4 || i >= 6))
                    return "Next: " + Game.WordHints[i] + ".";
            return "";
        }

        void Update()
        {
            if (Root == null) return;
            var g = Game.I;
            Play.Show(!g.InMenu && !Hidden);
            if (g.InMenu) return;
            Play.EnableInClassList("faded", g.Paused || Cine.Playing);
            Play.EnableInClassList("gone", Shop.Showing);
            if (Trailer != trailerWas)
            {
                trailerWas = Trailer;
                foreach (var c in Play.Children())
                    c.style.visibility = !Trailer || c.name == "marks" || c.name == "flash" || c.name == "bigword" ? StyleKeyword.Null : (StyleEnum<Visibility>)Visibility.Hidden;
            }

            // money counts up rather than jumping
            shown = shown < g.Coins ? System.Math.Min(g.Coins, shown + System.Math.Max((g.Coins - shown) * Time.unscaledDeltaTime * 8, 1)) : g.Coins;
            coins.text = Money(shown);
            left.text = Count(Heap.I.Left);
            if (Time.unscaledTime - gainT0 > 1.6f) gainAcc = 0;
            gainT.style.opacity = Mathf.Clamp01(1.6f - (Time.unscaledTime - gainT0)) * 1.5f;

            // the crosshair and what it points at
            var tl = Tools.I;
            bool show = tl && tl.LookText != null;
            look.Show(show);
            if (show)
            {
                lookT.text = tl.LookText;
                lookS.text = tl.LookSub;
                look.EnableInClassList("bad", tl.LookBad);
            }
            cross.EnableInClassList("on", show || tl && tl.Looking);
            string pr = tl && tl.Looking ? In.Say(tl.Looking.Prompt) : null;
            if (tl && tl.Held && pr == null)
                pr = In.Say(Burner.I && (Burner.I.Mouth.position - g.Player.transform.position).sqrMagnitude < 100
                                ? "[LMB] Throw   [RMB] Put down" + (g.Has("backpack") ? "   [F] Backpack" : "")
                                : "[LMB] Throw   [RMB] Put down" + (g.Has("backpack") ? "   [F] Backpack" : ""));
            prompt.text = pr ?? "";
            prompt.Show(pr != null);
            prog.Show(tl && tl.Progress > 0);
            if (tl && tl.Progress > 0)
            {
                progT.text = tl.ProgressText;
                progFill.style.width = Length.Percent(tl.Progress * 100);
            }

            // tool meter: the tank, or the magnet's load
            bool vac = tl && tl.Current == Tool.Vacuum, mag = tl && tl.Current == Tool.Magnet;
            meter.Show(vac || mag);
            if (vac)
            {
                meterT.text = $"Tank  {g.Tank.Count}/{tl.TankMax}";
                meterFill.style.width = Length.Percent(100f * g.Tank.Count / Mathf.Max(1, tl.TankMax));
                meter.EnableInClassList("full", g.Tank.Count >= tl.TankMax);
            }
            else if (mag)
            {
                meterT.text = $"Magnet  {tl.ClumpCount}/{g.Val("magcap"):0}   {Tools.Kg(tl.MagLoad)} of {Tools.Kg(tl.MagMax)}";
                meterFill.style.width = Length.Percent(100f * tl.ClumpCount / Mathf.Max(1, g.Val("magcap")));
                meter.EnableInClassList("full", false);
            }
            foreach (var s in slots) s.EnableInClassList("on", tl && (Tool)s.userData == tl.Current);

            // burn streak
            var b = Burner.I;
            bool st = b && b.Streak >= 3 && g.Has("streak");
            streak.EnableInClassList("on", st);
            if (st)
            {
                streakT.text = $"STREAK ×{1 + b.StreakBonus:0.00}";
                streakFill.style.width = Length.Percent(Mathf.Clamp01(1 - (Time.time - b.StreakT) / 2.2f) * 100);
            }
            gas.EnableInClassList("on", g.GasLeft > 0);
            gas.EnableInClassList("low", ach != null && ach.ClassListContains("on")); // step under an achievement card
            if (g.GasLeft > 0) gasT.text = $"GAS SPIKE ×2   {g.GasLeft:0}s";

            savedT.style.opacity = Mathf.Clamp01(2 - (Time.unscaledTime - savedT0));
            flashA = Mathf.MoveTowards(flashA, 0, Time.unscaledDeltaTime * 2);
            flash.style.opacity = flashA;
            Marks();
            Toasts();
        }

        // ---- money popping up --------------------------------------------------------------------------
        float popT;
        public void Gain(double v, Vector3? at)
        {
            gainAcc += v;
            gainT0 = Time.unscaledTime;
            if (v >= Mathf.Max(50, (float)Game.I.Coins * .05f)) // a payout that matters: the cash card jumps
            {
                cashCard.RemoveFromClassList("bump");
                cashCard.schedule.Execute(() => cashCard.AddToClassList("bump")).StartingIn(10);
                cashCard.schedule.Execute(() => cashCard.RemoveFromClassList("bump")).StartingIn(180);
            }
            gainT.text = "+" + Money(gainAcc);
            if (Time.unscaledTime - popT > .08f)
            {
                popT = Time.unscaledTime;
                gainT.RemoveFromClassList("pop");
                gainT.schedule.Execute(() => gainT.AddToClassList("pop")).StartingIn(10);
            }
            if (at.HasValue && v >= .5f && Floats) Float(at.Value, "+" + Money(v), v);
        }
        class Fl
        {
            public Label e;
            public Vector3 p;
            public float t, born;
            public double v;
        }
        readonly List<Fl> floats = new List<Fl>();
        void Float(Vector3 p, string s, double v)
        {
            // a burst of burns in one spot (a tank of scrap tipped into the Burner) adds up in one number instead of a pile
            foreach (var f in floats)
                if (Time.unscaledTime - f.born < .6f && (f.p - p).sqrMagnitude < 2.5f)
                {
                    f.v += v;
                    f.e.text = "+" + Money(f.v);
                    f.e.EnableInClassList("big", f.v >= 1000);
                    f.t = Mathf.Max(f.t, Time.unscaledTime - .25f);
                    return;
                }
            if (floats.Count > 14) return;
            var l = marks.Text(s, "float h");
            l.EnableInClassList("big", v >= 1000);
            floats.Add(new Fl { e = l, p = p + Random.insideUnitSphere * .3f, t = Time.unscaledTime, born = Time.unscaledTime, v = v });
        }

        // ---- markers in the world -----------------------------------------------------------------------
        class Mk
        {
            public VisualElement e;
            public Vector3 p;
            public float until;
        }
        readonly List<Mk> mks = new List<Mk>();
        VisualElement beacon;
        public void Mark(Vector3 p, PieceDef d, float t)
        {
            var e = marks.El("mark" + (d == null ? " gold" : d.Has(Tag.Crate) || d.Has(Tag.Safe) ? " crate" : " find"));
            e.Icon(d == null ? "coin" : d.Has(Tag.Stick) ? "stick" : d.Has(Tag.Crate) || d.Has(Tag.Safe) ? "crate" : d.Has(Tag.CatFood) ? "cat" : "gear");
            mks.Add(new Mk { e = e, p = p, until = Time.time + t });
        }
        void Marks()
        {
            var cam = Game.I.Player ? Game.I.Player.Cam : null;
            if (!cam) return;
            float sw = Root.layout.width, sh = Root.layout.height;
            bool Place(VisualElement e, Vector3 p, bool clamp)
            {
                var v = cam.WorldToViewportPoint(p);
                bool behind = v.z < 0;
                if (behind && !clamp)
                {
                    e.style.display = DisplayStyle.None;
                    return false;
                }
                e.style.display = DisplayStyle.Flex;
                if (behind) v = new Vector3(1 - v.x, 0, v.z);
                if (clamp)
                {
                    v.x = Mathf.Clamp(v.x, .04f, .96f);
                    v.y = Mathf.Clamp(v.y, .08f, .92f);
                }
                e.style.left = v.x * sw;
                e.style.top = (1 - v.y) * sh;
                return true;
            }
            for (int i = mks.Count - 1; i >= 0; i--)
            {
                var m = mks[i];
                if (Time.time > m.until)
                {
                    m.e.RemoveFromHierarchy();
                    mks.RemoveAt(i);
                    continue;
                }
                Place(m.e, m.p, false);
                m.e.style.opacity = Mathf.Clamp01(m.until - Time.time);
            }
            for (int i = floats.Count - 1; i >= 0; i--)
            {
                var f = floats[i];
                float a = Time.unscaledTime - f.t;
                if (a > 1.3f)
                {
                    f.e.RemoveFromHierarchy();
                    floats.RemoveAt(i);
                    continue;
                }
                Place(f.e, f.p + Vector3.up * (a * 1.2f), false);
                f.e.style.opacity = Mathf.Clamp01(1.3f - a) * 1.4f;
            }
            // once the phrase is complete, the wallet's signal shows where it lies
            bool want = Game.I.Flags.Contains("phrase") && !Game.I.Finished;
            Vector3 wp = default;
            if (want)
            {
                if (Heap.I.Planted.Count > 0)
                {
                    var kv = Heap.I.Planted.First();
                    wp = Heap.Centre(kv.Key);
                    wp.y = kv.Value.y;
                }
                else
                {
                    var w = Loose.I.All.FirstOrDefault(p => p.def.Has(Tag.Wallet));
                    if (w) wp = w.transform.position;
                    else want = false;
                }
            }
            if (want && beacon == null)
            {
                beacon = marks.El("mark beacon");
                beacon.Icon("wallet");
                beacon.Text("", "d");
            }
            if (beacon != null)
            {
                beacon.Show(want);
                if (want)
                {
                    Place(beacon, wp, true);
                    beacon.Q<Label>().text = $"Your wallet  {(wp - Game.I.Player.transform.position).magnitude:0} m";
                }
            }
        }

        // ---- messages ------------------------------------------------------------------------------------
        readonly List<(VisualElement e, float t)> live = new List<(VisualElement, float)>();
        string lastToast;
        float lastToastT;
        public void Toast(string s, string icon = null)
        {
            if (Root == null) return;
            if (s == lastToast && Time.unscaledTime - lastToastT < 2.5f) return;
            lastToast = s;
            lastToastT = Time.unscaledTime;
            // the same message again just stays up longer rather than stacking
            for (int i = 0; i < live.Count; i++)
                if (live[i].e.userData as string == s)
                {
                    var same = live[i].e;
                    live.RemoveAt(i);
                    live.Add((same, Time.unscaledTime));
                    same.BringToFront();
                    same.AddToClassList("on");
                    return;
                }
            var e = toasts.El("toast row");
            e.userData = s;
            if (icon != null) e.Icon(icon);
            e.Text(In.Say(s), "tt");
            live.Add((e, Time.unscaledTime));
            if (live.Count > 4)
            {
                live[0].e.RemoveFromHierarchy();
                live.RemoveAt(0);
            }
            e.schedule.Execute(() => e.AddToClassList("on")).StartingIn(10);
        }
        void Toasts()
        {
            for (int i = live.Count - 1; i >= 0; i--)
            {
                float a = Time.unscaledTime - live[i].t;
                if (a > 5.5f)
                {
                    live[i].e.RemoveFromHierarchy();
                    live.RemoveAt(i);
                }
                else if (a > 5) live[i].e.RemoveFromClassList("on");
            }
        }
        public void Saved() => savedT0 = Time.unscaledTime;
        public void Flash(float a) => flashA = Mathf.Max(flashA, a);

        /// <summary>A seed word, shown big in the middle of the screen.</summary>
        public void Word(int which)
        {
            if (bigWord == null) return;
            bigWord.Clear();
            bigWord.Text($"SEED WORD #{which + 1}", "k");
            bigWord.Text(Game.Phrase[which].ToUpperInvariant(), "w h");
            bigWord.Text($"{Game.I.WordCount} of 12 found", "c");
            var grid = bigWord.El("ptags"); // the same stamped tags as the pause menu and the end card
            for (int i = 0; i < 12; i++)
            {
                var c = grid.El("row ptag" + (Game.I.Words[i] ? " got" : "") + (i == which ? " new" : ""));
                c.Text($"{i + 1:00}", "ptn");
                c.Text(Game.I.Words[i] ? Game.Phrase[i] : "????", "ptw");
            }
            bigWord.AddToClassList("on");
            Sfx.Play("word", .9f);
            Flash(.35f);
            CancelInvoke(nameof(HideWord));
            Invoke(nameof(HideWord), 5.5f);
        }
        void HideWord() => bigWord.RemoveFromClassList("on");
        /// <summary>Clear the big middle-of-screen moments (a cutscene is about to take over).</summary>
        public void Quiet()
        {
            CancelInvoke();
            bigWord?.RemoveFromClassList("on");
            tipCard?.RemoveFromClassList("on");
            ach?.RemoveFromClassList("on");
        }

        public void Achievement(string title, string desc)
        {
            ach.Clear();
            ach.Icon("trophy");
            var c = ach.El();
            c.Text("ACHIEVEMENT", "k");
            c.Text(title, "t h");
            c.Text(desc, "s");
            ach.AddToClassList("on");
            Sfx.Play("achievement", .7f);
            CancelInvoke(nameof(HideAch));
            Invoke(nameof(HideAch), 4.5f);
        }
        void HideAch() => ach.RemoveFromClassList("on");

        /// <summary>A short explanation, the first time the player meets something.</summary>
        public void Tip(string icon, string title, string text)
        {
            tipCard.Clear();
            var r = tipCard.El("row");
            r.Icon(icon, "icon ti");
            r.Text(title, "t h");
            tipCard.Text(In.Say(text), "s");
            tipCard.AddToClassList("on");
            Sfx.Play("tip", .5f);
            CancelInvoke(nameof(HideTip));
            Invoke(nameof(HideTip), 9);
        }
        void HideTip() => tipCard.RemoveFromClassList("on");
    }
}
