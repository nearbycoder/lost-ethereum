using System.Collections.Generic;
using UnityEngine;

namespace LostEth
{
    /// <summary>
    /// Every sound in the game. Clips come from Resources/Audio, named like burn_1, burn_2 (takes of one sound).
    /// Each sound belongs to a mixer group the player can turn up or down: fx, burner, coins, tools, amb, ui, music.
    /// </summary>
    public class Sfx : MonoBehaviour
    {
        static Sfx I;
        readonly Dictionary<string, List<AudioClip>> clips = new Dictionary<string, List<AudioClip>>();
        readonly List<AudioSource> pool = new List<AudioSource>();
        readonly Dictionary<string, float> last = new Dictionary<string, float>();
        readonly Dictionary<string, int> asked = new Dictionary<string, int>();
        readonly Dictionary<string, AudioSource> loops = new Dictionary<string, AudioSource>();
        readonly Dictionary<string, float> loopWant = new Dictionary<string, float>();
        readonly Dictionary<string, AudioSource> score = new Dictionary<string, AudioSource>();
        AudioSource amb, amb2;
        string want;
        int at;
        public static float Master = .8f;
        public static bool MuteInBackground = true;
        public static readonly Dictionary<string, float> Vol = new Dictionary<string, float> {
            ["music"] = .5f, ["fx"] = 1, ["burner"] = 1, ["coins"] = .8f, ["tools"] = 1, ["amb"] = .7f, ["ui"] = .8f
        };
        static string Group(string n)
        {
            if (n.StartsWith("burn") || n == "fire" || n == "whoomp" || n == "spit") return "burner";
            if (n == "coins" || n == "jackpot" || n == "cash" || n == "kaching") return "coins";
            if (n == "vacuum" || n == "blow" || n == "gulp" || n == "magnet" || n == "clank" || n == "fling" || n == "torch" || n == "grapple" ||
                n == "pulse" || n == "pop" || n == "equip" || n.StartsWith("bh_"))
                return "tools";
            if (n == "click" || n == "hover" || n == "tip" || n == "word" || n == "achievement" || n == "open" || n == "close" || n == "buy" ||
                n == "deny" || n == "toast")
                return "ui";
            if (n.StartsWith("amb")) return "amb";
            return "fx";
        }
        static float G(string n) => Vol.TryGetValue(Group(n), out var v) ? v : 1;

        void Awake()
        {
            I = this;
            foreach (var c in Resources.LoadAll<AudioClip>("Audio"))
            {
                string n = c.name.TrimEnd('0', '1', '2', '3', '4', '5', '6', '7', '8', '9').TrimEnd('_');
                if (!clips.TryGetValue(n, out var l)) clips[n] = l = new List<AudioClip>();
                l.Add(c);
            }
            for (int i = 0; i < 32; i++)
            {
                var s = new GameObject("sfx").AddComponent<AudioSource>();
                s.transform.parent = transform;
                s.playOnAwake = false;
                s.dopplerLevel = 0;
                s.rolloffMode = AudioRolloffMode.Linear;
                s.maxDistance = 50;
                s.minDistance = 4;
                pool.Add(s);
            }
            foreach (var c in Resources.LoadAll<AudioClip>("Score")) Track(c.name, c);
            foreach (var n in new[] { "music_deck", "music_deep", "music_menu" })
                if (clips.TryGetValue(n, out var l) && !score.ContainsKey(n.Substring(6)))
                    Track(n.Substring(6), l[0]);
            amb = Src(true);
            amb2 = Src(true);
        }
        AudioSource Src(bool loop)
        {
            var s = gameObject.AddComponent<AudioSource>();
            s.playOnAwake = false;
            s.loop = loop;
            s.volume = 0;
            return s;
        }
        void Track(string n, AudioClip c)
        {
            var s = score[n] = Src(true);
            s.clip = c;
        }

        public static void Play(string n, float vol = 1, Vector3? p = null, float pitch = 0)
        {
            if (!I || !I.clips.TryGetValue(n, out var c)) return;
            float t = Time.unscaledTime;
            if (I.last.TryGetValue(n, out float l) && t - l < .035f) return;
            I.last[n] = t;
            var s = I.pool[I.at = (I.at + 1) % I.pool.Count];
            s.clip = c[Random.Range(0, c.Count)];
            s.volume = vol * G(n);
            s.pitch = pitch > 0 ? pitch : Random.Range(.94f, 1.06f);
            s.spatialBlend = p.HasValue ? .8f : 0;
            if (p.HasValue) s.transform.position = p.Value;
            s.Play();
        }

        /// <summary>A piece of scrap hitting something: the sound depends on what it is made of.</summary>
        public static void Hit(Kind k, Vector3 p, float vol)
        {
            if (vol < .03f) return;
            string n = k switch {
                Kind.Metal => "hit_metal", Kind.Plastic => "hit_plastic", Kind.Paper => "hit_paper", Kind.Wood => "hit_wood",
                Kind.Rubber => "hit_rubber", Kind.Glass => "hit_glass", Kind.Cloth => "hit_cloth", _ => "hit_plastic"
            };
            Play(n, Mathf.Clamp01(vol) * .7f, p, Random.Range(.85f, 1.15f));
        }

        /// <summary>Keep a loop alive this frame at the given volume; it fades out when no longer asked for.</summary>
        public static void Loop(string n, float vol, float pitch = 1)
        {
            if (!I || !I.clips.TryGetValue(n, out var c)) return;
            if (!I.loops.TryGetValue(n, out var s))
            {
                s = I.Src(true);
                s.clip = c[0];
                I.loops[n] = s;
            }
            I.asked[n] = Time.frameCount;
            I.loopWant[n] = vol * G(n);
            if (vol > 0 && !s.isPlaying) s.Play();
            s.pitch = Mathf.Lerp(s.pitch, pitch, Time.unscaledDeltaTime * 6);
        }
        /// <summary>Cross-fade to a track: deck, deep or menu.</summary>
        /// <summary>Automated test runs play silently (pass -sound to hear them).</summary>
        public static bool Silent = System.Array.Exists(System.Environment.GetCommandLineArgs(), a => a == "-play" || a == "-shots")
                                    && !System.Array.Exists(System.Environment.GetCommandLineArgs(), a => a == "-sound");

        public static void Music(string n)
        {
            if (I) I.want = I.score.ContainsKey(n) ? n : null;
        }

        void Update()
        {
            AudioListener.volume = Silent ? 0 : Master * (MuteInBackground && !Application.isFocused && !Application.isEditor ? 0 : 1);
            float dt = Time.unscaledDeltaTime;
            foreach (var l in loops)
            {
                var s = l.Value;
                bool alive = asked[l.Key] >= Time.frameCount - 1;
                float to = alive ? loopWant[l.Key] : 0;
                s.volume = Mathf.MoveTowards(s.volume, to, dt * (alive ? 5 : 3));
                if (s.volume <= 0 && s.isPlaying && !alive) s.Stop();
            }
            float full = Vol["music"] * .5f * (Game.I && Game.I.Has("radio") || Game.I && Game.I.InMenu ? 1 : .55f);
            foreach (var t in score)
            {
                var m = t.Value;
                bool on = t.Key == want;
                if (on && !m.isPlaying) m.Play();
                m.volume = Mathf.MoveTowards(m.volume, on ? full : 0, dt * .25f);
                if (!on && m.volume <= 0 && m.isPlaying) m.Pause();
            }
            // wind and gulls up top, a low hum of machinery and dripping deep in the pit
            float depth = Game.I && Game.I.Player ? Mathf.Clamp01(-Game.I.Player.transform.position.y / 20) : 0;
            Amb(amb, "amb_wind", (1 - depth * .7f) * .45f);
            Amb(amb2, "amb_deep", depth * .5f);
        }
        void Amb(AudioSource s, string n, float v)
        {
            if (!clips.TryGetValue(n, out var c)) return;
            if (s.clip != c[0])
            {
                s.clip = c[0];
                s.Play();
            }
            s.volume = Mathf.MoveTowards(s.volume, v * Vol["amb"] * (Game.I && Game.I.InMenu ? .5f : 1), Time.unscaledDeltaTime * .3f);
        }
    }
}
