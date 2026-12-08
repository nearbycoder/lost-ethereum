using System.Collections.Generic;
using System.Linq;
using System.Runtime.CompilerServices;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UIElements;

namespace LostEth
{
    /// <summary>
    /// Title screen, save slots, pause, settings, stats and guide, plus moving around any menu with a controller:
    /// the d-pad or stick moves a glowing ring between buttons, [OK] presses, [BACK] goes back.
    /// </summary>
    [DefaultExecutionOrder(-10)]
    public class Menus : MonoBehaviour
    {
        public static Menus I;
        VisualElement title, slots, pause, settings, confirm, page;
        readonly List<VisualElement> extra = new List<VisualElement>();
        Game G;
        VisualElement Root => Hud.I.Root;
        public bool Open => title == null && (slots != null || pause != null || settings != null || confirm != null || page != null || extra.Count > 0);
        Volume blur;
        DepthOfField dof;
        float camT;

        void Awake() => I = this;
        void OnDestroy() => In.Unplugged -= Unplugged;
        void Start()
        {
            G = Game.I;
            blur = new GameObject("Menu blur").AddComponent<Volume>();
            blur.isGlobal = true;
            blur.priority = 50;
            blur.weight = 0;
            var d = dof = blur.profile.Add<DepthOfField>(true);
            d.mode.value = DepthOfFieldMode.Gaussian;
            d.gaussianStart.value = 0;
            d.gaussianEnd.value = .1f;
            d.gaussianMaxRadius.value = 1.5f;
            d.highQualitySampling.value = true;
            ring = Root.El("ring");
            ring.El("ringglow");
            ring.El("ringin");
            ring.style.opacity = 0;
            Settings.Load();
            Title();
            In.Unplugged += Unplugged;
        }

        void Cursor(bool free)
        {
            UnityEngine.Cursor.lockState = free ? CursorLockMode.None : CursorLockMode.Locked;
            UnityEngine.Cursor.visible = free && In.Arrow;
            if (!free) In.Hush();
        }

        // ---- building pages ---------------------------------------------------------------------------
        public VisualElement Veil(string cls = "", string name = null, bool fade = true)
        {
            var v = Root.El(("fill veil " + (fade ? "pre " : "") + cls).Trim(), name);
            v.pickingMode = PickingMode.Position;
            v.schedule.Execute(() => v.RemoveFromClassList("pre")).StartingIn(15);
            return v;
        }
        public VisualElement Box(VisualElement veil, string head, string cls = "")
        {
            var b = veil.El(("panel box " + cls).Trim());
            b.El("tread");
            b.El("foothaz");
            var h = b.El("boxhead row");
            h.El("stripe");
            h.El("plaque").Text(head, "h");
            h.El("stripe r");
            return b;
        }
        /// <summary>Menu rows slide in one after another.</summary>
        static void Stagger(VisualElement list)
        {
            int i = 0;
            foreach (var c in list.Children())
            {
                c.AddToClassList("enter");
                var e = c;
                e.schedule.Execute(() => e.RemoveFromClassList("enter")).StartingIn(40 + 45 * i++);
            }
        }
        static void Close(ref VisualElement e)
        {
            e?.RemoveFromHierarchy();
            e = null;
        }
        /// <summary>Another script's page (the Exchange) that the controller should be able to move around.</summary>
        public void Opened(VisualElement v)
        {
            extra.Add(v);
            Cursor(true);
        }
        public void Closed(VisualElement v)
        {
            extra.Remove(v);
            if (!Open && !G.InMenu) Cursor(false);
        }

        // ---- controller focus ----------------------------------------------------------------------------
        VisualElement at, ring;
        VisualElement Top => confirm ?? settings ?? page ?? slots ?? pause ?? extra.LastOrDefault() ?? title;
        readonly ConditionalWeakTable<VisualElement, VisualElement> places = new ConditionalWeakTable<VisualElement, VisualElement>();
        static readonly ConditionalWeakTable<VisualElement, System.Action> hovered = new ConditionalWeakTable<VisualElement, System.Action>();
        public static readonly ConditionalWeakTable<VisualElement, System.Action<int>> Adjust = new ConditionalWeakTable<VisualElement, System.Action<int>>();
        public static void Hovered(VisualElement e, System.Action a)
        {
            hovered.Remove(e);
            hovered.Add(e, a);
        }
        void Unplugged()
        {
            if (!G.InMenu && !Open && !Cine.Playing && In.Bot == null) Pause();
        }
        static bool Usable(VisualElement e) => e.resolvedStyle.display != DisplayStyle.None && e.worldBound.width > 0 && e.panel != null;
        VisualElement Default(VisualElement top)
        {
            if (places.TryGetValue(top, out var was) && was.panel != null && Usable(was) && top.Contains(was)) return was;
            var all = top.Query(null, "nav").Where(Usable).ToList();
            return all.FirstOrDefault(e => e.ClassListContains("first")) ?? all.FirstOrDefault();
        }
        void Focus(VisualElement e)
        {
            at?.RemoveFromClassList("focus");
            at = e;
            if (e == null) return;
            e.AddToClassList("focus");
            if (In.Device == Device.Pad) Debug.Log($"LOST focus {(e is TextElement t0 ? t0.text : e.name)}");
            if (Top is VisualElement t)
            {
                places.Remove(t);
                places.Add(t, e);
            }
            for (var p = e.parent; p != null; p = p.parent)
                if (p is ScrollView v)
                {
                    v.ScrollTo(e);
                    break;
                }
            if (hovered.TryGetValue(e, out var h)) h?.Invoke();
        }
        float navT;
        Vector2Int lastNav;
        /// <summary>The stick and d-pad move one step at a time, then repeat if held.</summary>
        Vector2Int NavStep()
        {
            var v = In.Nav;
            var d = new Vector2Int(Mathf.Abs(v.x) > .5f ? (int)Mathf.Sign(v.x) : 0, Mathf.Abs(v.y) > .5f ? (int)Mathf.Sign(v.y) : 0);
            if (d.x != 0 && d.y != 0)
            {
                if (Mathf.Abs(v.x) > Mathf.Abs(v.y)) d.y = 0;
                else d.x = 0;
            }
            if (d == Vector2Int.zero)
            {
                lastNav = d;
                return d;
            }
            if (d != lastNav)
            {
                lastNav = d;
                navT = Time.unscaledTime + .38f;
                return d;
            }
            if (Time.unscaledTime > navT)
            {
                navT = Time.unscaledTime + .09f;
                return d;
            }
            return Vector2Int.zero;
        }
        void Navigate()
        {
            var top = Top;
            if (top != null && UnityEngine.Cursor.lockState != CursorLockMode.Locked) UnityEngine.Cursor.visible = In.Arrow;
            bool keysNav = In.Device == Device.Keys && In.Nav != Vector2.zero;
            if (top == null || In.Device != Device.Pad && !keysNav && at == null)
            {
                if (at != null && In.Device != Device.Pad) Focus(null);
                return;
            }
            if (at != null && (at.panel == null || !top.Contains(at) || !Usable(at)))
            {
                at.RemoveFromClassList("focus");
                at = null;
            }
            var d = NavStep();
            if (at == null)
            {
                Focus(Default(top));
                return;
            }
            if (d.x != 0 && Adjust.TryGetValue(at, out var change)) change(d.x);
            else if (d != Vector2Int.zero)
            {
                Vector2 c = at.worldBound.center, dir = new Vector2(d.x, -d.y);
                VisualElement best = null;
                float score = 1e9f;
                foreach (var e in top.Query(null, "nav").ToList())
                {
                    if (e == at || !Usable(e)) continue;
                    Vector2 v = e.worldBound.center - c;
                    float ahead = Vector2.Dot(v, dir), side = Mathf.Abs(Vector2.Dot(v, new Vector2(dir.y, dir.x)));
                    if (ahead < 4) continue;
                    float k = ahead + side * 2.4f;
                    if (k < score)
                    {
                        score = k;
                        best = e;
                    }
                }
                if (best != null)
                {
                    Focus(best);
                    Sfx.Play("hover", .3f);
                }
            }
            if (Mathf.Abs(In.Reel) > .2f && top.Q<ScrollView>() is ScrollView sv)
                sv.scrollOffset -= new Vector2(0, In.Reel * 1500 * Time.unscaledDeltaTime);
            if (In.OkDown && at?.userData is System.Action a) a();
        }
        /// <summary>A glowing ring glides to whatever the controller has selected.</summary>
        void Ring()
        {
            bool on = at != null && at.panel != null && Usable(at);
            float dt = Time.unscaledDeltaTime;
            ring.style.opacity = Mathf.MoveTowards(ring.style.opacity.value, on ? 1 : 0, dt * 9);
            if (!on) return;
            ring.BringToFront();
            var r = Root.WorldToLocal(at.worldBound);
            float k = ringAt.width < 1 || ring.style.opacity.value < .2f ? 1 : 1 - Mathf.Exp(-dt * 26);
            ringAt = new Rect(Vector2.Lerp(ringAt.position, r.position, k), Vector2.Lerp(ringAt.size, r.size, k));
            float m = 6 + Mathf.Sin(Time.unscaledTime * 5) * 1.5f;
            ring.style.left = ringAt.x - m;
            ring.style.top = ringAt.y - m;
            ring.style.width = ringAt.width + m * 2;
            ring.style.height = ringAt.height + m * 2;
        }
        Rect ringAt;

        void Back()
        {
            if (In.Listening != null) return;
            Sfx.Play("close", .4f);
            if (confirm != null) Close(ref confirm);
            else if (settings != null) CloseSettings();
            else if (page != null) Close(ref page);
            else if (slots != null) Close(ref slots);
            else if (extra.Count > 0 && Shop.Showing) Shop.I.Close();
            else if (pause != null) Resume();
        }

        void Update()
        {
            In.Track();
            In.Tick();
            if (In.Listening != null)
            {
                In.Listen();
                return;
            }
            Navigate();
            SettingsTabs();
            bool open = Open;
            blur.weight = Mathf.MoveTowards(blur.weight, open || G.InMenu ? 1 : 0, Time.unscaledDeltaTime * 6);
            // on the bare title screen only the far distance goes soft, so the deck still reads behind the menu
            bool bare = G.InMenu && pause == null && page == null && settings == null && slots == null && confirm == null;
            dof.gaussianStart.value = Mathf.MoveTowards(dof.gaussianStart.value, bare ? 30 : 0, Time.unscaledDeltaTime * 120);
            dof.gaussianEnd.value = Mathf.MoveTowards(dof.gaussianEnd.value, bare ? 160 : .1f, Time.unscaledDeltaTime * 640);
            // a dialog over the title pushes the title panel back so the two never read as one
            title?.EnableInClassList("behind", Top != title);
            if (G.InMenu)
            {
                if ((In.EscDown || In.BackDown) && Top != title) Back();
                return;
            }
            if (Cine.Playing && !open)
            {
                if (In.EscDown) Pause();
                return;
            }
            if (Shop.Showing && confirm == null && settings == null && pause == null) return;
            if (In.EscDown || In.BackDown && open)
            {
                if (open) Back();
                else if (In.EscDown) Pause();
            }
        }
        void LateUpdate()
        {
            Ring();
            if (G.InMenu) MenuCam();
        }
        void OnApplicationFocus(bool f)
        {
            if (!f && G && !G.InMenu && !Open && In.Bot == null && !Application.isEditor) Pause();
        }

        // ---- the title screen ---------------------------------------------------------------------------
        void MenuCam()
        {
            var cam = G.Player ? G.Player.Cam : Camera.main;
            if (!cam) return;
            camT += Time.unscaledDeltaTime * .03f;
            float a = Mathf.Sin(camT);
            // from the edge of the heap looking back at the deck: the Burner's glow, the stalls and the sunset behind them,
            // all to the right of the menu
            // low at the edge of the pit, looking along the deck: the Burner's fire to the right of the menu, Nonce perched in front
            cam.transform.position = new Vector3(-3.4f + a * .5f, 1.55f + a * .08f, 3.4f - a * .15f);
            cam.transform.rotation = Quaternion.Euler(3.5f, 146 + a * 2f, 0);
            Cat.Perch = new Vector3(-2.55f, 0, 1.25f);
            Cat.PerchYaw = 335;
        }

        static string Summary(SaveData s) =>
            $"{Hud.Money(s.earned)} earned   {s.words.Count}/12 words   {(int)s.time / 3600}h {(int)s.time / 60 % 60:00}m" + (s.finished ? "   ★ wallet found" : "");

        public void Title()
        {
            G.InMenu = true;
            Time.timeScale = 1;
            Close(ref pause);
            Close(ref page);
            Close(ref settings);
            Close(ref slots);
            if (Shop.Showing) Shop.I.Close();
            Cursor(true);
            Sfx.Music("menu");
            title = Root.El("fill title", "title");
            title.pickingMode = PickingMode.Position;
            var left = title.El("tleft");
            left.El("tread");
            left.El("foothaz");
            left.El("headhaz");
            left.El("logoimg");
            left.Text("7,500 ETH. One landfill. Start digging.", "tag");
            var menu = left.El("tmenu");
            var last = Game.Exists(Game.Slot) ? Game.Read(Game.Slot) : null;
            if (last != null)
            {
                var c = menu.Item("play", "Continue", Summary(last), () => Go(() => G.Load(last)));
                c.AddToClassList("first");
            }
            var n = menu.Item("new", "New game", last == null ? "Start digging" : "Pick a save slot", () =>
                              {
                                  if (last == null) Go(() => G.New((uint)Random.Range(1, int.MaxValue)));
                                  else Slots();
                              });
            if (last == null) n.AddToClassList("first");
            if (Enumerable.Range(0, Game.Slots).Count(Game.Exists) > 1 || last == null && Enumerable.Range(0, Game.Slots).Any(Game.Exists))
                menu.Item("load", "Load game", "Choose a save slot", Slots);
            menu.Item("gear", "Settings", "Graphics, sound, controls", () => OpenSettings());
            menu.Item("info", "Credits", null, Credits);
            if (!Game.Web) menu.Item("exit", "Quit", null, Application.Quit);
            Stagger(menu);
            // case file: what's at stake, and how far the newest save has got
            var cf = left.El("tcase");
            var top = cf.El("row tctop");
            var lhs = top.El("tcl");
            lhs.Text("CASE FILE", "tck");
            lhs.Text("7,500 ETH", "tcv");
            lhs.Text(last == null ? "Last seen 2016, on the desk." : last.finished ? "Found. Nice digging." : "Still in the landfill.", "tcs");
            int got = last?.words.Count ?? 0;
            var rhs = top.El("tcr");
            rhs.Text("SEED PHRASE", "tck");
            rhs.Text($"{got}/12", "tcn");
            var bar = cf.El("row pbar tcbar");
            for (int w = 0; w < 12; w++) bar.El("pseg" + (w < got ? " got" : ""));
            // it sits in the space under the menu, and steps aside when a long menu needs that space
            cf.RegisterCallback<GeometryChangedEvent>(_ =>
            {
                if (cf.layout.y - menu.layout.yMax >= 18) return;
                if (!cf.ClassListContains("compact")) cf.AddToClassList("compact");
                else cf.style.display = DisplayStyle.None;
            });
            title.Text("v" + Application.version + "   ·   An original game by nearbycoder", "ver");
            if (!TouchPad.Wanted) // phones just tap
            {
                var hint = title.El("thint row");
                hint.Text(In.Say("[OK] Select   [BACK] Back"), "s");
            }
        }

        void Slots()
        {
            slots = Veil();
            var b = Box(slots, "SAVE SLOTS", "slots");
            for (int i = 0; i < Game.Slots; i++)
            {
                int k = i;
                var s = Game.Exists(i) ? Game.Read(i) : null;
                var r = b.El("row slotrow");
                var it = r.Item(s == null ? "new" : "play", $"Slot {i + 1}" + (i == Game.Slot && s != null ? "  (last played)" : ""),
                                s == null ? "Empty: start a new game here" : Summary(s), () =>
                                {
                                    Game.Slot = k;
                                    if (s == null) Go(() => G.New((uint)Random.Range(1, int.MaxValue)));
                                    else Go(() => G.Load(s));
                                });
                it.AddToClassList("grow");
                if (i == 0) it.AddToClassList("first");
                if (s != null)
                {
                    var bar = it.El("row slotbar");
                    for (int w = 0; w < 12; w++) bar.El("pseg" + (w < s.words.Count ? " got" : ""));
                }
                if (s != null)
                {
                    var del = r.Button("Delete", "small danger h", () => Ask("Delete this save?", $"Slot {k + 1} will be gone for good.", "Delete", () =>
                                                                    {
                                                                        System.IO.File.Delete(Game.PathOf(k));
                                                                        Close(ref slots);
                                                                        Slots();
                                                                    }));
                }
            }
            b.Button("Back", "wide h", () => Close(ref slots));
        }

        void Go(System.Action start)
        {
            Close(ref slots);
            Close(ref title);
            var cam = G.Player.Cam.transform;
            cam.localPosition = Vector3.zero;
            cam.localRotation = Quaternion.identity;
            G.InMenu = false;
            start();
            Cursor(false);
            Sfx.Music("deck");
            Hud.I.Flash(1);
        }

        void Dev() => Go(() => G.New(20160730));
        void DevPage(string p)
        {
            switch (p)
            {
            case "settings": OpenSettings(); break;
            case "graphics": OpenSettings("Graphics"); break;
            case "audio": OpenSettings("Audio"); break;
            case "controls": OpenSettings("Controls"); break;
            case "controller": OpenSettings("Controller"); break;
            case "guide": Guide(); break;
            case "stats": StatsPage(); break;
            case "credits": Credits(); break;
            case "slots": Slots(); break;
            }
        }

        void Ask(string t, string s, string ok, System.Action yes)
        {
            confirm = Veil("confirm");
            var b = Box(confirm, t.ToUpperInvariant(), "ask");
            b.Text(s, "askt");
            var r = b.El("row btns");
            var no = r.Button("Cancel", "wide h", () => Close(ref confirm));
            no.AddToClassList("first");
            r.Button(ok, "wide danger h", () =>
                     {
                         Close(ref confirm);
                         yes();
                     });
        }

        // ---- pause --------------------------------------------------------------------------------------
        public void Pause()
        {
            if (pause != null || G.InMenu) return;
            if (Shop.Showing) Shop.I.Close();
            G.Paused = true;
            Time.timeScale = 0;
            Cursor(true);
            pause = Veil("pausev");
            var b = Box(pause, "PAUSED", "pausebox");
            var cols = b.El("row pcols");
            var m = cols.El("pmenu");
            var r = m.Item("play", "Resume", null, Resume);
            r.AddToClassList("first");
            m.Item("gear", "Settings", null, () => OpenSettings());
            m.Item("trophy", "Stats & achievements", null, StatsPage);
            m.Item("book", "Guide", null, Guide);
            m.Item("home", "Save & main menu", null, () =>
                   {
                       G.Save();
                       Resume();
                       G.InMenu = true;
                       Title();
                   });
            if (!Game.Web)
                m.Item("exit", "Save & quit", null, () =>
                       {
                           G.Save();
                           Application.Quit();
                       });
            Stagger(m);
            // a snapshot of the run beside the menu: the money, three stat cards, the seed phrase so far
            var f = cols.El("pfacts");
            var hero = f.El("row phero");
            hero.El("pcoins");
            var hc = hero.El("grow");
            hc.Text("Money", "fk");
            hc.Text(Hud.Money(G.Coins), "pmoney");
            var er = f.El("row fact pearn");
            er.Text("Earned in total", "fk");
            er.El("grow");
            er.Text(Hud.Money(G.Earned), "fv h");
            var cards = f.El("row pcards");
            void Card(string icon, string k, string v)
            {
                var c = cards.El("row pcard");
                c.Icon(icon, "icon pci");
                var t = c.El("grow");
                t.Text(k, "pck");
                t.Text(v, "pcv h");
            }
            Card("flame", "Pieces burned", Hud.Count((long)Stats.Get("burned")));
            Card("deep", "Deepest", $"{Stats.Get("deepest"):0} m");
            Card("readspd", "Play time", $"{(int)G.PlayTime / 3600}h {(int)G.PlayTime / 60 % 60:00}m");
            var seed = f.El("pseed");
            var sh = seed.El("row");
            sh.Text("Seed words", "fk");
            sh.El("grow");
            sh.Text($"{G.WordCount}/12", "fv h");
            var bar = seed.El("row pbar");
            for (int i = 0; i < 12; i++) bar.El("pseg" + (i < G.WordCount ? " got" : ""));
            var words = f.El("ptags");
            for (int i = 0; i < 12; i++)
            {
                var t = words.El("row ptag" + (G.Words[i] ? " got" : ""));
                t.Text($"{i + 1:00}", "ptn");
                t.Text(G.Words[i] ? Game.Phrase[i] : "????", "ptw");
            }
            Sfx.Play("open", .5f);
        }
        void Resume()
        {
            Close(ref pause);
            Close(ref page);
            Close(ref settings);
            G.Paused = false;
            Time.timeScale = 1;
            if (!G.InMenu) Cursor(false);
        }

        void StatsPage()
        {
            page = Veil();
            var b = Box(page, "STATS & ACHIEVEMENTS", "wide");
            var sv = new ScrollView();
            sv.AddToClassList("grow");
            b.Add(sv);
            var stats = sv.contentContainer.El("statgrid");
            void S(string icon, string k, string v)
            {
                var r = stats.El("row scard");
                r.Icon(icon, "icon sci");
                var t = r.El("grow");
                t.Text(k, "sk");
                t.Text(v, "sv h");
            }
            S("coin", "Earned in total", Hud.Money(G.Earned));
            S("flame", "Pieces burned", Hud.Count((long)Stats.Get("burned")));
            S("load", "Weight burned", $"{Stats.Get("burned_kg") / 1000:0.0} t");
            S("hand", "Pieces dug", Hud.Count((long)Stats.Get("dug")));
            S("luck", "Golden pieces burned", Hud.Count((long)Stats.Get("gold")));
            S("stick", "Sticks read", Hud.Count((long)Stats.Get("read")));
            S("crate", "Crates opened", Hud.Count((long)Stats.Get("crates")));
            S("key", "Safes opened", Hud.Count((long)Stats.Get("safes")));
            S("streak", "Longest streak", Hud.Count((long)Stats.Get("streak")));
            S("deep", "Deepest point", $"{Stats.Get("deepest"):0.0} m");
            S("cart", "Upgrades bought", Hud.Count((long)Stats.Get("upgrades")));
            S("layers", "Junk left", Hud.Count(Heap.I.Left));
            sv.contentContainer.Text($"ACHIEVEMENTS  {G.Ach.Count}/{Achievements.All.Count}", "sub h");
            var grid = sv.contentContainer.El("achgrid");
            foreach (var a in Achievements.All)
            {
                bool got = G.Ach.Contains(a.id);
                var c = grid.El("achc row" + (got ? " got" : ""));
                c.Icon(got ? "trophy" : "lock");
                var t = c.El("grow");
                t.Text(a.title, "t h");
                t.Text(a.desc, "s");
                if (!got && a.progress != null)
                {
                    float k = Mathf.Clamp01((float)a.progress());
                    var pb = t.El("achbar");
                    pb.El("achfill").style.width = Length.Percent(k * 100);
                }
                c.Click(() => { });
            }
            b.Button("Back", "wide h first", () => Close(ref page));
        }

        void Guide()
        {
            page = Veil();
            var b = Box(page, "GUIDE", "wide");
            var sv = new ScrollView();
            sv.AddToClassList("grow");
            b.Add(sv);
            var c = sv.contentContainer;
            c.Text("YOUR SEED PHRASE", "sub h");
            var words = c.El("wordgrid");
            for (int i = 0; i < 12; i++)
            {
                var w = words.El("wcell" + (G.Words[i] ? " got" : ""));
                var tg = w.El("row ptag" + (G.Words[i] ? " got" : ""));
                tg.Text($"{i + 1:00}", "ptn");
                tg.Text(G.Words[i] ? Game.Phrase[i] : "????", "ptw");
                w.Text(G.Words[i] ? "Found." : Game.WordHints[i], "s");
                w.Click(() => { });
            }
            c.Text("CONTROLS", "sub h");
            foreach (var (k, t) in new[] {
                         ("[WASD]", "Walk"), ("[MOUSE]", "Look"), ("[SPACE]", "Jump"), ("[SHIFT]", "Run"), ("[LMB]", "Pick up, throw, use tool"),
                         ("[RMB]", "Put down, blow out, drop"), ("[E]", "Interact"), ("[F]", "Backpack"), ("[GRAPPLE]", "Grappling hook"),
                         ("[Q]", "X-ray pulse"), ("[TAB]", "Scrap Exchange"), ("[SCROLL]", "Switch tool"), ("[L]", "Head lamp")
                     })
            {
                var r = c.El("row ctl");
                r.Text(In.Say(k), "ck");
                r.Text(t, "ct");
            }
            c.Text("THINGS YOU'VE LEARNED", "sub h");
            foreach (var t in Tips.All.Where(t => t.Seen))
            {
                var r = c.El("row gtip");
                r.Icon(t.icon);
                var col = r.El("grow");
                col.Text(t.title, "t h");
                col.Text(In.Say(t.text), "s");
                r.Click(() => { });
            }
            b.Button("Back", "wide h first", () => Close(ref page));
        }

        void Credits()
        {
            page = Veil();
            var b = Box(page, "CREDITS", "creditsbox");
            b.El("logoimg credlogo");
            var grid = b.El("credgrid");
            void Role(string k, string v)
            {
                var c = grid.El("credcard");
                c.Text(k, "credk");
                c.Text(v, "credv");
            }
            Role("Made by", "nearbycoder, built with Claude");
            Role("Built with", "Unity 6 and Blender");
            Role("Models, textures and sound", "Every one made for this game, by code in its repository");
            Role("Logo", "Painted with an image model for this game");
            Role("Fonts", "Bungee by David Jonathan Ross, Chakra Petch by Cadson Demak, Fredoka by Milena Brandão (SIL Open Font License)");
            Role("Head of quality", "Nonce the cat");
            b.Text("A game about digging, not a financial product. No real ether was harmed.", "small credfoot");
            var x = b.Button("Back", "wide h first", () => Close(ref page));
        }

        // ---- settings -----------------------------------------------------------------------------------
        string setTab = "General";
        readonly Dictionary<VisualElement, System.Action> refreshers = new Dictionary<VisualElement, System.Action>();
        void OpenSettings(string t = null)
        {
            if (t != null) setTab = t;
            bool again = settings != null; // switching tabs: swap the page in place, no fade
            Close(ref settings);
            refreshers.Clear();
            settings = Veil("setv", null, !again);
            var b = Box(settings, "SETTINGS", "settings");
            var tabs = b.El("row tabs");
            foreach (var tab in Settings.Tabs)
            {
                var tb = tabs.El("tabb" + (tab == setTab ? " on" : ""));
                tb.Text(tab, "h");
                string k = tab;
                tb.Click(() => OpenSettings(k));
                if (tab == setTab) tb.AddToClassList("first");
            }
            var sv = new ScrollView();
            sv.AddToClassList("grow");
            sv.AddToClassList("opts");
            b.Add(sv);
            var c = sv.contentContainer;
            if (setTab == "Controls") Controls(c);
            else
                foreach (var o in Settings.All.Where(o => o.tab == setTab))
                    Row(c, o);
            if (setTab == "Controller") Glyphs(c);
            var foot = b.El("row btns");
            foot.Button("Reset to defaults", "wide h", () =>
                        {
                            if (setTab == "Controls") In.Defaults();
                            else Settings.Defaults(setTab);
                            OpenSettings();
                        });
            foot.Button("Done", "wide go h", CloseSettings);
            b.Text(In.Say("[PREV] [NEXT] change tab    ◀ ▶ change value"), "foot");
        }
        void CloseSettings()
        {
            Close(ref settings);
            Hud.I.Poke();
        }
        void Row(VisualElement c, Settings.Opt o)
        {
            var r = c.El("row opt");
            var l = r.El("grow");
            l.Text(o.title, "ot");
            if (o.hint != null) l.Text(o.hint, "oh");
            var ctl = r.El("row octl");
            var lt = ctl.Text("◀", "arr");
            var val = ctl.Text(Settings.Show(o), "ov h");
            var bar = o.choices == null ? ctl.El("obar") : null;
            var fill = bar?.El("ofill");
            var rt = ctl.Text("▶", "arr");
            void Paint()
            {
                val.text = Settings.Show(o);
                if (fill != null) fill.style.width = Length.Percent((o.v - o.min) / (o.max - o.min) * 100);
            }
            void Refresh()
            {
                Paint();
                if (o.id == "preset" || o.tab == "Graphics")
                    foreach (var kv in refreshers)
                        if (kv.Key != r && kv.Key.panel != null)
                            kv.Value();
            }
            refreshers[r] = Paint;
            void Step(int d)
            {
                float nv = o.v + d * o.step;
                if (o.choices != null) nv = (o.v + d + o.choices.Length) % o.choices.Length;
                Settings.Set(o.id, nv);
                Sfx.Play("tick", .4f);
                Refresh();
                if (o.id == "preset") OpenSettings();
            }
            lt.Click(() => Step(-1));
            rt.Click(() => Step(1));
            r.Click(() => Step(1));
            Adjust.Remove(r);
            Adjust.Add(r, Step);
            if (bar != null)
            {
                bar.pickingMode = PickingMode.Position;
                void Drag(Vector2 lp)
                {
                    float k = Mathf.Clamp01(lp.x / bar.layout.width);
                    Settings.Set(o.id, Mathf.Lerp(o.min, o.max, k));
                    Refresh();
                }
                bar.RegisterCallback<PointerDownEvent>(e =>
                                                       {
                                                           Drag(e.localPosition);
                                                           bar.CapturePointer(e.pointerId);
                                                           e.StopPropagation();
                                                       });
                bar.RegisterCallback<PointerMoveEvent>(e =>
                                                       {
                                                           if (bar.HasPointerCapture(e.pointerId)) Drag(e.localPosition);
                                                       });
                bar.RegisterCallback<PointerUpEvent>(e => bar.ReleasePointer(e.pointerId));
            }
            Refresh();
        }
        void Controls(VisualElement c)
        {
            c.Text("Click an action, then press the key or mouse button you want for it. Esc cancels.", "oh pad8");
            foreach (var b in In.Binds)
            {
                var r = c.El("row opt");
                r.Text(b.title, "ot grow");
                var k = r.Text(b.Name, "key h");
                var bind = b;
                r.Click(() =>
                        {
                            In.Listening = bind;
                            k.text = "press a key…";
                            k.AddToClassList("listen");
                        });
                In.Changed += () =>
                              {
                                  k.text = bind.Name;
                                  k.RemoveFromClassList("listen");
                              };
            }
        }
        void Glyphs(VisualElement c)
        {
            c.Text("CONTROLLER LAYOUT", "sub h");
            foreach (var b in In.Binds)
            {
                var r = c.El("row ctl");
                r.Text($"<sprite name=\"{b.padName}\">", "ck");
                r.Text(b.title, "ct");
            }
            var m = c.El("row ctl");
            m.Text("<sprite name=\"pad_ls\">", "ck");
            m.Text("Move (push all the way to run)", "ct");
            var l = c.El("row ctl");
            l.Text("<sprite name=\"pad_lb\"><sprite name=\"pad_rb\">", "ck");
            l.Text("Switch tool / change page", "ct");
            var p = c.El("row ctl");
            p.Text("<sprite name=\"pad_menu\">", "ck");
            p.Text("Pause", "ct");
        }

        void SettingsTabs()
        {
            if (settings == null || confirm != null) return;
            if (In.PrevTab || In.NextTab)
            {
                int i = System.Array.IndexOf(Settings.Tabs, setTab);
                OpenSettings(Settings.Tabs[(i + (In.NextTab ? 1 : -1) + Settings.Tabs.Length) % Settings.Tabs.Length]);
            }
        }
    }
}
