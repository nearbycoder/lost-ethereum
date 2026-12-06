using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace LostEth
{
    /// <summary>What comes out of crates and safes, and the special finds that are guaranteed along the way.</summary>
    public static class Finds
    {
        static readonly string[] Parts = { "RobotHead", "RobotCore", "RobotArm", "RobotTread" };
        public static void Open(Piece box)
        {
            var at = box.transform.position + Vector3.up * .4f;
            int layer = Mathf.Max(box.layer, Heap.Layer(at.y));
            if (Tools.I.Held == box) Tools.I.Drop(true);
            Loose.I.Release(box);
            Open(box.def, layer, at, false);
        }

        /// <summary>
        /// Crates and safes that black holes and miners come across are cracked where they are: the loot goes to the tray
        /// or straight to the Burner, so the deck doesn't fill up with boxes. Safes need a key; without one this says no.
        /// </summary>
        public static bool Crack(PieceDef box, int layer, Vector3 at)
        {
            if (box.Has(Tag.Safe))
            {
                if (Game.I.Keys <= 0) return false;
                Game.I.Keys--;
            }
            Open(box, layer, at, true);
            return true;
        }

        static void Open(PieceDef box, int layer, Vector3 at, bool remote)
        {
            bool safe = box.Has(Tag.Safe);
            int n = (int)Stats.Get(safe ? "safes" : "crates");
            Stats.Add(safe ? "safes" : "crates");
            if (!remote)
            {
                Fx.Burst(at, safe ? 30 : 18);
                Fx.Shards(at, safe ? Kind.Metal : Kind.Wood, 14);
                Sfx.Play(safe ? "safe_open" : "crate_open", .9f, at);
                Cam.Shake(.2f);
            }
            var loot = new List<string>();
            // the story finds come first, so nobody is left waiting on bad luck
            if (!safe && n == 0) loot.Add("UsbStick1");
            int parts = Robot.PartsFound;
            if (!safe && n >= 1 && parts < 4 && (n % 2 == 1 || layer >= 2))
            {
                loot.Add(Parts[parts]);
                Stats.Add("parts");
            }
            if (safe && n == 0)
            {
                Game.I.Word(Game.WordFrom("safe"));
                Hud.I?.Toast("Inside the safe: a scrap of paper with one of your seed words!", "word");
            }
            if (!safe && layer >= 2 && !Game.I.Flags.Contains("crateword"))
            {
                Game.I.Flags.Add("crateword");
                Game.I.Word(Game.WordFrom("crate"));
                Hud.I?.Toast("Taped inside the lid: one of your seed words!", "word");
            }
            // then a scatter of good things, better the deeper the crate was
            float scale = Mathf.Pow(3.2f, layer) * (safe ? 6 : 1);
            int coins = Random.Range(2, 5) + (safe ? 4 : 0);
            double cash = 60 * scale * Random.Range(.8f, 1.4f) * Game.I.Bonus;
            if (Random.value < .45f || safe) loot.Add(Random.value < .5f ? "UsbStick0" : "UsbStick2");
            if (Random.value < .3f) loot.Add("CatFood");
            if (Random.value < .25f + (safe ? .5f : 0))
            {
                Game.I.Keys++;
                if (!remote) Hud.I?.Toast("Found a key. It opens a safe.", "key");
            }
            if (layer >= 1 && Random.value < .3f) loot.Add("Gpu");
            if (layer >= 4 && Random.value < .4f) loot.Add("TreasureCoins");
            foreach (var l in loot)
            {
                var d = Defs.Get(l);
                if (remote)
                {
                    if (Game.I.ToTray(d)) continue;
                    if (!d.Keep)
                    {
                        Burner.I.Pay(d, false, at, false, true);
                        continue;
                    }
                }
                var p = Loose.I.Spawn(d, false, at + Random.insideUnitSphere * .3f, Random.rotation);
                p.rb.linearVelocity = Vector3.up * Random.Range(4, 6.5f) + Random.insideUnitSphere * 1.8f;
            }
            Game.I.Earn(cash, remote ? (Vector3?)null : at, "crate");
            if (remote)
            {
                // say so the first time, and whenever something that matters comes out
                bool news = Game.I.Flags.Add("cracked_box") || loot.Any(l => l == "UsbStick1" || Defs.Get(l).Has(Tag.Part));
                if (news && loot.Count > 0 && Hud.I) Hud.I.Toast($"A {(safe ? "safe" : "crate")} cracked open: {string.Join(", ", loot.Select(l => Defs.Get(l).title.ToLowerInvariant()))} → the tray", safe ? "lock" : "crate");
            }
            else Fx.Coins(at, coins * 4);
            Tips.Did("crate");
            Achievements.Check();
        }
    }
}
