using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace LostEth
{
    /// <summary>
    /// Explains each thing the first time the player meets it, one card at a time. The same texts fill the Guide page,
    /// so nothing is lost if a card is missed.
    /// </summary>
    public class Tips : MonoBehaviour
    {
        public static bool Enabled = true;
        public class Tip
        {
            public string id, icon, title, text;
            public Func<bool> when;
            public bool Seen => Game.I.Flags.Contains("tip_" + id);
        }
        public static readonly List<Tip> All = new List<Tip>();
        static Tips I;
        readonly Queue<Tip> queue = new Queue<Tip>();
        float busy, poll;
        static Game G => Game.I;
        static Vector3 Me => G.Player.transform.position;

        static void Add(string id, string icon, string title, string text, Func<bool> when = null) =>
            All.Add(new Tip { id = id, icon = icon, title = title, text = text, when = when });

        static Tips()
        {
            Add("start", "wallet", "7,500 ETH, somewhere in there",
                "Back in 2016 you mined ether on a rig in your dorm. The hardware wallet went out with the rubbish. It's in this landfill. Dig.",
                () => G.PlayTime > 1.5f);
            Add("pick", "hand", "Pick things up", "[LMB] picks up the piece you're looking at. [LMB] again throws it. [RMB] puts it down.",
                () => G.PlayTime > 9);
            Add("burner", "flame", "The Burner", "Throw junk into the Burner's mouth to get paid. Heavier things pay more.",
                () => Stats.Get("picked") >= 1);
            Add("shop", "cart", "The Scrap Exchange", "Spend your money on upgrades with [TAB], or at the kiosk. Start with Carry strength.",
                () => G.Coins >= 30);
            Add("vacuum", "t_vacuum", "Scrap vacuum", "Hold [LMB] to suck up light junk. Point at the Burner and hold [RMB] to blow it all in. Switch tools with [SCROLL] or the number keys.",
                () => G.Has("vacuum"));
            Add("tank", "t_vacuum", "Tank full", "Blow the tank out into the Burner with [RMB]. A Bigger tank upgrade holds more.");
            Add("stick", "stick", "A USB stick!", "Don't burn it. Take it to the Stick Reader next to the Burner and press [E]. Some hold old wallets, some hold your seed words.");
            Add("crate", "crate", "A locked crate", "Hold [E] on it to pry it open. Crates from deeper down hold better things.");
            Add("gold", "coin", "Solid gold!", "Golden pieces are worth 40 times as much. They also sparkle and chime, so listen out for them.");
            Add("word", "key", "A seed word", "Your wallet is locked behind a 12-word seed phrase. Every word turns up somewhere. The goal card says where to look next.",
                () => G.WordCount >= 1);
            Add("backpack", "backpack", "Backpack", "Press [F] while holding something to stash it. [F] takes the last thing out; double-tap [F] to tip everything out.",
                () => G.Has("backpack"));
            Add("magnet", "t_magnet", "Magnet", "Hold [LMB] to pull metal out of the heap, even from a few pieces down. Let go to fling the lot.",
                () => G.Has("magnet"));
            Add("grapple", "grapple", "Grappling hook", "Press [GRAPPLE] to shoot the hook at whatever you aim at and get pulled there. Press it again, or jump, to let go.",
                () => G.Has("grapple"));
            Add("pulse", "pulse", "X-ray pulse", "Press [Q]: sticks, crates and gold within range light up through the heap for a few seconds.",
                () => G.Has("pulse"));
            Add("deep", "layers", "Deeper layers", "Each layer down holds heavier, more valuable junk, and better crates. You'll need the upgrades to lift it.",
                () => Me.y < -4.5f);
            Add("cat", "cat", "A cat!", "This is Nonce. Pet her with [E]. She's hungry: tins of cat food turn up in the heap.",
                () => Cat.I && (Cat.I.transform.position - Me).sqrMagnitude < 25);
            Add("drones", "drone", "Collector drones", "Drones carry junk from wherever you're digging to the Burner. Upgrade them on the Automation page.",
                () => G.Has("drones"));
            Add("lift", "lift", "Stuck down there?", "Buy the Pit lift (Player page) to ride up the wall from the bottom. Or grapple out.",
                () => Me.y < -10 && !G.Has("lift"));
            Add("robot", "gear", "A robot part", "Strange. Bring robot parts back to the deck: four of them might make something.",
                () => Robot.PartsFound >= 1);
            Add("blackhole", "blackhole", "Black hole", "Select it with [5] and [LMB] to throw a tiny singularity. It eats a sphere of the heap and sends it all to the Burner. Crates and your wallet are spat out safely.",
                () => G.Has("blackhole"));
            Add("merge", "blackhole", "The Merge", "With the black hole selected, [RMB] calls down a beam that pulls a whole crater into the Burner. It needs a while to charge again.",
                () => G.Has("merge"));
            Add("tray", "stick", "The tray", "Sticks, cat food and robot parts that machines dig up, or that you blow into the Burner, land in the tray by the Stick Reader. Press [E] at the reader to plug them in.",
                () => G.Tray.Count > 0);
            Add("phrase", "key", "All 12 words!", "The reader can now unlock your wallet. Its signal is marked on screen. Go and get it.",
                () => G.Flags.Contains("phrase"));
        }

        void Awake() => I = this;

        /// <summary>Show a tip now (if it hasn't been seen).</summary>
        public static void Show(string id)
        {
            if (!I || !Enabled || G.InMenu) return;
            var t = All.FirstOrDefault(x => x.id == id);
            if (t == null || t.Seen || I.queue.Contains(t)) return;
            I.queue.Enqueue(t);
        }
        /// <summary>The player did something a tip explains, so it no longer needs explaining.</summary>
        public static void Did(string what)
        {
            if (!G) return;
            G.Flags.Add("did_" + what);
            if (what == "pick" || what == "throw" || what == "burn") G.Flags.Add("tip_pick");
        }

        void Update()
        {
            if (!G || G.InMenu || G.Paused || Shop.Showing || Cine.Playing) return;
            busy -= Time.deltaTime;
            poll -= Time.deltaTime;
            if (poll < 0 && Enabled)
            {
                poll = .5f;
                foreach (var t in All)
                    if (!t.Seen && t.when != null && !queue.Contains(t) && t.when())
                        queue.Enqueue(t);
            }
            if (busy > 0 || queue.Count == 0) return;
            var n = queue.Dequeue();
            if (n.Seen) return;
            G.Flags.Add("tip_" + n.id);
            Hud.I?.Tip(n.icon, n.title, n.text);
            busy = 10;
        }
    }
}
