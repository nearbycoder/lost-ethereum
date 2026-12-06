using System.Collections.Generic;
using System.Linq;
using UnityEngine.UIElements;
using UnityEngine;

namespace LostEth
{
    /// <summary>
    /// The stick reader. Plug in USB sticks from the heap: most hold junk, some hold old wallets that pay out, a few are
    /// encrypted and take a while to crack, and certain ones hold words of your seed phrase. The last stick is the wallet.
    /// </summary>
    public class Terminal : Usable
    {
        public static Terminal I;
        public Renderer Screen;
        public PanelSettings Panel;
        Label text;
        public Transform[] SlotAt;
        public class Slot
        {
            public string stick;
            public float t, need;
            public bool crypt;
        }
        public readonly List<Slot> Slots = new List<Slot>();
        readonly List<string> log = new List<string>();
        float blink;
        int Max => Mathf.Min(4, (int)Game.I.Val("slots"));

        void Awake() => I = this;

        /// <summary>The monitor is a little UI panel drawn into a texture, shown through a CRT shader.</summary>
        void Start()
        {
            if (!Screen || !Panel) return;
            var rt = new RenderTexture(512, 384, 0, RenderTextureFormat.ARGB32) { useMipMap = true, autoGenerateMips = true, name = "Reader screen" };
            var ps = Instantiate(Panel);
            ps.targetTexture = rt;
            ps.scaleMode = PanelScaleMode.ConstantPixelSize;
            ps.scale = 1;
            ps.clearColor = true;
            ps.colorClearValue = new Color(.01f, .03f, .02f, 1);
            ps.SetScreenToPanelSpaceFunction(_ => new Vector2(float.NaN, float.NaN));
            var go = new GameObject("Reader UI");
            go.transform.parent = transform;
            var doc = go.AddComponent<UIDocument>();
            doc.panelSettings = ps;
            var root = doc.rootVisualElement;
            root.AddToClassList("root");
            root.AddToClassList("crt");
            text = new Label { enableRichText = true };
            text.AddToClassList("crtt");
            root.Add(text);
            var m = new Material(Refs.Mat("Monitor"));
            m.SetTexture("_MainTex", rt);
            m.SetVector("_Size", new Vector4(-.62f, .46f, 0, 0)); // the glass mesh is mapped by position; x runs right to left
            Screen.sharedMaterial = m;
        }

        public override string Prompt
        {
            get {
                var h = Tools.I ? Tools.I.Held : null;
                if (h && h.def.Has(Tag.Stick)) return Free ? "[E] Plug in the stick" : "The reader is full";
                int inPack = Game.I.Pack.Count(s => IsStick(Game.Unpack(s).d));
                if (inPack > 0) return Free ? $"[E] Plug in {Mathf.Min(inPack, FreeCount)} stick{(inPack > 1 ? "s" : "")} from your backpack" : "The reader is full";
                int inTray = Game.I.Tray.Count(s => IsStick(Game.Unpack(s).d));
                if (inTray > 0) return Free ? $"[E] Plug in {Mathf.Min(inTray, FreeCount)} stick{(inTray > 1 ? "s" : "")} from the tray ({inTray} waiting)" : $"The reader is full ({inTray} in the tray)";
                return "Stick reader: bring USB sticks from the heap";
            }
        }
        static bool IsStick(PieceDef d) => d != null && d.Has(Tag.Stick);
        public override bool CanUse => Free && (Tools.I.Held && Tools.I.Held.def.Has(Tag.Stick) || Game.I.CountFinds(IsStick) > 0);
        bool Free => FreeCount > 0;
        int FreeCount => Max - Slots.Count;

        public override void Use()
        {
            var h = Tools.I.Held;
            if (h && h.def.Has(Tag.Stick))
            {
                Tools.I.Drop(false);
                Insert(h.def.name);
                Loose.I.Release(h);
                return;
            }
            while (Free)
            {
                var d = Game.I.TakeFind(IsStick);
                if (d == null) break;
                Insert(d.name);
            }
            Game.I.Poke();
        }

        public void Insert(string stick)
        {
            float need = Game.I.Val("readspd");
            if (stick == "HardWallet") need = 4;
            Slots.Add(new Slot { stick = stick, need = need });
            Sfx.Play("plug", .7f, transform.position);
            Sfx.Play("beep", .4f, transform.position);
            Tips.Did("read");
            Write("> stick inserted. reading...");
        }

        void Update()
        {
            if (!Game.I || Game.I.InMenu) return;
            for (int i = Slots.Count - 1; i >= 0; i--)
            {
                var s = Slots[i];
                s.t += Time.deltaTime;
                if (s.t < s.need) continue;
                Slots.RemoveAt(i);
                Done(s);
            }
            Sfx.Loop("hdd", Slots.Count > 0 ? .15f : 0, 1);
            Draw();
        }

        static readonly string[] Junk = {
            "4,000 photos of someone's lunch.", "A half-finished novel about a lighthouse.", "Tax returns. Very boring tax returns.",
            "A folder called 'definitely not memes'. It's memes.", "A playlist: 'gym hype 2017'.", "Wedding videos. Lovely, but worthless.",
            "A spreadsheet tracking a sourdough starter.", "Nothing. Wiped clean.", "Fan fiction about two submarines.",
            "Holiday photos, all of a single goat.", "A screenplay called 'Moon Lambo'. Unfinished.", "Thousands of cat GIFs.",
            "A resume from 2014. Very proud of their Excel skills.", "Corrupted. Just noise.", "Pirated cartoons, badly encoded.",
        };

        void Done(Slot s)
        {
            if (!s.crypt) Stats.Add("read"); // a decrypted stick was already counted when it first went in
            int n = (int)Stats.Get("read");
            var at = transform.position + Vector3.up * 1.4f;
            if (s.stick == "HardWallet")
            {
                if (Game.I.WordCount < 12)
                {
                    Write("> HARDWARE WALLET DETECTED");
                    Write($"> enter seed phrase: {Game.I.WordCount}/12 words known");
                    Write("> locked. find the rest of your words.");
                    Sfx.Play("deny", .8f, at);
                    var p = Loose.I.Spawn(Defs.Get("HardWallet"), false, at + transform.forward * .6f, Quaternion.identity);
                    p.rb.linearVelocity = transform.forward * 2 + Vector3.up * 2;
                    Hud.I?.Toast("It's YOUR wallet! But it's locked: you need all 12 seed words first. Keep it safe.", "wallet");
                    Game.I.Flags.Add("walletfound");
                    return;
                }
                Write("> HARDWARE WALLET DETECTED");
                Write("> seed phrase accepted.");
                Write("> balance: 7,500 ETH");
                Ending.Begin();
                return;
            }
            if (s.crypt)
            {
                double pay = Game.I.Windfall(40, 400) * Game.I.Val("crypt");
                Write("> decrypted! an old exchange wallet.");
                Game.I.Earn(pay, at, "read");
                Fx.Coins(at, 30);
                Sfx.Play("jackpot", .8f, at);
                if (!Game.I.Flags.Contains("cracked"))
                {
                    Game.I.Flags.Add("cracked");
                    Found("crypt", at);
                }
                return;
            }
            string src = null;
            foreach (var (need, w) in new[] { (3, "stick3"), (8, "stick8"), (15, "stick15"), (25, "stick25"), (40, "stick40") })
                if (n >= need && !Game.I.Words[Game.WordFrom(w)])
                {
                    src = w;
                    break;
                }
            if (src != null && !Game.I.Words[Game.WordFrom(src)])
            {
                Write("> a text file: 'seed (DO NOT LOSE).txt'");
                Found(src, at);
                return;
            }
            float r = Random.value;
            if (r < .42f)
            {
                Write("> " + Junk[Random.Range(0, Junk.Length)]);
                Sfx.Play("meh", .5f, at);
                // only worth a toast when you are standing there to read it
                if (Game.I.Player && (Game.I.Player.transform.position - at).sqrMagnitude < 15 * 15)
                    Hud.I?.Toast("Stick read: " + log[log.Count - 1].Substring(2));
            }
            else if (r < .8f)
            {
                double pay = Game.I.Windfall(15, 40);
                Write("> an old wallet with a little dust in it.");
                Game.I.Earn(pay, at, "read");
                Fx.Coins(at, 12);
                Sfx.Play("coins", .7f, at);
            }
            else if (r < .93f)
            {
                Write("> ENCRYPTED. cracking...");
                Slots.Add(new Slot { stick = s.stick, need = 45 / Game.I.Val("crypt"), crypt = true });
                Hud.I?.Toast("An encrypted stick! It stays in the reader while it cracks.", "lock");
                Sfx.Play("beep", .5f, at, .7f);
            }
            else
            {
                double pay = Game.I.Windfall(100, 300);
                Write("> !!! a forgotten wallet with real money in it.");
                Game.I.Earn(pay, at, "read");
                Fx.Coins(at, 40);
                Sfx.Play("jackpot", .8f, at);
                Cam.Shake(.15f);
            }
            Achievements.Check();
        }
        void Found(string src, Vector3 at)
        {
            int w = Game.WordFrom(src);
            Game.I.Word(w);
            Write($"> word #{w + 1}: {Game.Phrase[w].ToUpperInvariant()}");
            Fx.Burst(at, 20);
        }

        void Write(string s)
        {
            log.Add(s);
            if (log.Count > 7) log.RemoveAt(0);
        }

        /// <summary>The wallet opened: the screen stops being a reader and shows the balance.</summary>
        public bool Jackpot;

        void Draw()
        {
            if (text == null) return;
            blink += Time.deltaTime;
            if (Jackpot)
            {
                bool on = blink % .8f < .55f;
                text.text = "<color=#9fe8b0>WALLET v1.0.3</color>\n<size=70%>> seed phrase: 12/12 OK\n> decrypting... done</size>\n" +
                            $"<size=210%><b>{(on ? "7,500" : " ")}</b></size>\n<size=120%><b>ETH</b></size>  <size=70%>balance restored_</size>";
                return;
            }
            var sb = new System.Text.StringBuilder();
            sb.Append("<color=#9fe8b0>STICK READER v2.1</color>\n");
            for (int i = 0; i < Slots.Count && i < Max; i++)
            {
                var s = Slots[i];
                int bars = Mathf.FloorToInt(s.t / s.need * 10);
                sb.Append($"[{i + 1}] {(s.crypt ? "crack" : "read ")} {new string('#', bars)}{new string('.', 10 - bars)}\n");
            }
            if (Slots.Count < Max) // free slots share one line, so the screen keeps room for what the sticks said
            {
                sb.Append("<color=#5f9c70>");
                for (int i = Slots.Count; i < Max; i++) sb.Append($"[{i + 1}] ");
                sb.Append(blink % 1 < .5f ? "_" : " ").Append("</color>\n");
            }
            int keep = Slots.Count >= Max ? 2 : 3; // a full reader needs every slot line
            foreach (var l in log.Skip(Mathf.Max(0, log.Count - keep))) sb.Append("<size=78%>").Append(l).Append("</size>\n");
            text.text = sb.ToString();
        }

        public List<string> Save() => Slots.Select(s => (s.crypt ? "#" : "") + s.stick).ToList();
        public void Load(List<string> l)
        {
            Slots.Clear();
            log.Clear();
            if (l == null) return;
            foreach (var s in l)
                Slots.Add(new Slot { stick = s.TrimStart('#'), crypt = s.StartsWith("#"), need = s.StartsWith("#") ? 30 : 3 });
        }
    }
}
