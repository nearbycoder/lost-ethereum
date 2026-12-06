using UnityEngine;
using System;
using System.Collections.Generic;
using System.Linq;

namespace LostEth
{
    /// <summary>Milestones, shown with a fanfare once and listed on the pause menu.</summary>
    public static class Achievements
    {
        public class A
        {
            public string id, title, desc;
            public Func<bool> done;
            public Func<float> progress;
        }
        public static readonly List<A> All = new List<A>();
        static Game G => Game.I;
        static void Add(string id, string title, string desc, Func<bool> done, Func<float> progress = null) =>
            All.Add(new A { id = id, title = title, desc = desc, done = done, progress = progress });
        static double S(string k) => Stats.Get(k);
        static float P(double v, double of) => (float)Math.Min(1, v / of);

        static Achievements()
        {
            Add("first", "First flame", "Burn your first piece of junk.", () => S("burned") >= 1);
            Add("burn100", "Stoker", "Burn 100 pieces.", () => S("burned") >= 100, () => P(S("burned"), 100));
            Add("burn10k", "Incinerator", "Burn 10,000 pieces.", () => S("burned") >= 10000, () => P(S("burned"), 10000));
            Add("burn1m", "The furnace never sleeps", "Burn a million pieces.", () => S("burned") >= 1e6, () => P(S("burned"), 1e6));
            Add("k1", "Pocket money", "Earn $1,000.", () => G.Earned >= 1000, () => P(G.Earned, 1000));
            Add("m1", "Millionaire (in scrap)", "Earn $1,000,000.", () => G.Earned >= 1e6, () => P(G.Earned, 1e6));
            Add("b1", "Whale", "Earn $1,000,000,000.", () => G.Earned >= 1e9, () => P(G.Earned, 1e9));
            Add("gold", "That's not junk", "Burn a golden piece.", () => S("gold") >= 1);
            Add("gold50", "Gold rush", "Burn 50 golden pieces.", () => S("gold") >= 50, () => P(S("gold"), 50));
            Add("stick", "Plug and pray", "Read your first USB stick.", () => S("read") >= 1);
            Add("stick50", "Data hoarder", "Read 50 sticks.", () => S("read") >= 50, () => P(S("read"), 50));
            Add("word1", "One word", "Recover a seed word.", () => G.WordCount >= 1);
            Add("word6", "Half a phrase", "Recover six seed words.", () => G.WordCount >= 6, () => P(G.WordCount, 6));
            Add("word12", "Total recall", "Recover all twelve seed words.", () => G.WordCount >= 12, () => P(G.WordCount, 12));
            Add("crate", "Finders keepers", "Pry open a crate.", () => S("crates") >= 1);
            Add("safe", "Safecracker", "Open a safe.", () => S("safes") >= 1);
            Add("deep1", "Going down", "Reach the Bulky layer.", () => S("deepest") >= 5);
            Add("deep3", "Car graveyard", "Reach the Car graveyard.", () => S("deepest") >= 18);
            Add("deep5", "Rock bottom", "Reach the bottom of the landfill.", () => S("deepest") >= 31);
            Add("streak", "On fire", "Burn 25 pieces in one streak.", () => S("streak") >= 25, () => P(S("streak"), 25));
            Add("gas", "Gas spike", "Set off a gas spike.", () => G.GasLeft > 0);
            Add("cat", "Cat person", "Pet Nonce.", () => G.Flags.Contains("petted"));
            Add("catfed", "Well fed", "Feed Nonce five times.", () => G.CatFed >= 5, () => P(G.CatFed, 5));
            Add("robot", "It's alive", "Rebuild VAL.", () => G.Flags.Contains("robot"));
            Add("drones", "Air force", "Own 8 drones.", () => G.Lv("drones") >= 8, () => P(G.Lv("drones"), 8));
            Add("ups", "Shopaholic", "Buy 50 upgrades.", () => G.Level.Values.Sum() >= 50, () => P(G.Level.Values.Sum(), 50));
            Add("wallet", "Not your keys...", "Unlock the wallet.", () => G.Finished);
            Add("speed", "Speedrun", "Unlock the wallet in under 6 hours.", () => G.Finished && G.PlayTime < 6 * 3600);
        }

        static bool pending;
        static float lastT;
        /// <summary>Ask for a check; it happens at most a few times a second.</summary>
        public static void Check() => pending = true;
        public static void Tick()
        {
            if (!pending || Time.unscaledTime - lastT < .25f) return;
            pending = false;
            lastT = Time.unscaledTime;
            Run();
        }
        public static void Run()
        {
            if (!G || G.InMenu) return;
            if (Ending.Playing) { pending = true; return; } // after the end card
            foreach (var a in All)
                if (!G.Ach.Contains(a.id) && a.done())
                {
                    G.Ach.Add(a.id);
                    Hud.I?.Achievement(a.title, a.desc);
                    Platform.Unlock(a.id);
                }
        }
    }

    /// <summary>Where a store's achievements would hook in. Nothing for now.</summary>
    public static class Platform
    {
        public static void Unlock(string id) { }
    }
}
