using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;

namespace LostEth
{
    public enum Device { Keys, Pad, Touch }

    /// <summary>A rebindable action: a key or mouse button on the keyboard side, and a button on the controller.</summary>
    public class Bind
    {
        public string id, title, padName;
        public Key key, def;
        /// <summary>-1 none, 0 left, 1 right, 2 middle mouse button.</summary>
        public int mouse = -1, defMouse = -1;
        public System.Func<Gamepad, ButtonControl> pad;
        public string Name => mouse == 0 ? "Left mouse" : mouse == 1 ? "Right mouse" : mouse == 2 ? "Middle mouse" : Pretty(key);
        static string Pretty(Key k) => k switch {
            Key.LeftShift => "Shift", Key.LeftCtrl => "Ctrl", Key.Space => "Space", Key.Tab => "Tab", Key.Escape => "Esc",
            Key.Backquote => "`", Key.Enter => "Enter", Key.Backspace => "Backspace", Key.LeftAlt => "Alt", _ => k.ToString().Replace("Digit", ""),
        };
    }

    /// <summary>
    /// One place for keyboard, mouse and controller. It knows which was used last, so every hint on screen can show the
    /// right button. Keys can be rebound in the settings. The test bot can take over through <see cref="Bot"/>.
    /// </summary>
    public static class In
    {
        public class BotInput
        {
            public Vector2 move, look;
            public bool fire, fireDown, alt, altDown, use, useDown, jump, sprint, pack, grapple, pulse;
            public int slot = -1;
        }
        public static BotInput Bot;
        public static float Sensitivity = 1, PadSensitivity = 1, Deadzone = .15f;
        public static bool InvertY, PadInvertY, Rumble = true;
        public static Device Device = Device.Keys;

        static Keyboard K => Keyboard.current;
        static Mouse M => Mouse.current;
        static Gamepad G => Gamepad.current;

        public static readonly List<Bind> Binds = new List<Bind>();
        static readonly Dictionary<string, Bind> by = new Dictionary<string, Bind>();
        static Bind B(string id, string title, Key key, int mouse, System.Func<Gamepad, ButtonControl> pad, string padName)
        {
            var b = new Bind { id = id, title = title, key = key, def = key, mouse = mouse, defMouse = mouse, pad = pad, padName = padName };
            Binds.Add(b);
            by[id] = b;
            return b;
        }
        static In()
        {
            B("fire", "Use tool / pick up", Key.None, 0, g => g.rightTrigger, "pad_rt");
            B("alt", "Put down / blow out", Key.None, 1, g => g.leftTrigger, "pad_lt");
            B("use", "Interact", Key.E, -1, g => g.buttonWest, "pad_x");
            B("jump", "Jump", Key.Space, -1, g => g.buttonSouth, "pad_a");
            B("sprint", "Run", Key.LeftShift, -1, g => g.leftStickButton, "pad_l3");
            B("pack", "Backpack", Key.F, -1, g => g.dpad.down, "pad_down");
            B("grapple", "Grappling hook", Key.G, -1, g => g.buttonEast, "pad_b");
            B("pulse", "X-ray pulse", Key.Q, -1, g => g.buttonNorth, "pad_y");
            B("shop", "Scrap Exchange", Key.Tab, -1, g => g.selectButton, "pad_view");
            B("build", "Build mode", Key.B, -1, g => g.dpad.right, "pad_right");
            B("map", "Map", Key.M, -1, g => g.dpad.up, "pad_up");
            B("rotate", "Rotate (building)", Key.R, -1, g => g.rightStickButton, "pad_r3");
            B("lamp", "Head lamp", Key.L, -1, g => g.dpad.left, "pad_left");
            Load();
        }
        public static Bind Get(string id) => by[id];

        public static void Load()
        {
            foreach (var b in Binds)
            {
                b.key = (Key)PlayerPrefs.GetInt("key_" + b.id, (int)b.def);
                b.mouse = PlayerPrefs.GetInt("mouse_" + b.id, b.defMouse);
            }
        }
        public static void Store()
        {
            foreach (var b in Binds)
            {
                PlayerPrefs.SetInt("key_" + b.id, (int)b.key);
                PlayerPrefs.SetInt("mouse_" + b.id, b.mouse);
            }
            PlayerPrefs.Save();
        }
        public static void Defaults()
        {
            foreach (var b in Binds)
            {
                b.key = b.def;
                b.mouse = b.defMouse;
            }
            Store();
            Changed?.Invoke();
        }
        /// <summary>Waiting for the player to press the new key for an action.</summary>
        public static Bind Listening;
        /// <summary>Call every frame while listening. Returns true once a key or button was taken.</summary>
        public static bool Listen()
        {
            if (Listening == null) return false;
            if (K != null && K.escapeKey.wasPressedThisFrame)
            {
                Listening = null;
                return true;
            }
            int mb = M == null ? -1 : M.leftButton.wasPressedThisFrame ? 0 : M.rightButton.wasPressedThisFrame ? 1 : M.middleButton.wasPressedThisFrame ? 2 : -1;
            Key k = Key.None;
            if (K != null)
                foreach (var c in K.allKeys)
                    if (c != null && c.wasPressedThisFrame && c.keyCode != Key.Escape)
                    {
                        k = c.keyCode;
                        break;
                    }
            if (mb < 0 && k == Key.None) return false;
            // whoever had this key before gives it up
            foreach (var o in Binds)
                if (o != Listening && (mb >= 0 && o.mouse == mb || k != Key.None && o.key == k && o.mouse < 0))
                {
                    o.key = Listening.key;
                    o.mouse = Listening.mouse;
                }
            Listening.key = mb >= 0 ? Key.None : k;
            Listening.mouse = mb;
            Listening = null;
            Store();
            Changed?.Invoke();
            return true;
        }

        static bool ready;
        static void Plug(InputDevice d, InputDeviceChange c)
        {
            if (!(d is Gamepad)) return;
            Debug.Log($"LOST pad {c}: {d.displayName}");
            if (c == InputDeviceChange.Added || c == InputDeviceChange.Reconnected) Pick(Device.Pad);
            else if ((c == InputDeviceChange.Removed || c == InputDeviceChange.Disconnected) && Device == Device.Pad)
            {
                if (Gamepad.all.Any(g => g != d && g.added)) return;
                Pick(Device.Keys);
                Unplugged?.Invoke();
            }
        }
        static void Pick(Device d)
        {
            if (Device == d) return;
            Device = d;
            Debug.Log($"LOST input {d}{(d == Device.Pad && G != null ? " " + G.displayName : "")}");
            Changed?.Invoke();
        }
        public static event System.Action Changed, Unplugged;
        static float mouseT = -9;

        /// <summary>Call once a frame, before anything reads input.</summary>
        public static void Track()
        {
            if (!ready)
            {
                ready = true;
                InputSystem.onDeviceChange += Plug;
                if (G != null) Pick(Device.Pad);
                else if (TouchPad.Wanted && Touchscreen.current != null) Pick(Device.Touch);
            }
            TouchPad.Poll();
            bool click = M != null && (M.leftButton.isPressed || M.rightButton.isPressed);
            if (M != null && (M.delta.ReadValue().sqrMagnitude > 9 || click)) mouseT = Time.unscaledTime;
            bool pad = G != null && (G.leftStick.ReadValue().sqrMagnitude > .1f || G.rightStick.ReadValue().sqrMagnitude > .1f ||
                                     G.dpad.ReadValue().sqrMagnitude > .1f || PadButton);
            if (hush && !click && !PadButton && !AnyHeld("jump", "use") && !(K != null && K.enterKey.isPressed)) hush = false;
            if (TouchPad.Touched) Pick(Device.Touch);
            else if (pad) Pick(Device.Pad);
            else if (K != null && K.anyKey.wasPressedThisFrame || click || M != null && M.delta.ReadValue().sqrMagnitude > 40) Pick(Device.Keys);
        }
        static bool PadButton => G != null && (G.buttonSouth.isPressed || G.buttonWest.isPressed || G.buttonEast.isPressed ||
                                               G.buttonNorth.isPressed || G.startButton.isPressed || G.selectButton.isPressed ||
                                               G.rightTrigger.isPressed || G.leftTrigger.isPressed || G.leftShoulder.isPressed ||
                                               G.rightShoulder.isPressed);
        /// <summary>Whether menus show the mouse arrow. With a controller it only appears while the mouse moves.</summary>
        public static bool Arrow => Device == Device.Keys || Time.unscaledTime - mouseT < 1.5f;
        static bool hush;
        /// <summary>The press that closed a menu must not also swing a tool, so wait for it to be let go.</summary>
        public static void Hush() => hush = Bot == null;

        static bool Held(Bind b)
        {
            if (b.mouse >= 0 && M != null)
            {
                var mb = b.mouse == 0 ? M.leftButton : b.mouse == 1 ? M.rightButton : M.middleButton;
                if (mb.isPressed) return true;
            }
            if (b.key != Key.None && K != null && K[b.key].isPressed) return true;
            if (TouchPad.Held(b.id)) return true;
            return G != null && b.pad(G).isPressed;
        }
        static bool Down(Bind b)
        {
            if (b.mouse >= 0 && M != null)
            {
                var mb = b.mouse == 0 ? M.leftButton : b.mouse == 1 ? M.rightButton : M.middleButton;
                if (mb.wasPressedThisFrame) return true;
            }
            if (b.key != Key.None && K != null && K[b.key].wasPressedThisFrame) return true;
            if (TouchPad.Down(b.id)) return true;
            return G != null && b.pad(G).wasPressedThisFrame;
        }
        static bool AnyHeld(params string[] ids) => ids.Any(i => Held(by[i]));
        public static bool HeldA(string id) => !hush && Held(by[id]);
        public static bool DownA(string id) => !hush && Down(by[id]);

        // ---- naming the buttons --------------------------------------------------------------
        static string Pic(string n) => $"<sprite name=\"{n}\">";
        static string KeyCap(string s) => $"<b>[{s}]</b>";
        /// <summary>Swap names like [E] or [GRAPPLE] for the button on whatever the player is holding.</summary>
        public static string Say(string s)
        {
            if (string.IsNullOrEmpty(s) || s.IndexOf('[') < 0) return s;
            bool p = Device == Device.Pad;
            if (Device == Device.Touch) return Thumb(s);
            string Name(string id)
            {
                var b = by[id];
                if (p) return Pic(b.padName);
                if (b.mouse == 0) return Pic("mouse_l");
                if (b.mouse == 1) return Pic("mouse_r");
                if (b.mouse == 2) return Pic("mouse_m");
                return KeyCap(b.Name.ToUpperInvariant());
            }
            s = s.Replace("[LMB]", Name("fire")).Replace("[RMB]", Name("alt")).Replace("[E]", Name("use")).Replace("[SPACE]", Name("jump"))
                 .Replace("[SHIFT]", Name("sprint")).Replace("[F]", Name("pack")).Replace("[GRAPPLE]", Name("grapple"))
                 .Replace("[Q]", Name("pulse")).Replace("[TAB]", Name("shop")).Replace("[B]", Name("build")).Replace("[M]", Name("map"))
                 .Replace("[R]", Name("rotate")).Replace("[L]", Name("lamp"));
            s = s.Replace("[WASD]", p ? Pic("pad_ls") : KeyCap("WASD")).Replace("[MOUSE]", p ? Pic("pad_rs") : Pic("mouse_move"))
                 .Replace("[SCROLL]", p ? Pic("pad_lb") + Pic("pad_rb") : Pic("mouse_wheel")).Replace("[ESC]", p ? Pic("pad_menu") : KeyCap("ESC"))
                 .Replace("[OK]", p ? Pic("pad_a") : KeyCap("ENTER")).Replace("[BACK]", p ? Pic("pad_b") : KeyCap("ESC"))
                 .Replace("[PREV]", p ? Pic("pad_lb") : KeyCap("Q")).Replace("[NEXT]", p ? Pic("pad_rb") : KeyCap("E"))
                 .Replace("[DRAG]", p ? Pic("pad_ls") : Pic("mouse_l"));
            return s;
        }

        /// <summary>Hints on a phone name the on-screen buttons.</summary>
        static string Thumb(string s)
        {
            string C(string t) => KeyCap(t);
            return s.Replace("[LMB]", C("BIG BUTTON")).Replace("[RMB]", C("ALT")).Replace("[E]", C("USE")).Replace("[SPACE]", C("JUMP"))
                    .Replace("[SHIFT]", C("STICK TO THE EDGE")).Replace("[F]", C("BAG")).Replace("[GRAPPLE]", C("HOOK"))
                    .Replace("[Q]", C("PULSE")).Replace("[TAB]", C("SHOP")).Replace("[B]", C("BUILD")).Replace("[M]", C("MAP"))
                    .Replace("[R]", C("ROTATE")).Replace("[L]", C("LAMP")).Replace("[WASD]", C("LEFT THUMB")).Replace("[MOUSE]", C("RIGHT THUMB"))
                    .Replace("[SCROLL]", C("TOOL")).Replace("[ESC]", C("II")).Replace("[OK]", C("TAP")).Replace("[BACK]", C("BACK"))
                    .Replace("[PREV]", C("<")).Replace("[NEXT]", C(">")).Replace("[DRAG]", C("DRAG"));
        }

        // ---- controls ----------------------------------------------------------------------
        static Vector2 Dead(Vector2 v) => v.magnitude < Deadzone ? Vector2.zero : v.normalized * Mathf.InverseLerp(Deadzone, 1, v.magnitude);
        public static Vector2 Move
        {
            get {
                if (Bot != null) return Bot.move;
                var v = Vector2.zero;
                if (K != null)
                    v = new Vector2((K.dKey.isPressed || K.rightArrowKey.isPressed ? 1 : 0) - (K.aKey.isPressed || K.leftArrowKey.isPressed ? 1 : 0),
                                    (K.wKey.isPressed || K.upArrowKey.isPressed ? 1 : 0) - (K.sKey.isPressed || K.downArrowKey.isPressed ? 1 : 0));
                if (G != null) v += Dead(G.leftStick.ReadValue());
                v += TouchPad.Move;
                return Vector2.ClampMagnitude(v, 1);
            }
        }
        public static Vector2 Look
        {
            get {
                if (Bot != null) return Bot.look;
                var v = M != null ? M.delta.ReadValue() * (.075f * Sensitivity) : Vector2.zero;
                if (InvertY) v.y = -v.y;
                if (G != null)
                {
                    var s = Dead(G.rightStick.ReadValue());
                    s *= s.magnitude * 200 * PadSensitivity * Time.deltaTime;
                    if (PadInvertY) s.y = -s.y;
                    v += s;
                }
                return v + TouchPad.Look;
            }
        }
        public static bool Fire => Bot != null ? Bot.fire : HeldA("fire");
        public static bool FireDown => Bot != null ? Bot.fireDown : DownA("fire");
        public static bool Alt => Bot != null ? Bot.alt : HeldA("alt");
        public static bool AltDown => Bot != null ? Bot.altDown : DownA("alt");
        public static bool Use => Bot != null ? Bot.use : HeldA("use");
        public static bool UseDown => Bot != null ? Bot.useDown : DownA("use");
        public static bool Jump => Bot != null ? Bot.jump : HeldA("jump");
        public static bool JumpDown() => Bot != null ? Bot.jump : DownA("jump");
        public static bool Sprint => Bot != null ? Bot.sprint
                                                 : Held(by["sprint"]) || Device == Device.Pad && G != null && G.leftStick.ReadValue().magnitude > .97f ||
                                                   TouchPad.Move.magnitude > .97f;
        public static bool PackDown => Bot != null ? Bot.pack : DownA("pack");
        public static bool GrappleDown => Bot != null ? Bot.grapple : DownA("grapple");
        public static bool PulseDown => Bot != null ? Bot.pulse : DownA("pulse");
        public static bool ShopDown => Bot == null && DownA("shop");
        public static bool BuildDown => Bot == null && DownA("build");
        public static bool MapDown => Bot == null && DownA("map");
        public static bool RotateDown => Bot == null && DownA("rotate");
        public static bool LampDown => Bot == null && DownA("lamp");
        public static bool EscDown => Bot == null && (K != null && (K.escapeKey.wasPressedThisFrame || K.pKey.wasPressedThisFrame) ||
                                                      G != null && G.startButton.wasPressedThisFrame || TouchPad.Down("menu"));
        public static bool BackDown => Bot == null && G != null && G.buttonEast.wasPressedThisFrame;
        public static float Reel => Bot == null && G != null ? Dead(G.rightStick.ReadValue()).y : 0;
        public static int Scroll
        {
            get {
                if (Bot != null) return 0;
                int s = 0;
                if (M != null)
                {
                    float y = M.scroll.ReadValue().y;
                    s = y > .1f ? -1 : y < -.1f ? 1 : 0;
                }
                if (G != null)
                {
                    if (G.rightShoulder.wasPressedThisFrame) s = 1;
                    if (G.leftShoulder.wasPressedThisFrame) s = -1;
                }
                if (TouchPad.Down("tool")) s = 1;
                return s;
            }
        }
        public static int Slot
        {
            get {
                if (Bot != null) return Bot.slot;
                if (K == null) return -1;
                for (int i = 0; i < 9; i++)
                    if (K[Key.Digit1 + i].wasPressedThisFrame) return i;
                return -1;
            }
        }
        // menus
        public static Vector2 Nav
        {
            get {
                if (Bot != null) return Vector2.zero;
                var v = Vector2.zero;
                if (G != null)
                {
                    v = G.dpad.ReadValue();
                    var s = G.leftStick.ReadValue();
                    if (s.magnitude > .55f) v = s;
                }
                if (K != null)
                {
                    if (K.upArrowKey.isPressed) v.y = 1;
                    if (K.downArrowKey.isPressed) v.y = -1;
                    if (K.leftArrowKey.isPressed) v.x = -1;
                    if (K.rightArrowKey.isPressed) v.x = 1;
                }
                return v;
            }
        }
        public static bool OkDown => Bot == null && (G != null && G.buttonSouth.wasPressedThisFrame || K != null && K.enterKey.wasPressedThisFrame);
        public static bool PrevTab => Bot == null && (G != null && G.leftShoulder.wasPressedThisFrame);
        public static bool NextTab => Bot == null && (G != null && G.rightShoulder.wasPressedThisFrame);

        /// <summary>A short buzz in the controller, if the player wants it.</summary>
        public static void Buzz(float lo, float hi, float t)
        {
            if (!Rumble || G == null || Device != Device.Pad || Bot != null) return;
            G.SetMotorSpeeds(lo, hi);
            buzzUntil = Time.unscaledTime + t;
        }
        static float buzzUntil;
        public static void Tick()
        {
            if (buzzUntil > 0 && Time.unscaledTime > buzzUntil)
            {
                buzzUntil = 0;
                G?.SetMotorSpeeds(0, 0);
            }
        }
    }
}
