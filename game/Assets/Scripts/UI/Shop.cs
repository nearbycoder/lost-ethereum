using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;

namespace LostEth
{
    /// <summary>
    /// The Scrap Exchange: six pages of upgrades laid out as trees. Hover (or move the controller's focus) to read
    /// what an upgrade does now and after; click (or [OK]) to buy. New branches appear as their roots are bought.
    /// </summary>
    public class Shop : MonoBehaviour
    {
        public static Shop I;
        public static bool Showing => I && I.veil != null;
        VisualElement veil, tree, detail, tabsRow;
        Label cash;
        string tab = "Player";
        Up hover;
        readonly Dictionary<Up, VisualElement> nodes = new Dictionary<Up, VisualElement>();
        readonly Dictionary<Up, VisualElement> ghosts = new Dictionary<Up, VisualElement>();
        VisualElement halo, brackets;
        const float DX = 224, DY = 140;

        void Awake() => I = this;
        void Start() => Game.I.Bought += u =>
                        {
                            if (veil != null) Build();
                        };

        public void Open(string page = null)
        {
            if (veil != null || Game.I.InMenu) return;
            if (page != null) tab = page;
            veil = Menus.I.Veil("shopveil", "shop");
            var panel = veil.El("panel shop");
            panel.El("tread");
            panel.El("foothaz");
            var head = panel.El("row head");
            head.El("stripe short");
            head.El("plaque").Text("SCRAP EXCHANGE", "title h");
            head.El("stripe");
            head.El("grow");
            var cr = head.El("row cashbox");
            cr.El("coin");
            cash = cr.Text("", "cash h");
            tabsRow = panel.El("row tabs");
            var body = panel.El("row body");
            tree = body.El("tree grow");
            detail = body.El("detail");
            panel.Text(In.Say("[PREV] [NEXT] change page     [BACK] close"), "foot");
            Build();
            Sfx.Play("open", .6f);
            Menus.I.Opened(veil);
            Game.I.Changed += Refresh;
        }
        public void Close()
        {
            if (veil == null) return;
            Game.I.Changed -= Refresh;
            Menus.I.Closed(veil);
            veil.RemoveFromHierarchy();
            veil = null;
            nodes.Clear();
            Sfx.Play("close", .5f);
        }
        public void Page(int d)
        {
            int i = System.Array.IndexOf(Upgrades.Tabs, tab);
            tab = Upgrades.Tabs[(i + d + Upgrades.Tabs.Length) % Upgrades.Tabs.Length];
            hover = null;
            Build();
            Sfx.Play("tab", .5f);
        }

        /// <summary>Not on sale yet but coming: shown as a padlocked silhouette so the tree reads as a road ahead.
        /// Upgrades behind a story flag stay a surprise.</summary>
        static bool Ghost(Up u) => !Visible(u) && (u.gate == null || Game.I.Flags.Contains(u.gate));

        static bool Visible(Up u)
        {
            var g = Game.I;
            if (u.gate != null && !g.Flags.Contains(u.gate)) return false;
            return u.needs == null || g.Has(u.needs);
        }

        void Build()
        {
            if (veil == null) return;
            tabsRow.Clear();
            for (int i = 0; i < Upgrades.Tabs.Length; i++)
            {
                string t = Upgrades.Tabs[i];
                var b = tabsRow.El("tabb row" + (t == tab ? " on" : ""));
                b.Icon(Upgrades.TabIcons[i]);
                b.Text(t, "h");
                int can = Upgrades.InTab(t).Count(u => Visible(u) && Game.I.CanBuy(u));
                if (can > 0) b.Text(can.ToString(), "badge");
                b.Click(() =>
                        {
                            tab = t;
                            hover = null;
                            Build();
                        });
            }
            tree.Clear();
            nodes.Clear();
            ghosts.Clear();
            var canvas = tree.El("canvas");
            var list = Upgrades.InTab(tab).Where(Visible).ToList();
            var dim = Upgrades.InTab(tab).Where(Ghost).ToList();
            if (list.Count == 0)
            {
                tree.Text("Nothing here yet.", "empty");
                return;
            }
            var all = list.Concat(dim).ToList();
            float minX = all.Min(u => u.at.x), minY = all.Min(u => u.at.y);
            Vector2 Pos(Up u) => new Vector2((u.at.x - minX) * DX + 40, (u.at.y - minY) * DY + 30);
            // links first, so nodes sit on top
            foreach (var u in all)
            {
                if (u.needs == null) continue;
                var p = Upgrades.Get(u.needs);
                if (p == null || p.tab != tab) continue;
                Vector2 a = Pos(p) + new Vector2(90, 56), b = Pos(u) + new Vector2(90, 56);
                var l = canvas.El("link" + (!Visible(u) ? " dim" : Game.I.Open(u) ? " open" : ""));
                var d = b - a;
                l.style.left = a.x;
                l.style.top = a.y - 3;
                l.style.width = d.magnitude;
                l.style.rotate = new Rotate(Mathf.Atan2(d.y, d.x) * Mathf.Rad2Deg);
                l.style.transformOrigin = new TransformOrigin(0, Length.Percent(50));
            }
            halo = canvas.El("selhalo");
            foreach (var u in dim)
            {
                var n = canvas.El("node ghost");
                var p = Pos(u);
                n.style.left = p.x + 30;
                n.style.top = p.y + 18;
                n.Icon(u.icon, "icon ni");
                n.Icon("lock", "icon glock");
                var up = u;
                n.RegisterCallback<PointerEnterEvent>(_ => Hover(up));
                ghosts[u] = n;
            }
            foreach (var u in list)
            {
                var n = canvas.El("node");
                var p = Pos(u);
                n.style.left = p.x;
                n.style.top = p.y;
                n.Icon(u.icon, "icon ni");
                n.Text(u.title, "nt h");
                n.Text("", "nl");
                n.Text("", "np");
                var up = u;
                n.Click(() => Buy(up));
                n.RegisterCallback<PointerEnterEvent>(_ => Hover(up));
                Menus.Hovered(n, () => Hover(up));
                if (hover == null && Game.I.CanBuy(u)) n.AddToClassList("first");
                nodes[u] = n;
            }
            brackets = canvas.El("selbox");
            foreach (var c in new[] { "tl", "tr", "bl", "br" }) brackets.El("cn " + c);
            canvas.style.width = (all.Max(u => u.at.x) - minX) * DX + 240;
            canvas.style.height = (all.Max(u => u.at.y) - minY) * DY + 160;
            if (hover == null || !list.Contains(hover) && !dim.Contains(hover)) hover = list.FirstOrDefault(u => Game.I.CanBuy(u)) ?? list[0];
            Refresh();
        }

        void Refresh()
        {
            if (veil == null) return;
            var g = Game.I;
            cash.text = Hud.Money(g.Coins);
            foreach (var kv in nodes)
            {
                var u = kv.Key;
                var n = kv.Value;
                int lv = g.Lv(u.id);
                bool max = lv >= u.max, open = g.Open(u);
                n.EnableInClassList("owned", lv > 0);
                n.EnableInClassList("max", max);
                n.EnableInClassList("locked", !open);
                n.EnableInClassList("afford", open && !max && g.Coins >= u.Price(lv));
                n.EnableInClassList("off", u.toggle && lv > 0 && !g.On(u.id));
                n.EnableInClassList("sel", u == hover);
                var labels = n.Query<Label>().ToList();
                labels[1].text = u.max > 1 ? $"{lv}/{u.max}" : lv > 0 ? (u.toggle ? (g.On(u.id) ? "ON" : "OFF") : "OWNED") : "";
                labels[2].text = max ? "" : !open ? $"Needs {Upgrades.Get(u.needs)?.title} {u.needLevel}" : Hud.Money(u.Price(lv));
            }
            foreach (var kv in ghosts) kv.Value.EnableInClassList("sel", kv.Key == hover);
            VisualElement on = hover != null && nodes.TryGetValue(hover, out var hn) ? hn : null;
            if (halo != null) halo.EnableInClassList("hide", on == null);
            if (brackets != null) brackets.EnableInClassList("hide", on == null);
            if (on != null)
            {
                halo.style.left = on.style.left.value.value - 70;
                halo.style.top = on.style.top.value.value - 70;
                brackets.style.left = on.style.left.value.value - 10;
                brackets.style.top = on.style.top.value.value - 10;
            }
            Detail();
        }

        void Hover(Up u)
        {
            if (hover == u) return;
            hover = u;
            Refresh();
        }

        void Detail()
        {
            detail.Clear();
            var u = hover;
            if (u == null) return;
            var g = Game.I;
            if (!Visible(u))
            {
                var gt = detail.El("row");
                gt.Icon("lock", "icon big");
                var gc = gt.El("grow");
                gc.Text("Locked", "dt h");
                gc.Text("Coming later", "dl");
                var need = Upgrades.Get(u.needs);
                detail.Text(need != null && !Visible(need) ? "Keep upgrading this branch to find out what is here."
                    : $"Buy {need?.title} to reveal this upgrade.", "dd");
                Art(u, true);
                return;
            }
            DetailBody(u);
            Art(u, false);
        }

        /// <summary>The lower half of the card: the upgrade's icon, large, on a glowing plate.</summary>
        void Art(Up u, bool locked)
        {
            detail.El("grow");
            var a = detail.El("art" + (locked ? " locked" : Game.I.Lv(u.id) >= u.max ? " max" : ""));
            a.El("artglow");
            a.Icon(u.icon, "icon arti");
            if (locked) a.Icon("lock", "icon artlock");
        }

        void DetailBody(Up u)
        {
            var g = Game.I;
            int lv = g.Lv(u.id);
            bool max = lv >= u.max;
            var top = detail.El("row");
            top.Icon(u.icon, "icon big");
            var tc = top.El("grow");
            tc.Text(u.title, "dt h");
            tc.Text(u.max > 1 ? $"Level {lv} of {u.max}" : lv > 0 ? "Owned" : "One-time purchase", "dl");
            detail.Text(In.Say(u.desc), "dd");
            if (u.val != null && u.stat != null)
            {
                var r = detail.El("row stat");
                r.Text(u.stat, "sk");
                r.El("grow");
                r.Text(u.Fmt(u.val(lv)), "sv");
                if (!max)
                {
                    r.Text("→", "sa");
                    r.Text(u.Fmt(u.val(lv + 1)), "sn");
                }
            }
            if (max && !u.toggle)
            {
                detail.Text("Fully upgraded.", "dmax");
                return;
            }
            if (u.toggle && lv > 0)
            {
                detail.Button(g.On(u.id) ? "Switch off" : "Switch on", "buy h", () =>
                              {
                                  g.Toggle(u.id);
                                  Refresh();
                              });
                return;
            }
            if (!g.Open(u))
            {
                detail.Text($"Needs {Upgrades.Get(u.needs)?.title} level {u.needLevel}.", "dlock");
                return;
            }
            double p = u.Price(lv);
            var b = detail.Button(g.Coins >= p ? $"Buy  {Hud.Money(p)}" : $"{Hud.Money(p)}  (need {Hud.Money(p - g.Coins)} more)", "buy h", () => Buy(u));
            b.EnableInClassList("poor", g.Coins < p);
        }

        void Buy(Up u)
        {
            var g = Game.I;
            hover = u;
            if (u.toggle && g.Has(u.id))
            {
                g.Toggle(u.id);
                Refresh();
                return;
            }
            if (!g.CanBuy(u))
            {
                Sfx.Play("deny", .6f);
                if (nodes.TryGetValue(u, out var n0))
                {
                    n0.AddToClassList("shake");
                    n0.schedule.Execute(() => n0.RemoveFromClassList("shake")).StartingIn(300);
                }
                Refresh();
                return;
            }
            g.Buy(u);
            Sfx.Play("buy", .8f);
            In.Buzz(.15f, .3f, .1f);
            Tips.Did("buy");
            if (nodes.TryGetValue(u, out var n))
            {
                n.AddToClassList("pop");
                n.schedule.Execute(() => n.RemoveFromClassList("pop")).StartingIn(250);
            }
            if (u.id == "vacuum") Tools.I.Select(Tool.Vacuum);
            if (u.id == "magnet") Tools.I.Select(Tool.Magnet);
            if (u.id == "torch") Tools.I.Select(Tool.Torch);
            if (u.id == "blackhole") Tools.I.Select(Tool.BlackHole);
            Build();
        }

        void Update()
        {
            if (Game.I.InMenu || Game.I.Paused) return;
            if (veil == null)
            {
                if (In.ShopDown && !Cine.Playing) Open();
                return;
            }
            if (In.ShopDown || In.EscDown || In.BackDown) Close();
            else if (In.PrevTab || In.Bot == null && UnityEngine.InputSystem.Keyboard.current?.qKey.wasPressedThisFrame == true) Page(-1);
            else if (In.NextTab || In.Bot == null && UnityEngine.InputSystem.Keyboard.current?.eKey.wasPressedThisFrame == true) Page(1);
        }
    }
}
