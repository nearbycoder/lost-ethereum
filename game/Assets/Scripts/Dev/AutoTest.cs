using System;
using System.Collections;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UIElements;

namespace LostEth
{
    /// <summary>
    /// Development harness. "-shots file" runs a script of views and actions and saves screenshots, "-play minutes"
    /// lets a bot play the game through its normal controls and logs milestones. Does nothing in a normal launch.
    /// </summary>
    [DefaultExecutionOrder(200)]
    public class AutoTest : MonoBehaviour
    {
        static bool Windowed => !Application.isBatchMode;
        /// <summary>-draft n: films keep only every nth frame, to check a shot list quickly.</summary>
        static readonly int Draft = int.TryParse(Arg("-draft"), out var dr) ? dr : 0;
        string outDir;
        RenderTexture rt, ui;
        Game G;
        Player P => G.Player;
        public static string Arg(string n)
        {
            var a = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(a, n);
            return i >= 0 && i + 1 < a.Length ? a[i + 1] : null;
        }
        IEnumerator Start()
        {
            string shots = Arg("-shots"), play = Arg("-play");
            if (shots == null && play == null) yield break;
            Game.NoSave = true;
            Game.SaveDir = Arg("-out");
            G = Game.I;
            outDir = Arg("-out") ?? ".";
            In.Bot = new In.BotInput();
            Application.targetFrameRate = -1;
            QualitySettings.vSyncCount = 0;
            if (Sfx.Silent) AudioListener.volume = 0;
            if (!Windowed)
            {
                var res = (Arg("-res") ?? "1600x900").Split('x');
                rt = new RenderTexture(int.Parse(res[0]), int.Parse(res[1]), 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 1 };
                ui = new RenderTexture(rt.descriptor);
                P.Cam.targetTexture = rt;
                foreach (var d in FindObjectsByType<UIDocument>(FindObjectsSortMode.None))
                {
                    if (d.panelSettings.targetTexture) continue; // screens in the world keep their own
                    d.panelSettings.targetTexture = ui;
                    d.panelSettings.clearColor = true;
                    d.panelSettings.colorClearValue = Color.clear;
                }
            }
            yield return null;
            yield return null;
            if (shots != null) yield return Shots(File.ReadAllLines(shots));
            if (play != null)
            {
                var b = gameObject.AddComponent<DigBot>();
                b.StartCoroutine(b.Run(float.Parse(play, System.Globalization.CultureInfo.InvariantCulture)));
                while (!b.Done) yield return null;
                yield return Frames(3);
                Snap("bot");
            }
            Application.Quit();
        }
        Texture2D Read(RenderTexture r)
        {
            var t = new Texture2D(r.width, r.height, TextureFormat.RGBA32, false);
            var o = RenderTexture.active;
            RenderTexture.active = r;
            t.ReadPixels(new Rect(0, 0, r.width, r.height), 0, 0);
            RenderTexture.active = o;
            return t;
        }
        /// <summary>The interface is drawn to its own texture in batch mode, so lay it over the 3D view by hand.</summary>
        public void Snap(string name, bool jpg = false)
        {
            Directory.CreateDirectory(outDir);
            if (Windowed)
            {
                ScreenCapture.CaptureScreenshot(Path.Combine(outDir, name + ".png"));
                return;
            }
            var a = Read(rt);
            var b = Read(ui);
            var p = a.GetPixels32();
            var q = b.GetPixels32();
            for (int i = 0; i < p.Length; i++)
            {
                int k = 255 - q[i].a;
                p[i] = new Color32((byte)Mathf.Min(255, q[i].r + p[i].r * k / 255), (byte)Mathf.Min(255, q[i].g + p[i].g * k / 255),
                                   (byte)Mathf.Min(255, q[i].b + p[i].b * k / 255), 255);
            }
            a.SetPixels32(p);
            var path = Path.Combine(outDir, name + (jpg ? ".jpg" : ".png"));
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            File.WriteAllBytes(path, jpg ? a.EncodeToJPG(93) : a.EncodeToPNG());
            Destroy(a);
            Destroy(b);
        }

        int render;
        Transform lastDrop;
        Vector3 lastAt;
        void LateUpdate()
        {
            if (Windowed && In.Bot != null)
            {
                UnityEngine.Cursor.lockState = CursorLockMode.None;
                UnityEngine.Cursor.visible = true;
            }
            if (render > 0)
            {
                render--;
                if (!Windowed) P.Cam.Render(); // batch mode never draws cameras on its own
            }
        }
        public IEnumerator Frames(int n)
        {
            render = n;
            while (render > 0) yield return null;
        }

        void Real()
        {
            In.Bot = null;
            Application.runInBackground = true;
            InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            if (Keyboard.current == null) InputSystem.AddDevice<Keyboard>();
            if (Mouse.current == null) InputSystem.AddDevice<Mouse>();
        }

        void Fly(Vector3 p, float yaw, float pitch)
        {
            P.Frozen = true;
            P.enabled = false;
            P.Cam.transform.SetPositionAndRotation(p, Quaternion.Euler(pitch, yaw, 0));
        }

        public void Do(string raw)
        {
            var a = raw.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
            if (a.Length == 0 || a[0].StartsWith("#")) return;
            float F(int i) => float.Parse(a[i], System.Globalization.CultureInfo.InvariantCulture);
            try
            {
                switch (a[0])
                {
                case "real": Real(); break;
                case "pad":
                    Real();
                    if (a[1] == "1") InputSystem.AddDevice<Gamepad>();
                    else InputSystem.RemoveDevice(Gamepad.current);
                    break;
                case "title": Menus.I.Title(); break;
                case "slam": Fx.Slam(new Vector3(F(1), F(2), F(3)), F(4)); break;
                case "touch": TouchPad.Forced = a.Length < 2 || a[1] != "off"; break; // show the phone controls
                case "web": Game.ForceWeb = a.Length < 2 || a[1] != "off"; break;
                case "nosaves": Game.SaveDir = System.IO.Path.Combine(Application.temporaryCachePath, "empty-saves-" + Time.frameCount); System.IO.Directory.CreateDirectory(Game.SaveDir); break;
                case "save": Game.NoSave = false; G.Save(); Game.NoSave = true; break;
                case "new": Menus.I.SendMessage("Dev"); break;
                case "go": // x y z yaw pitch: stand somewhere
                    P.enabled = true;
                    P.Frozen = false;
                    P.Place(new Vector3(F(1), F(2), F(3)), F(4));
                    P.Pitch = a.Length > 5 ? F(5) : 0;
                    break;
                case "catat": // x z yaw: put Nonce somewhere and pet her so she sits
                    Cat.I.transform.SetPositionAndRotation(new Vector3(F(1), 0, F(2)), Quaternion.Euler(0, F(3), 0));
                    Cat.I.Use();
                    break;
                case "aim": P.Yaw = F(1); P.Pitch = F(2); break;
                case "drop": // def x y z [vx vy vz]: throw a loose piece into the world
                {
                    var at = new Vector3(F(2), 0, F(4));
                    at.y = a[3].StartsWith("~") ? Heap.I.Ground(at) + float.Parse(a[3].Substring(1), System.Globalization.CultureInfo.InvariantCulture) : F(3);
                    var pc = Loose.I.Spawn(Defs.Get(a[1]), false, at, UnityEngine.Random.rotation);
                    pc.col.enabled = true;
                    if (a.Length > 7) pc.rb.linearVelocity = new Vector3(F(5), F(6), F(7));
                    pc.rb.angularVelocity = UnityEngine.Random.insideUnitSphere * 3;
                    lastDrop = pc.transform;
                    lastAt = at;
                    break;
                }
                case "still": // [yaw]: stand the last dropped piece upright where it was dropped, at rest
                    if (lastDrop)
                    {
                        var q = Quaternion.Euler(0, a.Length > 1 ? F(1) : 0, 0);
                        lastDrop.SetPositionAndRotation(lastAt, q);
                        var rb = lastDrop.GetComponent<Rigidbody>();
                        if (rb) { rb.position = lastAt; rb.rotation = q; rb.linearVelocity = Vector3.zero; rb.angularVelocity = Vector3.zero; }
                        Debug.Log($"LOST still {lastDrop.name} at {lastDrop.position}");
                    }
                    break;
                case "fly": Fly(new Vector3(F(1), F(2), F(3)), F(4), F(5)); break;
                case "fov": P.Cam.fieldOfView = F(1); break;
                case "walk":
                    P.enabled = true;
                    P.Frozen = false;
                    break;
                case "coins": G.Coins += F(1); G.Poke(); break;
                case "lv": G.Level[a[1]] = (int)F(2); G.Poke(); break;
                case "maxall":
                    foreach (var u in Upgrades.All) G.Level[u.id] = u.max;
                    G.Poke();
                    break;
                case "flag": G.Flags.Add(a[1]); G.Poke(); break;
                case "words":
                    for (int i = 0; i < (int)F(1); i++) G.Words[i] = true;
                    G.Poke();
                    break;
                case "word": G.Word((int)F(1)); break;
                case "tool": Tools.I.Select((Tool)Enum.Parse(typeof(Tool), a[1])); break;
                case "move": In.Bot.move = new Vector2(F(1), F(2)); break;
                case "spin": In.Bot.look = new Vector2(F(1), F(2)); break;
                case "fire": In.Bot.fire = In.Bot.fireDown = a[1] == "1"; break;
                case "alt": In.Bot.alt = In.Bot.altDown = a[1] == "1"; break;
                case "use": In.Bot.use = In.Bot.useDown = a[1] == "1"; break;
                case "jump": In.Bot.jump = a[1] == "1"; break;
                case "run": In.Bot.sprint = a[1] == "1"; break;
                case "pulse": In.Bot.pulse = true; break;
                case "shop": Shop.I.Open(a.Length > 1 ? a[1] : null); break;
                case "page": Shop.I.Page((int)F(1)); break;
                case "close":
                    if (Shop.Showing) Shop.I.Close();
                    Menus.I.SendMessage("Resume");
                    break;
                case "pause": Menus.I.Pause(); break;
                case "menu": Menus.I.SendMessage("DevPage", a[1]); break;
                case "toast": Hud.I.Toast(string.Join(" ", a.Skip(1)), "coin"); break;
                case "tip": Tips.Show(a[1]); break;
                case "bigword": Hud.I.Word((int)F(1)); break;
                case "ach": Hud.I.Achievement("First Flame", "Burn your first piece of junk"); break;
                case "ending": Ending.Begin(); break;
                case "time": Time.timeScale = F(1); break;
                case "insert": Terminal.I.Insert(a[1]); break;
                case "pays": // a burst of burns at the Burner's mouth, as when a tank of scrap is tipped in
                    for (int i = 0; i < (int)F(1); i++) G.Earn(UnityEngine.Random.Range(2f, 9f), Burner.I.Mouth.position + Vector3.up * .3f, "burn");
                    break;
                case "catinfo":
                    foreach (var r in Cat.I.GetComponentsInChildren<Renderer>(true))
                        Debug.Log($"LOST cat {r.name} parent={r.transform.parent?.name} lp={r.transform.localPosition:F3} lr={r.transform.localEulerAngles:F1} mesh={r.GetComponent<MeshFilter>()?.sharedMesh?.bounds} b={r.bounds.center} {r.bounds.size}");
                    Debug.Log($"LOST cat at {Cat.I.transform.position} scale {Cat.I.transform.lossyScale}");
                    break;
                case "putcat": // put Nonce a few metres in front of the player, facing them, and pet her so she sits
                {
                    var f = P.Cam.transform.forward;
                    f.y = 0;
                    var at = P.transform.position + f.normalized * F(1);
                    at.y = 0;
                    Cat.I.transform.SetPositionAndRotation(at, Quaternion.LookRotation(-f));
                    Cat.I.Use();
                    break;
                }
                case "lookterm":
                {
                    var d = Terminal.I.Screen.bounds.center - P.Cam.transform.position;
                    P.Yaw = Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
                    P.Pitch = -Mathf.Atan2(d.y, new Vector2(d.x, d.z).magnitude) * Mathf.Rad2Deg;
                    Debug.Log($"LOST screen at {Terminal.I.Screen.bounds.center} term {Terminal.I.transform.position} fwd {Terminal.I.transform.forward}");
                    break;
                }
                case "hud": Hud.Hidden = a[1] == "0"; Hud.Trailer = a[1] == "2"; break;
                case "tank": // tank n: fill the vacuum's tank with ordinary junk
                    for (int i = 0; i < (int)F(1); i++) G.Tank.Add(Defs.Pick(0, UnityEngine.Random.value).name);
                    break;
                case "cell": Debug.Log("LOST cell " + Heap.I.Debug(new Vector3(F(1), 0, F(2)))); break;
                case "ground": foreach (var r in Heap.I.GetComponentsInChildren<MeshRenderer>()) r.enabled = a[1] == "1"; break;
                case "hmap": // the heap's height every 10 m
                    for (int z = 125; z >= 5; z -= 10)
                    {
                        var row = $"LOST hmap z={z,3}:";
                        for (int x = -75; x <= 75; x += 10) row += $" {Heap.I.Ground(new Vector3(x, 0, z)),5:0.0}";
                        Debug.Log(row);
                    }
                    break;
                case "reup": Heap.I.Reupload(); break;
                case "heapstat": Debug.Log("LOST heap " + Heap.I.Stat()); break;
                case "lights": // lights 0|1: switch the scenery's point lights, to measure what they cost
                    foreach (var l in FindObjectsByType<Light>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                        if (l.type == LightType.Point) l.enabled = a[1] == "1";
                    break;
                case "seed": G.New((uint)F(1)); break;
                case "merge": Merge.Call(new Vector3(F(1), F(2), F(3))); break;
                case "hole":
                    var bh = new GameObject("Black hole").AddComponent<BlackHole>();
                    bh.transform.position = new Vector3(F(1), F(2), F(3));
                    bh.vel = new Vector3(F(4), F(5), F(6));
                    break;
                case "pit": Heap.I.Pit(new Vector3(F(1), 0, F(3)), F(4), F(2)); break;
                case "carve": Heap.I.Carve(new Vector3(F(1), F(2), F(3)), F(4), null); break;
                case "depth": // x z r: the heap height at a point and the lowest point around it
                {
                    float lo = 99;
                    for (float dx = -F(3); dx <= F(3); dx += .5f)
                        for (float dz = -F(3); dz <= F(3); dz += .5f)
                        {
                            int c = Heap.At(new Vector3(F(1) + dx, 0, F(2) + dz));
                            if (c >= 0) lo = Mathf.Min(lo, Heap.I.Height(c));
                        }
                    int c0 = Heap.At(new Vector3(F(1), 0, F(2)));
                    Debug.Log($"LOST depth at ({F(1)}, {F(2)}): {(c0 >= 0 ? Heap.I.Height(c0) : 0):0.0}, lowest within {F(3)} m: {lo:0.0}, burned {Stats.Get("burned")}");
                    break;
                }
                case "clump": Debug.Log("LOST clump " + Tools.I.ClumpInfo()); break;
                case "log":
                    Debug.Log($"LOST t={Time.time:0.0} pos={P.transform.position} coins={G.Coins:0} earned={G.Earned:0} tool={Tools.I.Current} held={(Tools.I.Held ? Tools.I.Held.def.name : "-")} look={Tools.I.LookText} using={(Tools.I.Looking ? Tools.I.Looking.name : "-")} cam={P.Cam.transform.position} words={G.WordCount} left={Heap.I.Left}");
                    break;
                }
            }
            catch (Exception e)
            {
                Debug.LogError("LOST cmd " + raw + ": " + e);
            }
        }

        /// <summary>
        /// film name seconds ... end: a recorded shot. Inside: "key t x y z yaw pitch [fov]" camera keys (a smooth spline
        /// through them; none means the player's own view), "at t command" (any command, at that time; negative times
        /// run during "pre"), "pre s" (seconds of game run before recording starts), "hand 0|1" (the tool in view),
        /// "ease 0|1" (slow in and out over the whole shot), "shake t amount", "look x y z" (aim the keyed camera at a point).
        /// </summary>
        IEnumerator Film(string name, float secs, System.Collections.Generic.List<string> body)
        {
            var keys = new System.Collections.Generic.List<float[]>();
            var events = new System.Collections.Generic.List<(float t, string cmd)>();
            var shakes = new System.Collections.Generic.List<(float t, float a)>();
            float pre = 0;
            bool hand = false, ease = false, track = false, rel = false;
            Vector3? lookAt = null;
            float G(string s) => float.Parse(s, System.Globalization.CultureInfo.InvariantCulture);
            foreach (var l in body)
            {
                var b = l.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
                if (b.Length == 0 || b[0].StartsWith("#")) continue;
                switch (b[0])
                {
                case "key": keys.Add(b.Skip(1).Select(G).ToArray()); break;
                case "at": events.Add((G(b[1]), string.Join(" ", b.Skip(2)))); break;
                case "pre": pre = G(b[1]); break;
                case "hand": hand = b[1] == "1"; break;
                case "ease": ease = b[1] == "1"; break;
                case "shake": shakes.Add((G(b[1]), G(b[2]))); break;
                case "look": lookAt = new Vector3(G(b[1]), G(b[2]), G(b[3])); break;
                case "track": track = true; break;
                case "rel": rel = true; break;
                default: Do(l); break;
                }
            }
            events.Sort((x, y) => x.t.CompareTo(y.t));
            // unwrap the yaws so the camera turns the short way between keys
            for (int i = 1; i < keys.Count; i++)
                keys[i][4] = keys[i - 1][4] + Mathf.DeltaAngle(keys[i - 1][4], keys[i][4]);
            int mask = P.Cam.cullingMask;
            float fov0 = P.Cam.fieldOfView;
            if (!hand) P.Cam.cullingMask &= ~(1 << Refs.Held);
            int ev = 0, n0 = -Mathf.RoundToInt(pre * 30), n = Mathf.RoundToInt(secs * 30);
            Time.captureDeltaTime = 1 / 30f;
            for (int i = n0; i < n; i++)
            {
                float t = i / 30f;
                while (ev < events.Count && events[ev].t <= t + 1e-4f) Do(events[ev++].cmd);
                if (keys.Count > 0)
                {
                    float u = Mathf.Clamp(t, keys[0][0], keys[keys.Count - 1][0]);
                    if (ease && keys.Count > 1)
                    {
                        float a0 = keys[0][0], a1 = keys[keys.Count - 1][0], k = (u - a0) / Mathf.Max(1e-4f, a1 - a0);
                        u = a0 + (a1 - a0) * k * k * (3 - 2 * k);
                    }
                    var v = Spline(keys, u);
                    var pos = new Vector3(v[1], v[2], v[3]);
                    // rel: heights are above the heap's surface (smoothed, so the camera glides rather than bumps)
                    if (rel) pos.y += Heap.I.Ground(pos);
                    float sh = 0;
                    foreach (var (st, sa) in shakes)
                        if (t >= st && t < st + 1.2f) sh += sa * Mathf.Exp(-(t - st) * 5);
                    pos += new Vector3(Mathf.Sin(t * 61), Mathf.Sin(t * 47 + 1), Mathf.Sin(t * 53 + 2)) * sh * .12f;
                    P.Frozen = true;
                    P.enabled = false;
                    var lk = lookAt;
                    if (rel && lk.HasValue) lk = lk.Value + Vector3.up * Heap.I.Ground(lk.Value);
                    if (track && lastDrop) lookAt = Vector3.Lerp(lookAt ?? lastDrop.position, lastDrop.position, .25f);
                    if (track && lastDrop) lk = lookAt;
                    var rot = lk.HasValue ? Quaternion.LookRotation(lk.Value - pos) : Quaternion.Euler(v[5], v[4], 0);
                    P.Cam.transform.SetPositionAndRotation(pos, rot * Quaternion.Euler(sh * Mathf.Sin(t * 70) * 1.5f, sh * Mathf.Sin(t * 57) * 1.5f, 0));
                    if (v.Length > 6 && v[6] > 1) P.Cam.fieldOfView = v[6];
                }
                yield return Frames(1);
                if (i >= 0 && (Draft == 0 || i % Draft == 0 || i == n - 1)) Snap($"{name}/{i:0000}", true);
            }
            while (ev < events.Count) Do(events[ev++].cmd);
            Time.captureDeltaTime = 0;
            P.Cam.cullingMask = mask;
            P.Cam.fieldOfView = fov0;
        }
        /// <summary>A Catmull-Rom spline through the keys, each key being time then values.</summary>
        static float[] Spline(System.Collections.Generic.List<float[]> k, float t)
        {
            int m = k[0].Length;
            if (k.Count == 1) return k[0];
            int i = 0;
            while (i < k.Count - 2 && t > k[i + 1][0]) i++;
            float[] p0 = k[Mathf.Max(0, i - 1)], p1 = k[i], p2 = k[i + 1], p3 = k[Mathf.Min(k.Count - 1, i + 2)];
            float u = Mathf.Clamp01((t - p1[0]) / Mathf.Max(1e-4f, p2[0] - p1[0]));
            var o = new float[m];
            o[0] = t;
            // tangents scaled by the time spans, so uneven keys still move smoothly
            float d1 = p2[0] - p1[0], d0 = Mathf.Max(1e-4f, p2[0] - p0[0]), d2 = Mathf.Max(1e-4f, p3[0] - p1[0]);
            for (int j = 1; j < m; j++)
            {
                float a = j < p0.Length ? p0[j] : p1[j], b = p1[j], c = j < p2.Length ? p2[j] : b, d = j < p3.Length ? p3[j] : c;
                float m1 = (c - a) / d0 * d1, m2 = (d - b) / d2 * d1;
                if (p0 == p1) m1 = (c - b);
                if (p3 == p2) m2 = (c - b);
                float u2 = u * u, u3 = u2 * u;
                o[j] = (2 * u3 - 3 * u2 + 1) * b + (u3 - 2 * u2 + u) * m1 + (-2 * u3 + 3 * u2) * c + (u3 - u2) * m2;
            }
            return o;
        }

        /// <summary>One command per line: "wait s", "frames n", "shot name", "fps label", or any command from Do.</summary>
        IEnumerator Shots(string[] lines)
        {
            for (int li = 0; li < lines.Length; li++)
            {
                var line = lines[li];
                var a = line.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
                if (a.Length == 0 || a[0].StartsWith("#")) continue;
                float F(int i) => float.Parse(a[i], System.Globalization.CultureInfo.InvariantCulture);
                if (a[0] == "film")
                {
                    var body = new System.Collections.Generic.List<string>();
                    while (++li < lines.Length && lines[li].Trim() != "end") body.Add(lines[li].Trim());
                    yield return Film(a[1], F(2), body);
                    continue;
                }
                Do(line);
                if (a[0] == "press")
                    foreach (var b in a.Skip(1))
                    {
                        InputSystem.QueueStateEvent(Gamepad.current, new GamepadState((GamepadButton)Enum.Parse(typeof(GamepadButton), b)));
                        yield return null;
                        yield return null;
                        InputSystem.QueueStateEvent(Gamepad.current, new GamepadState());
                        yield return new WaitForSecondsRealtime(.12f);
                    }
                if (a[0] == "wait")
                {
                    render = 99999;
                    yield return new WaitForSecondsRealtime(F(1));
                    render = 0;
                }
                if (a[0] == "frames") yield return Frames((int)F(1));
                // rec name seconds: a numbered run of frames at 30 a second, for videos
                // dolly name seconds x y z yaw pitch x y z yaw pitch: the same, gliding the camera between two shots
                if (a[0] == "rec" || a[0] == "dolly")
                {
                    float secs = F(2);
                    int n = Mathf.RoundToInt(secs * 30);
                    Time.captureDeltaTime = 1 / 30f;
                    for (int i = 0; i < n; i++)
                    {
                        if (a[0] == "dolly")
                        {
                            float k = Mathf.SmoothStep(0, 1, i / (float)(n - 1));
                            var p0 = new Vector3(F(3), F(4), F(5));
                            var p1 = new Vector3(F(8), F(9), F(10));
                            var at = Vector3.Lerp(p0, p1, k);
                            if (a.Length > 13 && a[13] == "cat")
                            {
                                // keep Nonce framed: aim at her instead of the given angles, and pet her now and then
                                var d = Cat.I.transform.position + Vector3.up * .22f - at;
                                Fly(at, Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg, -Mathf.Atan2(d.y, new Vector2(d.x, d.z).magnitude) * Mathf.Rad2Deg);
                                if (i % 50 == 0) Cat.I.Use();
                            }
                            else Fly(at, Mathf.LerpAngle(F(6), F(11), k), Mathf.Lerp(F(7), F(12), k));
                        }
                        if (a[0] == "rec" && a.Length > 5 && a[3] == "sweep")
                        {
                            // rec NAME SECS sweep dyaw dpitch: pan the player's view across the pile as it records
                            P.Yaw += F(4) / n;
                            P.Pitch += F(5) / n;
                        }
                        if (a[0] == "rec" && a.Length > 3 && a[3] == "cat")
                        {
                            // keep Nonce in the middle of the shot, and give her a pet now and then
                            var d = Cat.I.transform.position + Vector3.up * .25f - P.Cam.transform.position;
                            P.Yaw = Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
                            P.Pitch = -Mathf.Atan2(d.y, new Vector2(d.x, d.z).magnitude) * Mathf.Rad2Deg;
                            if (i % 45 == 0) Cat.I.Use();
                        }
                        yield return Frames(1);
                        Snap($"{a[1]}/{i:0000}", true);
                    }
                    Time.captureDeltaTime = 0;
                }
                if (a[0] == "shot")
                {
                    yield return Frames(3);
                    Snap(a[1]);
                }
                if (a[0] == "pads") // log every input device, then the gamepad's state for a few seconds
                {
                    foreach (var d in UnityEngine.InputSystem.InputSystem.devices)
                        Debug.Log($"LOST device {d.name} layout {d.layout} iface {d.description.interfaceName} product {d.description.product} caps {d.description.capabilities}");
                    float until = Time.realtimeSinceStartup + F(1);
                    string was = "";
                    while (Time.realtimeSinceStartup < until)
                    {
                        var g = UnityEngine.InputSystem.Gamepad.current;
                        string now = g == null ? "no gamepad" : $"{g.name} LS {g.leftStick.ReadValue()} RS {g.rightStick.ReadValue()} A {g.buttonSouth.isPressed} B {g.buttonEast.isPressed} RT {g.rightTrigger.ReadValue():0.00} focus {Application.isFocused}";
                        if (now != was) Debug.Log("LOST pad " + now);
                        was = now;
                        yield return null;
                    }
                }
                if (a[0] == "fps")
                {
                    render = 99999;
                    int f0 = Time.frameCount;
                    float t0 = Time.realtimeSinceStartup;
                    yield return new WaitForSecondsRealtime(2);
                    Debug.Log($"LOST fps {a[1]} {(Time.frameCount - f0) / (Time.realtimeSinceStartup - t0):0}");
                    render = 0;
                }
            }
        }
    }
}
