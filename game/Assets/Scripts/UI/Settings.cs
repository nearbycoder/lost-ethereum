using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace LostEth
{
    /// <summary>Every option the player can change, stored in PlayerPrefs and applied at once.</summary>
    public static class Settings
    {
        public class Opt
        {
            public string id, tab, title, hint;
            public string[] choices;
            public float min, max, step, def;
            public System.Func<float, string> fmt;
            public System.Action<float> apply;
            public float v;
            public bool Toggle => choices != null && choices.Length == 2 && choices[0] == "Off";
        }
        public static readonly List<Opt> All = new List<Opt>();
        static readonly Dictionary<string, Opt> by = new Dictionary<string, Opt>();
        public static readonly string[] Tabs = { "General", "Graphics", "Audio", "Controls", "Controller" };

        static Opt Slider(string tab, string id, string title, float min, float max, float step, float def, System.Func<float, string> fmt,
                          System.Action<float> apply, string hint = null)
        {
            var o = new Opt { tab = tab, id = id, title = title, min = min, max = max, step = step, def = def, fmt = fmt, apply = apply, hint = hint };
            All.Add(o);
            by[id] = o;
            return o;
        }
        static Opt Choice(string tab, string id, string title, string[] choices, int def, System.Action<int> apply, string hint = null)
        {
            var o = new Opt {
                tab = tab, id = id, title = title, choices = choices, min = 0, max = choices.Length - 1, step = 1, def = def,
                apply = v => apply(Mathf.RoundToInt(v)), hint = hint
            };
            All.Add(o);
            by[id] = o;
            return o;
        }
        static readonly string[] OffOn = { "Off", "On" };
        static string Pct(float v) => Mathf.RoundToInt(v * 100) + "%";
        public static Opt Get(string id) => by[id];

        static UniversalRenderPipelineAsset Urp => QualitySettings.renderPipeline as UniversalRenderPipelineAsset ?? UniversalRenderPipeline.asset;
        static bool applyingPreset;

        static Settings()
        {
            const string G = "General", V = "Graphics", A = "Audio", C = "Controller";
            Slider(G, "sens", "Mouse sensitivity", .1f, 3, .05f, 1, v => v.ToString("0.00"), v => In.Sensitivity = v);
            Choice(G, "invert", "Invert mouse Y", OffOn, 0, v => In.InvertY = v == 1);
            Slider(G, "fov", "Field of view", 60, 100, 1, 78, v => v.ToString("0") + "°", v => Player.Fov = v);
            Slider(G, "bob", "Head bob", 0, 1, .05f, 1, Pct, v => Player.Bob = v);
            Slider(G, "shake", "Screen shake", 0, 1, .05f, 1, Pct, v => Cam.Scale = v);
            Choice(G, "uisize", "Interface size", new[] { "Small", "Medium", "Large" }, 1, v => Hud.Scale(v));
            Choice(G, "tips", "Tutorial tips", OffOn, 1, v => Tips.Enabled = v == 1);
            Choice(G, "floats", "Money pop-ups", OffOn, 1, v => Hud.Floats = v == 1);

            Choice(V, "preset", "Quality preset", new[] { "Low", "Medium", "High", "Ultra", "Custom" }, Application.isMobilePlatform || Game.Web ? 1 : 2,
                   Preset, "Sets everything below at once.");
            Choice(V, "window", "Display mode", new[] { "Fullscreen", "Borderless", "Windowed" }, 1, Window);
            Choice(V, "res", "Resolution", Resolutions().Select(r => $"{r.width} × {r.height}").ToArray(), Resolutions().Length - 1, Res);
            Slider(V, "scale", "Render scale", .5f, 1, .05f, 1, Pct, v =>
                   {
                       if (Urp) Urp.renderScale = v;
                   }, "Lower is faster and blurrier.");
            Choice(V, "aa", "Anti-aliasing", new[] { "Off", "FXAA", "SMAA", "TAA" }, 2, AA);
            Choice(V, "shadows", "Shadows", new[] { "Off", "Low", "Medium", "High" }, 2, Shadows);
            Slider(V, "shadowdist", "Shadow distance", 20, 150, 5, 70, v => v.ToString("0") + " m", v =>
                   {
                       if (Urp) Urp.shadowDistance = v;
                   });
            Slider(V, "view", "Heap view distance", 50, 200, 10, 120, v => v.ToString("0") + " m", v => Heap.ViewDistance = v,
                   "How far away pieces of junk are drawn.");
            Slider(V, "detail", "Heap detail", .5f, 1.5f, .1f, 1, Pct, v => Heap.Detail = v, "How far out the heap is drawn in full detail.");
            Choice(V, "heapshadows", "Junk shadows", OffOn, 1, v => Refs.HeapShadows = v == 1);
            Choice(V, "ao", "Ambient occlusion", OffOn, 1, v => Post.AO = v == 1);
            Choice(V, "bloom", "Bloom", OffOn, 1, v => Post.Bloom = v == 1);
            Slider(V, "bright", "Brightness", -1, 1, .05f, 0, v => (v >= 0 ? "+" : "") + v.ToString("0.00"), v => Post.Exposure = v);
            Choice(V, "vsync", "V-sync", OffOn, 1, v => QualitySettings.vSyncCount = v);
            Choice(V, "fps", "Frame rate cap", new[] { "30", "60", "120", "144", "Unlimited" }, 4,
                   v => Application.targetFrameRate = new[] { 30, 60, 120, 144, -1 }[v]);

            Slider(A, "vol", "Master", 0, 1, .05f, .8f, Pct, v => Sfx.Master = v);
            Slider(A, "music", "Music", 0, 1, .05f, .5f, Pct, v => Sfx.Vol["music"] = v);
            Slider(A, "fx", "Effects", 0, 1, .05f, 1, Pct, v => Sfx.Vol["fx"] = v);
            Slider(A, "burner", "Burner", 0, 1, .05f, 1, Pct, v => Sfx.Vol["burner"] = v, "The roar of the fire and every burn.");
            Slider(A, "coins", "Money", 0, 1, .05f, .8f, Pct, v => Sfx.Vol["coins"] = v, "Coin and jackpot sounds.");
            Slider(A, "tools", "Tools", 0, 1, .05f, 1, Pct, v => Sfx.Vol["tools"] = v, "Vacuum, magnet, torch.");
            Slider(A, "amb", "Ambience", 0, 1, .05f, .7f, Pct, v => Sfx.Vol["amb"] = v, "Wind, gulls and the distant city.");
            Slider(A, "ui", "Interface", 0, 1, .05f, .8f, Pct, v => Sfx.Vol["ui"] = v);
            Choice(A, "bgmute", "Mute when in background", OffOn, 1, v => Sfx.MuteInBackground = v == 1);

            Slider(C, "padsens", "Look sensitivity", .2f, 3, .05f, 1, v => v.ToString("0.00"), v => In.PadSensitivity = v);
            Choice(C, "padinvert", "Invert look Y", OffOn, 0, v => In.PadInvertY = v == 1);
            Slider(C, "dead", "Stick dead zone", .05f, .4f, .01f, .15f, Pct, v => In.Deadzone = v);
            Choice(C, "rumble", "Vibration", OffOn, 1, v => In.Rumble = v == 1);
        }

        static Resolution[] res;
        public static Resolution[] Resolutions()
        {
            if (res == null)
            {
                res = Screen.resolutions.GroupBy(r => (r.width, r.height)).Select(g => g.Last()).Where(r => r.height >= 600).ToArray();
                if (res.Length == 0) res = new[] { new Resolution { width = Screen.width, height = Screen.height } };
            }
            return res;
        }
        static void Window(int v)
        {
            if (Application.isMobilePlatform || Game.Web || Application.isEditor) return;
            Screen.fullScreenMode = v == 0 ? FullScreenMode.ExclusiveFullScreen : v == 1 ? FullScreenMode.FullScreenWindow : FullScreenMode.Windowed;
        }
        static void Res(int v)
        {
            if (Application.isMobilePlatform || Game.Web || Application.isEditor) return;
            var r = Resolutions()[Mathf.Clamp(v, 0, Resolutions().Length - 1)];
            Screen.SetResolution(r.width, r.height, Screen.fullScreenMode);
        }
        static void AA(int v)
        {
            var cam = Camera.main ? Camera.main.GetUniversalAdditionalCameraData() : null;
            if (!cam) return;
            cam.antialiasing = v == 0 ? AntialiasingMode.None : v == 1 ? AntialiasingMode.FastApproximateAntialiasing
                             : v == 2 ? AntialiasingMode.SubpixelMorphologicalAntiAliasing : AntialiasingMode.TemporalAntiAliasing;
            cam.antialiasingQuality = AntialiasingQuality.High;
        }
        static void Shadows(int v)
        {
            var a = Urp;
            if (!a) return;
            a.mainLightShadowmapResolution = v <= 1 ? 1024 : v == 2 ? 2048 : 4096;
            a.shadowCascadeCount = v <= 1 ? 1 : v == 2 ? 2 : 4;
            Post.Shadows = v > 0;
            Post.SoftShadows = v >= 2;
        }
        /// <summary>Low, Medium, High and Ultra fill in every graphics option below them.</summary>
        static void Preset(int p)
        {
            if (p == 4 || applyingPreset) return;
            applyingPreset = true;
            void S(string id, float v) => Set(id, v, false);
            S("scale", new[] { .7f, .85f, 1, 1 }[p]);
            S("aa", new[] { 1, 2, 2, 3 }[p]);
            S("shadows", new[] { 1, 2, 2, 3 }[p]);
            S("shadowdist", new[] { 35, 55, 80, 120 }[p]);
            S("view", new[] { 70, 100, 130, 180 }[p]);
            S("detail", new[] { .6f, .8f, 1, 1.4f }[p]);
            S("heapshadows", new[] { 0, 0, 1, 1 }[p]);
            S("ao", new[] { 0, 0, 1, 1 }[p]);
            S("bloom", new[] { 0, 1, 1, 1 }[p]);
            applyingPreset = false;
        }

        public static void Set(string id, float v, bool store = true)
        {
            var o = by[id];
            o.v = Mathf.Clamp(Mathf.Round((v - o.min) / o.step) * o.step + o.min, o.min, o.max);
            o.apply(o.v);
            if (o.tab == "Graphics" && id != "preset" && id != "window" && id != "res" && id != "vsync" && id != "fps" && id != "bright" &&
                !applyingPreset && by["preset"].v != 4)
            {
                by["preset"].v = 4;
                if (store) PlayerPrefs.SetFloat("opt_preset", 4);
            }
            if (store && !Game.NoSave)
            {
                PlayerPrefs.SetFloat("opt_" + id, o.v);
                PlayerPrefs.Save();
            }
        }
        public static string Show(Opt o) => o.choices != null ? o.choices[Mathf.Clamp((int)o.v, 0, o.choices.Length - 1)] : o.fmt(o.v);

        public static void Load()
        {
            foreach (var o in All)
            {
                o.v = PlayerPrefs.GetFloat("opt_" + o.id, o.def);
                if (o.id != "preset") o.apply(o.v);
            }
            In.Load();
        }
        public static void Defaults(string tab)
        {
            foreach (var o in All.Where(o => o.tab == tab)) Set(o.id, o.def);
            if (tab == "Graphics") Set("preset", by["preset"].def);
        }
    }

    /// <summary>The post-processing switches, applied to the scene's volume.</summary>
    public static class Post
    {
        public static bool AO = true, Bloom = true, Shadows = true, SoftShadows = true;
        public static float Exposure;
        public static void Apply(Volume v, Light sun, ScriptableRendererData data)
        {
            if (v && v.profile)
            {
                if (v.profile.TryGet<UnityEngine.Rendering.Universal.Bloom>(out var b)) b.active = Bloom;
                if (v.profile.TryGet<ColorAdjustments>(out var c)) c.postExposure.value = .15f + Exposure * .8f;
            }
            if (sun)
            {
                sun.shadows = !Shadows ? LightShadows.None : SoftShadows ? LightShadows.Soft : LightShadows.Hard;
            }
            if (data)
                foreach (var f in data.rendererFeatures)
                    if (f && f.name.Contains("Ambient")) f.SetActive(AO);
        }
    }
}
