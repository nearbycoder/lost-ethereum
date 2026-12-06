using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace LostEth
{
    /// <summary>One node of the Scrap Exchange's tree.</summary>
    public class Up
    {
        public string id, tab, title, desc, icon, needs, stat, unit, gate;
        public int max = 1, needLevel = 1;
        public double cost;
        public float grow = 2;
        public Vector2 at;
        public Func<int, float> val;
        /// <summary>A switch the player can turn off after buying (gold vacuum, finds filter).</summary>
        public bool toggle;
        public bool OneTime => max == 1;
        public double Price(int level) => Math.Round(cost * Math.Pow(grow, level) / (cost >= 1000 ? 10 : 1)) * (cost >= 1000 ? 10 : 1);
        public string Fmt(float v) => unit == "%" ? Mathf.RoundToInt(v * 100) + "%"
                                    : unit == "x" ? "×" + v.ToString("0.00")
                                    : (Mathf.Abs(v - Mathf.Round(v)) < .01f ? v.ToString("0") : v.ToString("0.0")) + (unit ?? "");
    }

    /// <summary>Every upgrade, its price and what it does. The Exchange draws its tree from this list.</summary>
    public static class Upgrades
    {
        public static readonly List<Up> All = new List<Up>();
        static readonly Dictionary<string, Up> by = new Dictionary<string, Up>();
        public static Up Get(string id) => by.TryGetValue(id, out var u) ? u : null;
        public static readonly string[] Tabs = { "Player", "Tools", "Burner", "Automation", "Search" };
        public static readonly string[] TabIcons = { "player", "tools", "flame", "drone", "search" };

        static Up U(string tab, string id, string title, string desc, float x, float y, double cost, int max = 1, float grow = 2,
                    string needs = null, string stat = null, string unit = null, Func<int, float> val = null, string icon = null,
                    bool toggle = false, string gate = null, int needLevel = 1)
        {
            var u = new Up {
                tab = tab, id = id, title = title, desc = desc, at = new Vector2(x, y), cost = cost, max = max, grow = grow,
                needs = needs, stat = stat, unit = unit, val = val, icon = icon ?? id, toggle = toggle, gate = gate, needLevel = needLevel
            };
            All.Add(u);
            by[id] = u;
            return u;
        }

        static Upgrades()
        {
            // ---- Player ----------------------------------------------------------------------------
            const string P = "Player";
            U(P, "carry", "Carry strength", "Lift heavier pieces with your bare hands.", 1, 0, 30, 14, 1.42f, null, "Carry", " kg", l => 8 + l * 5);
            U(P, "backpack", "Backpack", "Stash what you hold with [F]. Double-tap [F] to tip it all out.", 1, 1, 40, 9, 1.75f, null, "Slots", "",
              l => l == 0 ? 0 : 4 + (l - 1) * 4);
            U(P, "walk", "Work boots", "Walk and run faster.", 1, 2, 60, 6, 1.7f, null, "Speed", " m/s", l => 4.3f + l * .4f);
            U(P, "lamp", "Head lamp", "Light deep down. Each level reaches further and shines brighter.", 2, 2, 150, 5, 2.2f, "walk", "Reach", " m",
              l => l == 0 ? 0 : 12 + l * 6);
            U(P, "throw", "Throwing arm", "Throw further. Pieces land in the Burner from across the deck.", 2, 0, 90, 6, 1.8f, "carry", "Throw", " m/s",
              l => 9 + l * 2.5f);
            U(P, "grapple", "Grappling hook", "Press [GRAPPLE] to fire it. It pulls you to wherever you aim.", 0, 2, 2500, 1, 2, "walk", null,
              null, null, "grapple");
            U(P, "reach", "Grapple reach", "The hook flies further.", -1, 2, 3000, 4, 2.1f, "grapple", "Reach", " m", l => 22 + l * 9);
            U(P, "springs", "Spring heels", "Jump higher, and climb out of holes.", 0, 3, 1800, 3, 2.5f, "grapple", "Jump", " m", l => 1.1f + l * .45f);
            U(P, "muscles", "Hydraulic arms", "Hands lift almost anything: car parts, anchors.", 2, 1, 150000, 1, 2, "carry", "Carry", " kg",
              l => l > 0 ? 400 : 0, needLevel: 8);
            U(P, "lift", "Pit lift", "A lift at the rim of the pit: stand on it and press [E] to ride up. Faster than the ladders.", 0, 1, 900, 1, 2, "walk", null, null,
              null, "lift");
            U(P, "jetpack", "Jetpack", "Hold [SPACE] in the air to fly. It never runs dry.", -1, 3, 6_000_000, 1, 2, "springs", null, null, null,
              gate: "layer3");

            // ---- Tools -----------------------------------------------------------------------------
            const string T = "Tools";
            U(T, "vacuum", "Scrap vacuum", "Hold [LMB] to suck light pieces into the tank. [RMB] blows them out in a stream.", 0, 0, 200);
            U(T, "tank", "Bigger tank", "The vacuum holds more before you have to empty it.", 1, -1, 150, 8, 1.75f, "vacuum", "Tank", " pieces",
              l => 12 + l * 9);
            U(T, "suction", "Suction power", "Sucks up heavier pieces.", 1, 0, 300, 6, 2.05f, "vacuum", "Lifts", " kg",
              l => new[] { 3f, 6, 10, 16, 24, 36, 50 }[l]);
            U(T, "turbo", "Turbo vacuum", "Monstrous suction: up to 400 kg, and it reaches further.", 2, 0, 600000, 1, 2, "suction", "Lifts", " kg",
              l => l > 0 ? 400 : 50, needLevel: 6);
            U(T, "nozzle", "Nozzle reach", "The vacuum pulls from further away.", 1, 1, 400, 5, 1.9f, "vacuum", "Reach", " m", l => 4.5f + l * .8f);
            U(T, "blow", "Blow-out speed", "Empty the tank faster.", 1, 2, 250, 8, 1.65f, "vacuum", "Pieces", "/s", l => 5 + l * 2.5f);
            U(T, "multi", "Multi-nozzle", "Blows several pieces out side by side.", 2, 2, 15000, 3, 3, "blow", "At once", "", l => 1 + l, needLevel: 3);
            U(T, "goldvac", "Gold vacuum", "The vacuum swallows golden pieces too. You can switch it off here.", 2, -1, 8000, 1, 2, "tank", null, null,
              null, toggle: true);
            U(T, "finds", "Finds filter", "Sticks, cat food and robot parts go straight into your backpack.", 2, 1, 5000, 1, 2, "nozzle", null, null,
              null, toggle: true);
            U(T, "magnet", "Magnet", "Hold [LMB] to pull metal, even from under the surface. Let go to fling it.", 0, 3, 12000);
            U(T, "magcap", "Magnet capacity", "Holds more pieces at once.", 1, 3, 9000, 8, 1.85f, "magnet", "Pieces", "", l => 6 + l * 4);
            U(T, "magstr", "Magnet strength", "Lifts heavier loads.", 1, 4, 11000, 6, 1.95f, "magnet", "Lifts", " kg", l => 120 + l * 90);
            U(T, "magrad", "Field radius", "Pulls from a wider circle.", 1, 2, 7000, 6, 1.8f, "magnet", "Radius", " m", l => 3 + l * .7f);
            U(T, "deep", "Deep field", "Pulls metal from further down in the pile.", 2, 3, 30000, 3, 3, "magcap", "Depth", " pieces", l => 2 + l * 2);
            U(T, "eddy", "Eddy coil", "Pulls aluminium, copper and brass too, and lifts 500 kg more.", 2, 4, 400000, 1, 2, "magstr", null, null, null,
              needLevel: 4);
            U(T, "torch", "Cutting torch", "Cuts open safes and the old wreck. Hold [LMB] on a seam.", 0, 5, 250000);
            U(T, "torchspd", "Hotter flame", "Cuts faster.", 1, 5, 180000, 3, 2.4f, "torch", "Speed", "x", l => 1 + l * .6f);
            U(T, "blackhole", "Black hole", "Throw a tiny singularity. It eats a sphere of the heap and coughs it all into the Burner.", 0, 6,
              1_200_000, 1, 2, null, null, null, null, gate: "layer1");
            U(T, "bhsize", "Event horizon", "Bigger black holes, and each level breaks into one more layer.", 1, 6, 5_000_000, 3, 10f, "blackhole", "Radius", " m", l => 4 + l * 1.5f);
            U(T, "merge", "The Merge", "Call down a beam that merges a whole crater into the Burner. [RMB] with the black hole.", 0, 7, 400_000_000, 1, 2,
              "blackhole", gate: "harbour");

            // ---- Burner ----------------------------------------------------------------------------
            const string B = "Burner";
            U(B, "eff", "Hotter burn", "Every burned piece pays more.", 1, 0, 60, 16, 1.62f, null, "Yield", "x", l => 1 + l * .2f + l * l * .015f);
            U(B, "mouth", "Wide mouth", "A bigger opening: easier to hit from a distance.", 1, 1, 180, 4, 2.2f, null, "Width", " m",
              l => 1.4f + l * .35f);
            U(B, "streak", "Burn streak", "Pieces burned in quick succession build a bonus.", 2, 0, 1200, 5, 2.6f, "eff", "Max bonus", "%",
              l => .1f + l * .1f, needLevel: 3);
            U(B, "gas", "Gas spike", "Gas cans and propane tanks set off a fireball: double pay for a few seconds.", 2, 1, 2500, 3, 2.5f, "mouth",
              "Spike", " s", l => 4 + l * 3);
            U(B, "hopper", "Auto-hopper", "The Burner pulls in pieces that land near it.", 1, 2, 2500, 5, 2.1f, "mouth", "Radius", " m",
              l => l == 0 ? 0 : 1.5f + l * .9f);
            U(B, "radio", "Deck radio", "Music while you work. Cassettes from the heap add songs.", 0, 1, 500);

            // ---- Automation ------------------------------------------------------------------------
            const string A = "Automation";
            U(A, "drones", "Collector drones", "Drones fly to where you dig and carry scrap to the Burner.", 0, 0, 3000, 8, 1.9f, null, "Drones", "",
              l => l);
            U(A, "dspeed", "Drone motors", "Drones fly faster.", 1, -1, 6000, 4, 2.2f, "drones", "Speed", " m/s", l => 7 + l * 2.5f);
            U(A, "dcap", "Drone baskets", "Drones carry more at once.", 1, 0, 8000, 4, 2.3f, "drones", "Carry", " pieces", l => 3 + l * 3);
            U(A, "dorder", "Drone orders", "Send the drones to a layer of your choice from the drone pad.", 1, 1, 25000, 1, 2, "drones", null, null,
              null, needLevel: 2);
            U(A, "miner", "Scrap miner", "A machine you drop in the pit. It digs on its own and the drones bring its cubes home.", 0, 2, 15000, 10,
              1.6f, null, "Miners", "", l => l);
            U(A, "mspeed", "Miner drills", "Miners dig faster.", 1, 2, 12000, 4, 2.2f, "miner", "Speed", "x", l => 1 + l * .5f);
            U(A, "crack", "Crate cracker", "Crates and safes near you open themselves.", 0, 3, 1_500_000, 1, 2, "miner", null, null, null,
              needLevel: 3);
            U(A, "valscan", "VAL: reader", "VAL reads sticks at the terminal for you, and tells you when it finds something.", 0, 4, 20000, 1, 2,
              gate: "robot");
            U(A, "valfetch", "VAL: fetch", "VAL roams the heap and brings back sticks and crates.", 1, 4, 60000, 1, 2, "valscan");

            // ---- Search ----------------------------------------------------------------------------
            const string S = "Search";
            U(S, "pulse", "X-ray pulse", "Press [Q]: crates, sticks and gold glow through the heap.", 0, 0, 4000, 1, 2, null, null, null, null);
            U(S, "prange", "Pulse range", "The pulse reaches further.", 1, 0, 6000, 5, 2, "pulse", "Radius", " m", l => 10 + l * 6);
            U(S, "slots", "Multi-reader", "More slots in the stick reader.", 0, 1, 2000, 3, 3, null, "Slots", "", l => 1 + l);
            U(S, "readspd", "Fast reader", "Sticks read faster.", 1, 1, 1500, 5, 2, "slots", "Read time", " s", l => 5 - l * .8f);
            U(S, "luck", "Stick sense", "More sticks turn up in the heap.", 1, 2, 5000, 5, 2.3f, "pulse", "Sticks", "x", l => 1 + l * .35f);
            U(S, "crypt", "Code breaker", "Encrypted sticks pay more.", 0, 2, 25000, 3, 3, "slots", "Payout", "x", l => 1 + l * .75f);

            // ---- Factory ---------------------------------------------------------------------------
            const string F = "Factory";
            U(F, "factory", "Deck permit", "Opens build mode with [B]: put down cranes, belts and machines on the deck.", 0, 0, 15000);
            U(F, "sections", "Deck sections", "Opens the next part of the deck for building.", 1, 0, 9000, 8, 1.55f, "factory", "Sections", "",
              l => 1 + l);
            U(F, "cranes", "Crane licence", "One more crane may stand on the deck.", 1, -1, 8000, 4, 2.4f, "factory", "Cranes", "", l => 1 + l);
            U(F, "cranespd", "Crane winch", "Cranes fetch faster.", 2, -1, 6000, 5, 1.7f, "cranes", "Loads", "/min", l => 8 + l * 2);
            U(F, "belts", "Fast belts", "Belts run faster.", 1, 1, 5000, 4, 1.8f, "factory", "Belt", " m/s", l => 1.5f + l * .35f);
            U(F, "smelter", "Smelter", "Build menu: melts metal shavings into ingots.", 2, 0, 12000, 1, 2, "factory");
            U(F, "press", "Melt press", "Build menu: presses plastic flakes into plates.", 2, 1, 10000, 1, 2, "factory");
            U(F, "mill", "Rolling mill", "Build menu: rolls ingots into sheet metal.", 3, 0, 30000, 1, 2, "smelter");
            U(F, "extruder", "Extruder", "Build menu: draws filament from plastic plates.", 3, 1, 25000, 1, 2, "press");
            U(F, "printer", "3D printer", "Build menu: prints ducks, rockets and robot parts from filament.", 4, 1, 45000, 1, 2, "extruder");
            U(F, "designs", "Print designs", "More things to print, each worth more.", 5, 1, 50000, 2, 2.5f, "printer", "Designs", "", l => 2 + l);
            U(F, "assembler", "Assembler", "Build menu: joins ingots and printed parts into robot bodies and heads.", 4, 0, 90000, 1, 2, "printer");
            U(F, "devices", "Device plant", "Build menu: builds excavators, arcade cabinets and GPUs from three parts.", 5, 0, 220000, 1, 2,
              "assembler");
            U(F, "forge", "Tool forge", "Build menu: forges legendary tools out of factory goods.", 4, -1, 20000, 1, 2, "smelter");
        }

        public static IEnumerable<Up> InTab(string tab) => All.Where(u => u.tab == tab);
    }
}
