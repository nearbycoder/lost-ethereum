using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using UnityEngine;

namespace LostEth
{
    [Serializable] public class KV { public string k; public int v; }
    [Serializable] public class KD { public string k; public double v; }
    [Serializable] public class LooseSave { public string d; public bool g; public Vector3 p; public Quaternion r; }
    [Serializable] public class PlantSave { public int c; public float y; public string d; }

    [Serializable]
    public class SaveData
    {
        public int version = 1;
        public double coins, earned;
        public float time;
        public uint seed;
        public long left, start;
        public string heap;
        public List<KV> ups = new List<KV>();
        public List<string> flags = new List<string>(), ach = new List<string>(), off = new List<string>();
        public List<KD> stats = new List<KD>();
        public List<int> words = new List<int>();
        public List<string> pack = new List<string>(), tray = new List<string>();
        public List<LooseSave> loose = new List<LooseSave>();
        public List<PlantSave> plants = new List<PlantSave>();
        public int keys, catFed, cards;
        public List<string> tank = new List<string>();
        public string robot, cat;
        public Vector3 pos;
        public float yaw;
        public bool finished;
        public string factory;
        public List<string> reader = new List<string>();
    }

    /// <summary>Money, progress and saving. Everything else asks this class.</summary>
    [DefaultExecutionOrder(-40)]
    public class Game : MonoBehaviour
    {
        public static Game I;
        public double Coins, Earned;
        public float PlayTime;
        public readonly Dictionary<string, int> Level = new Dictionary<string, int>();
        public readonly HashSet<string> Flags = new HashSet<string>(), Ach = new HashSet<string>(), Off = new HashSet<string>();
        /// <summary>The backpack: piece names, with a * in front of golden ones.</summary>
        public readonly List<string> Pack = new List<string>();
        /// <summary>Finds the machines turned up (sticks, cat food, robot parts), waiting in the tray by the Stick Reader.</summary>
        public readonly List<string> Tray = new List<string>();
        public readonly bool[] Words = new bool[12];
        public int Keys, CatFed, Cards;
        /// <summary>What the vacuum has swallowed, in order.</summary>
        public readonly List<string> Tank = new List<string>();
        public bool Finished;
        public Player Player;
        public bool Paused, InMenu = true;
        public event Action Changed;
        /// <summary>Changes are gathered up and announced once a frame: late in the game hundreds of pieces burn a second.</summary>
        bool dirty;
        void LateUpdate()
        {
            if (dirty)
            {
                dirty = false;
                Changed?.Invoke();
            }
            Achievements.Tick();
        }
        public static bool NoSave;
        public static string SaveDir;
        public const int Slots = 3;
        public static int Slot { get => Mathf.Clamp(PlayerPrefs.GetInt("slot", 0), 0, Slots - 1); set => PlayerPrefs.SetInt("slot", value); }
        public static string PathOf(int slot) => Path.Combine(SaveDir ?? Application.persistentDataPath, $"lost-eth-{slot + 1}.sav");
        public string SavePath => PathOf(Slot);
        public static bool ForceWeb; // tests: lay out menus as the browser version does
        public static bool Web => ForceWeb || Application.platform == RuntimePlatform.WebGLPlayer;
        public static bool Console => false;
        float autosave = 60, gasUntil;
        public float GasLeft => Mathf.Max(0, gasUntil - Time.time);
        public bool GasOn => GasLeft > 0;

        /// <summary>Your seed phrase, as you wrote it on everything you owned.</summary>
        public static readonly string[] Phrase = {
            "rubber", "duck", "garbage", "moon", "kitten", "lucky", "gravity", "rescue", "magnet", "ember", "genesis", "merge"
        };
        public int WordCount => Words.Count(w => w);
        /// <summary>Where each word of the phrase turns up. Every word has exactly one place, so none can be missed.</summary>
        public static readonly string[] WordSources = {
            "stick3", "stick8", "stick15", "stick25", "stick40", "crypt", "crate", "safe", "cat", "bottle", "wreck", "robot"
        };
        public static readonly string[] WordHints = {
            "The 3rd stick you read", "The 8th stick you read", "The 15th stick you read", "The 25th stick you read", "The 40th stick you read",
            "The first encrypted stick you crack", "A locked crate from the Heavy metal layer or deeper", "The first safe you open",
            "Feed Nonce five tins of cat food", "A message in a bottle, down in the Old harbour", "The captain's safe in the wreck of the Genesis",
            "Rebuild VAL the robot and let it read its memory"
        };
        public static int WordFrom(string source) => Array.IndexOf(WordSources, source);

        void Awake()
        {
            I = this;
            Application.targetFrameRate = -1;
        }

        // ---- upgrades ---------------------------------------------------------------------------
        public int Lv(string id) => Level.TryGetValue(id, out int l) ? l : 0;
        public bool Has(string id) => Lv(id) > 0;
        /// <summary>A bought switch that is turned on.</summary>
        public bool On(string id) => Has(id) && !Off.Contains(id);
        public float Val(string id) => Upgrades.Get(id) is Up u && u.val != null ? u.val(Lv(id)) : Lv(id);
        public bool Open(Up u) =>
            (u.needs == null || Lv(u.needs) >= u.needLevel) && (u.gate == null || Flags.Contains(u.gate));
        public bool CanBuy(Up u) => Open(u) && Lv(u.id) < u.max && Coins >= u.Price(Lv(u.id));
        public bool Buy(Up u, bool free = false)
        {
            if (!Open(u) || Lv(u.id) >= u.max) return false;
            double p = u.Price(Lv(u.id));
            if (!free)
            {
                if (Coins < p) return false;
                Coins -= p;
            }
            Level[u.id] = Lv(u.id) + 1;
            Stats.Add("upgrades");
            Bought?.Invoke(u);
            dirty = true;
            Achievements.Check();
            return true;
        }
        public event Action<Up> Bought;
        public void Toggle(string id)
        {
            if (!Off.Remove(id)) Off.Add(id);
            dirty = true;
        }

        // ---- money ------------------------------------------------------------------------------
        /// <summary>Everything that multiplies income: the cat's house, trophies, a gas spike.</summary>
        public float Bonus => (Flags.Contains("shelter") ? 1.05f : 1) * (Flags.Contains("kitten") ? 1.05f : 1) * (1 + Trophies * .04f) *
                              (GasLeft > 0 ? 2 : 1);
        public int Trophies;
        public void Earn(double amount, Vector3? at = null, string why = null)
        {
            if (amount <= 0) return;
            Coins += amount;
            Earned += amount;
            Stats.Add("earned", amount);
            if (why != null) Stats.Add("earned_" + why, amount);
            Hud.I?.Gain(amount, at);
            dirty = true;
        }
        /// <summary>What the Burner is paying per second lately: stick wallets and other windfalls scale from this, not from
        /// the total, so they stay exciting without snowballing.</summary>
        public double Rate;
        double rateAcc;
        float rateT;
        public void Burned(double amount) => rateAcc += amount;
        void TickRate(float dt)
        {
            rateT += dt;
            if (rateT < 5) return;
            Rate += (rateAcc / rateT - Rate) * .08;
            rateAcc = 0;
            rateT = 0;
        }
        /// <summary>
        /// A windfall worth about this many pieces from the deepest layer you've reached, burned with your upgrades, with a
        /// floor for the early game. Tied to what a piece is worth rather than to income, so it can't snowball with automation.
        /// </summary>
        public double Windfall(double pieces, double floor)
        {
            int layer = Defs.LayerAt((float)Stats.Get("deepest"));
            double piece = Defs.MeanValue(layer) * Val("eff") * (1 + (Has("streak") ? Val("streak") * .5 : 0));
            return Math.Max(floor, piece * pieces) * UnityEngine.Random.Range(.8f, 1.3f) * Bonus;
        }
        public bool Spend(double amount)
        {
            if (Coins < amount) return false;
            Coins -= amount;
            dirty = true;
            return true;
        }
        public void Gas()
        {
            // another can tops the spike back up; it never banks more than one spike's worth
            float d = Has("gas") ? Val("gas") : 2.5f;
            gasUntil = Mathf.Max(gasUntil, Time.time + d);
            dirty = true;
        }
        public void Poke() => dirty = true;

        // ---- seed words -------------------------------------------------------------------------
        /// <summary>Recover a word of the phrase. Returns its number, or -1 if every word is already known.</summary>
        public int Word(int which = -1)
        {
            if (which < 0)
            {
                var missing = Enumerable.Range(0, 12).Where(i => !Words[i]).ToList();
                if (missing.Count == 0) return -1;
                which = missing[UnityEngine.Random.Range(0, missing.Count)];
            }
            if (Words[which]) return -1;
            Words[which] = true;
            Stats.Add("words");
            dirty = true;
            Hud.I?.Word(which);
            Achievements.Check();
            if (WordCount == 12) Flags.Add("phrase");
            return which;
        }

        // ---- the backpack -----------------------------------------------------------------------
        public int PackSize => Has("backpack") ? (int)Val("backpack") : 0;
        public bool Stash(Piece p)
        {
            if (Pack.Count >= PackSize) return false;
            Pack.Add((p.gold ? "*" : "") + p.def.name);
            dirty = true;
            return true;
        }
        /// <summary>Small finds go to the tray rather than lying about: sticks, cat food and robot parts.</summary>
        public static bool Trayable(PieceDef d) => d.Has(Tag.Stick) && !d.Has(Tag.Wallet) || d.Has(Tag.CatFood) || d.Has(Tag.Part);
        public const int TrayCap = 40;
        public bool ToTray(PieceDef d, bool gold = false)
        {
            if (!Trayable(d)) return false;
            if (d.Has(Tag.Stick) && !gold && Tray.Count(s => s[0] != '*' && Unpack(s).d.Has(Tag.Stick)) >= TrayCap)
            {
                // a full tray: spare sticks go in the fire for scrap instead of piling up for ever
                Earn(d.value * Burner.Yield, null, "burn");
                Stats.Add("spares");
                if (Flags.Add("trayfull"))
                    Hud.I?.Toast($"The stick tray is full ({TrayCap}). Spare sticks get burned for scrap until you read some. VAL can read them for you.", "stick");
                return true;
            }
            if (d.Has(Tag.CatFood) && Tray.Count(s => Unpack(s).d.Has(Tag.CatFood)) >= 10)
            {
                // ten tins is plenty: the rest go in the fire
                Earn(d.value * Burner.Yield, null, "burn");
                return true;
            }
            Tray.Add((gold ? "*" : "") + d.name);
            Stats.Add("trayed");
            dirty = true;
            return true;
        }
        /// <summary>Take the first matching find from the backpack, then the tray.</summary>
        public PieceDef TakeFind(Func<PieceDef, bool> ok)
        {
            foreach (var list in new[] { Pack, Tray })
                for (int i = list.Count - 1; i >= 0; i--)
                {
                    var d = Unpack(list[i]).d;
                    if (d == null || !ok(d)) continue;
                    list.RemoveAt(i);
                    dirty = true;
                    return d;
                }
            return null;
        }
        public int CountFinds(Func<PieceDef, bool> ok) => Pack.Count(s => ok(Unpack(s).d)) + Tray.Count(s => ok(Unpack(s).d));
        public static (PieceDef d, bool g) Unpack(string s) => (Defs.Get(s.TrimStart('*')), s.StartsWith("*"));

        // ---- the clock --------------------------------------------------------------------------
        void Update()
        {
            if (InMenu || Paused) return;
            PlayTime += Time.deltaTime;
            TickRate(Time.deltaTime);
            autosave -= Time.unscaledDeltaTime;
            if (autosave < 0)
            {
                autosave = 60;
                Save();
            }
        }
        void OnApplicationQuit()
        {
            if (!InMenu) Save();
        }
        void OnApplicationPause(bool p)
        {
            if (p && !InMenu) Save();
        }

        // ---- saving -----------------------------------------------------------------------------
        public static bool Exists(int slot) => File.Exists(PathOf(slot));
        public void Save()
        {
            if (NoSave || InMenu) return;
            try
            {
                var s = new SaveData {
                    coins = Coins, earned = Earned, time = PlayTime, seed = Heap.I.Seed, left = Heap.I.Left, start = Heap.I.Start,
                    keys = Keys, tank = new List<string>(Tank), catFed = CatFed, cards = Cards, finished = Finished,
                    pos = Player.transform.position, yaw = Player.Yaw, heap = Pack16(Heap.I.h),
                };
                s.ups = Level.Select(kv => new KV { k = kv.Key, v = kv.Value }).ToList();
                s.flags = Flags.ToList();
                s.ach = Ach.ToList();
                s.off = Off.ToList();
                s.stats = Stats.All.Select(kv => new KD { k = kv.Key, v = kv.Value }).ToList();
                s.words = Enumerable.Range(0, 12).Where(i => Words[i]).ToList();
                s.pack = Pack.ToList();
                s.tray = Tray.ToList();
                s.plants = Heap.I.Planted.Select(kv => new PlantSave { c = kv.Key, y = kv.Value.y, d = kv.Value.def }).ToList();
                foreach (var p in Loose.I.All)
                    if (p.def.Keep || p.gold || !Heap.Inside(p.transform.position) || p.def.value > 80)
                        s.loose.Add(new LooseSave { d = p.def.name, g = p.gold, p = p.transform.position, r = p.transform.rotation });
                s.robot = Robot.Save();
                s.cat = Cat.I ? Cat.I.Save() : null;
                s.factory = Factory.I ? Factory.I.Save() : null;
                s.reader = Terminal.I ? Terminal.I.Save() : null;
                var json = JsonUtility.ToJson(s);
                Directory.CreateDirectory(Path.GetDirectoryName(SavePath));
                string tmp = SavePath + ".tmp";
                using (var f = File.Create(tmp))
                using (var z = new GZipStream(f, System.IO.Compression.CompressionLevel.Optimal))
                using (var w = new StreamWriter(z))
                    w.Write(json);
                if (File.Exists(SavePath)) File.Delete(SavePath);
                File.Move(tmp, SavePath);
                Hud.I?.Saved();
            }
            catch (Exception e)
            {
                Debug.LogWarning("Save failed: " + e);
            }
        }
        public static SaveData Read(int slot)
        {
            try
            {
                using var f = File.OpenRead(PathOf(slot));
                using var z = new GZipStream(f, CompressionMode.Decompress);
                using var r = new StreamReader(z);
                return JsonUtility.FromJson<SaveData>(r.ReadToEnd());
            }
            catch (Exception e)
            {
                Debug.LogWarning("Load failed: " + e.Message);
                return null;
            }
        }
        public void Load(SaveData s)
        {
            Wipe();
            Coins = s.coins;
            Earned = s.earned;
            PlayTime = s.time;
            Keys = s.keys;
            Tank.AddRange(s.tank);
            CatFed = s.catFed;
            Cards = s.cards;
            Finished = s.finished;
            foreach (var kv in s.ups) Level[kv.k] = kv.v;
            foreach (var f in s.flags) Flags.Add(f);
            foreach (var a in s.ach) Ach.Add(a);
            foreach (var o in s.off) Off.Add(o);
            foreach (var kv in s.stats) Stats.All[kv.k] = kv.v;
            foreach (int w in s.words) Words[w] = true;
            Pack.AddRange(s.pack);
            if (s.tray != null) Tray.AddRange(s.tray);
            var heights = Unpack16(s.heap, Heap.I.h.Length);
            Heap.I.Load(heights, s.seed, s.left, s.start, s.plants.ToDictionary(p => p.c, p => (p.y, p.d)));
            foreach (var l in s.loose)
                if (Defs.Get(l.d) is PieceDef d)
                    Loose.I.Spawn(d, l.g, l.p, l.r);
            Player.Place(s.pos, s.yaw);
            Robot.Load(s.robot);
            if (Cat.I) Cat.I.Load(s.cat);
            if (Factory.I) Factory.I.Load(s.factory);
            Terminal.I?.Load(s.reader);
            Loaded();
        }
        public void New(uint seed)
        {
            Wipe();
            Heap.I.Generate(seed);
            Terminal.I?.Load(null);
            Robot.Load(null);
            if (Cat.I) Cat.I.Load(null);
            if (Factory.I) Factory.I.Load(null);
            Player.Place(World.Spawn, World.SpawnYaw);
            Loaded();
        }
        void Wipe()
        {
            Ending.Playing = false;
            if (Terminal.I) Terminal.I.Jackpot = false;
            Coins = Earned = 0;
            PlayTime = 0;
            Keys = CatFed = Cards = 0;
            Tank.Clear();
            Finished = false;
            Level.Clear();
            Flags.Clear();
            Ach.Clear();
            Off.Clear();
            Pack.Clear();
            Tray.Clear();
            Stats.All.Clear();
            Array.Clear(Words, 0, 12);
            if (Tools.I) Tools.I.Clear();
            if (Loose.I)
                for (int i = Loose.I.All.Count - 1; i >= 0; i--) Loose.I.Release(Loose.I.All[i]);
        }
        void Loaded()
        {
            autosave = 60;
            Trophies = Flags.Count(f => f.StartsWith("trophy:"));
            dirty = true;
            Started?.Invoke();
        }
        public event Action Started;

        static string Pack16(float[] h)
        {
            var b = new byte[h.Length * 2];
            for (int i = 0; i < h.Length; i++)
            {
                int q = Mathf.Clamp(Mathf.RoundToInt((h[i] + 40) * 800), 0, 65535);
                b[i * 2] = (byte)q;
                b[i * 2 + 1] = (byte)(q >> 8);
            }
            using var ms = new MemoryStream();
            using (var z = new DeflateStream(ms, System.IO.Compression.CompressionLevel.Optimal)) z.Write(b, 0, b.Length);
            return Convert.ToBase64String(ms.ToArray());
        }
        static float[] Unpack16(string s, int n)
        {
            var h = new float[n];
            using var ms = new MemoryStream(Convert.FromBase64String(s));
            using var z = new DeflateStream(ms, CompressionMode.Decompress);
            var b = new byte[n * 2];
            int got = 0;
            while (got < b.Length)
            {
                int r = z.Read(b, got, b.Length - got);
                if (r <= 0) break;
                got += r;
            }
            for (int i = 0; i < n; i++) h[i] = (b[i * 2] | b[i * 2 + 1] << 8) / 800f - 40;
            return h;
        }
    }

    /// <summary>Counters for the statistics page and achievements.</summary>
    public static class Stats
    {
        public static readonly Dictionary<string, double> All = new Dictionary<string, double>();
        public static void Add(string k, double v = 1) => All[k] = Get(k) + v;
        public static void Max(string k, double v) => All[k] = Math.Max(Get(k), v);
        public static double Get(string k) => All.TryGetValue(k, out var v) ? v : 0;
    }
}
