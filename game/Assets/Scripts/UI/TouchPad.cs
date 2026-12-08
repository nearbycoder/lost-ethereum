using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace LostEth
{
    /// <summary>
    /// On-screen controls for phones and tablets: a thumbstick that appears wherever the left thumb lands, the right
    /// thumb drags to look, and round buttons for everything else. It feeds <see cref="In"/>, so the game reads touches
    /// the same way it reads keys and controllers. Menus are plain UI Toolkit and take taps by themselves.
    /// </summary>
    public class TouchPad : MonoBehaviour
    {
        public static TouchPad I;
        /// <summary>Whether this device gets the on-screen controls at all.</summary>
        public static bool Wanted => Forced || Application.isMobilePlatform;
        /// <summary>Tests: show the controls on a desktop too.</summary>
        public static bool Forced;

        // what the thumbs are doing this frame, read by In
        public static Vector2 Move, Look;
        static readonly HashSet<string> held = new HashSet<string>(), down = new HashSet<string>();
        public static bool Held(string id) => held.Contains(id);
        public static bool Down(string id) => down.Contains(id);
        /// <summary>True on any frame a finger touched the play controls, so hints switch to on-screen names.</summary>
        public static bool Touched;

        enum Role { Stick, Look, Button }
        class Finger
        {
            public Role role;
            public string id;
            public Vector2 at, origin;
        }
        static readonly Dictionary<int, Finger> fingers = new Dictionary<int, Finger>();

        VisualElement root, stick, knob;
        readonly Dictionary<string, VisualElement> buttons = new Dictionary<string, VisualElement>();
        VisualElement toolIcon;
        string toolWas;
        const float StickRadius = 95;
        static readonly Vector2 StickHome = new Vector2(230, -230); // from the bottom-left, in panel units

        void Awake() => I = this;

        void Build()
        {
            root = Hud.I.Root.El("fill", "touch");
            stick = root.El("tstick");
            knob = stick.El("tknob");

            B("fire", "fire big", null, null);
            toolIcon = buttons["fire"].Icon("t_hands", "icon ti");
            B("alt", "alt", "blow", "ALT");
            B("jump", "jump", null, "JUMP");
            B("use", "use", "hand", "USE");
            B("tool", "tool", "tools", "TOOL");
            B("menu", "menu small", null, "II");
            var side = root.El("tside");
            B("shop", "shop side", "cart", "SHOP", side);
            B("pack", "pack side", "backpack", "BAG", side);
            B("grapple", "grapple side", "grapple", "HOOK", side);
            B("pulse", "pulse side", "pulse", "PULSE", side);
            B("lamp", "lamp side", "lamp", "LAMP", side);
            root.Show(false);
        }
        void B(string id, string cls, string icon, string label, VisualElement parent = null)
        {
            var b = (parent ?? root).El("tbtn " + cls, "t_" + id);
            if (icon != null) b.Icon(icon, "icon");
            if (label != null) b.Text(label, "tl h");
            buttons[id] = b;
        }

        /// <summary>Only while walking about: menus, the shop and cutscenes take taps the ordinary way.</summary>
        static bool Live => I && I.enabled && I.root != null && Wanted && Game.I && !Game.I.InMenu && !Game.I.Paused &&
                            !(Menus.I && Menus.I.Open) && !Shop.Showing && !Cine.Playing && (In.Bot == null || Forced);

        /// <summary>Called by <see cref="In.Track"/> once a frame, before anything reads input.</summary>
        public static void Poll()
        {
            Look = Vector2.zero;
            down.Clear();
            Touched = false;
            var ts = Touchscreen.current;
            if (!Live || ts == null)
            {
                fingers.Clear();
                held.Clear();
                Move = Vector2.zero;
                return;
            }
            var panel = I.root.panel;
            var seen = new HashSet<int>();
            foreach (var t in ts.touches)
            {
                // a quick tap can start and end inside one frame: still count it as a press
                bool began = t.press.wasPressedThisFrame;
                if (!t.press.isPressed && !began) continue;
                int id = t.touchId.ReadValue();
                seen.Add(id);
                var sp = t.position.ReadValue();
                var p = RuntimePanelUtils.ScreenToPanel(panel, new Vector2(sp.x, Screen.height - sp.y));
                Touched = true;
                if (!fingers.TryGetValue(id, out var f))
                {
                    f = new Finger { at = p, origin = p };
                    string hit = I.HitButton(p);
                    if (hit != null)
                    {
                        f.role = Role.Button;
                        f.id = hit;
                        down.Add(hit);
                    }
                    else if (p.x < I.root.layout.width * .42f && !HasRole(Role.Stick)) f.role = Role.Stick;
                    else f.role = Role.Look;
                    fingers[id] = f;
                    continue;
                }
                var d = p - f.at;
                f.at = p;
                if (f.role == Role.Look)
                {
                    // a full sweep across the screen's height turns the view about 150 degrees
                    var v = d * (.14f * In.Sensitivity);
                    v.y = -v.y;
                    if (In.InvertY) v.y = -v.y;
                    Look += v;
                }
            }
            // let go of fingers that lifted
            var gone = new List<int>();
            foreach (var kv in fingers)
                if (!seen.Contains(kv.Key)) gone.Add(kv.Key);
            foreach (var id in gone) fingers.Remove(id);

            held.Clear();
            Move = Vector2.zero;
            foreach (var f in fingers.Values)
                if (f.role == Role.Button) held.Add(f.id);
                else if (f.role == Role.Stick)
                {
                    var v = (f.at - f.origin) / StickRadius;
                    v.y = -v.y;
                    // the stick follows a thumb that slides past its rim, so turning back responds at once
                    if (v.magnitude > 1)
                    {
                        f.origin = f.at - (f.at - f.origin).normalized * StickRadius;
                        v = v.normalized;
                    }
                    Move = v.magnitude < .12f ? Vector2.zero : v;
                }
        }
        static bool HasRole(Role r)
        {
            foreach (var f in fingers.Values)
                if (f.role == r) return true;
            return false;
        }
        string HitButton(Vector2 p)
        {
            foreach (var kv in buttons)
            {
                var b = kv.Value;
                if (b.resolvedStyle.display == DisplayStyle.None) continue;
                var r = b.worldBound;
                // a little slack around each button, since thumbs are blunt
                var c = r.center;
                float rad = r.width * .5f + 14;
                if ((p - c).sqrMagnitude < rad * rad) return kv.Key;
            }
            return null;
        }

        void LateUpdate()
        {
            if (root == null)
            {
                if (!Hud.I || Hud.I.Root == null) return;
                Build();
            }
            bool live = Live;
            root.Show(live);
            if (!live) return;
            // keep clear of notches and rounded corners
            var sa = Screen.safeArea;
            float k = root.parent.layout.width / Mathf.Max(1, Screen.width);
            root.style.left = sa.xMin * k;
            root.style.right = (Screen.width - sa.xMax) * k;
            root.style.bottom = sa.yMin * k;
            root.style.top = (Screen.height - sa.yMax) * k;

            var g = Game.I;
            buttons["pack"].Show(g.Has("backpack"));
            buttons["grapple"].Show(g.Has("grapple"));
            buttons["pulse"].Show(g.Has("pulse"));
            buttons["lamp"].Show(g.Has("lamp"));
            buttons["tool"].Show(Tools.I && Tools.I.Owned > 1);
            foreach (var kv in buttons) kv.Value.EnableInClassList("on", held.Contains(kv.Key));

            string tool = Tools.I ? "t_" + Tools.I.Current.ToString().ToLowerInvariant() : "t_hands";
            if (tool != toolWas)
            {
                toolWas = tool;
                toolIcon.style.backgroundImage = Ui.Tex(tool);
            }

            // the stick sits at home until a thumb lands, then jumps under it
            Finger s = null;
            foreach (var f in fingers.Values)
                if (f.role == Role.Stick) s = f;
            var home = new Vector2(StickHome.x, root.layout.height + StickHome.y);
            var o = s != null ? s.origin : home;
            stick.style.left = o.x - StickRadius;
            stick.style.top = o.y - StickRadius;
            stick.EnableInClassList("on", s != null);
            var kn = s != null ? Vector2.ClampMagnitude(s.at - s.origin, StickRadius) : Vector2.zero;
            knob.style.translate = new Translate(kn.x, kn.y);
        }
    }
}
