using System.Collections.Generic;
using UnityEngine;

namespace LostEth
{
    public enum Kind : byte { Metal, Plastic, Paper, Wood, Rubber, Glass, Cloth, Other }

    [System.Flags]
    public enum Tag : ushort
    {
        None = 0,
        Stick = 1,       // a USB stick: read it, don't burn it
        Wallet = 2,      // THE stick
        Part = 4,        // a robot part
        CatFood = 8,
        Crate = 16,
        Safe = 32,
        Trophy = 64,
        Shelter = 128,   // a part for the cat's house
        Gas = 256,       // fireball in the Burner
        Keepsake = Stick | Wallet | Part | CatFood | Crate | Safe | Trophy | Shelter,
    }

    /// <summary>One kind of scrap. Every piece in the landfill is one of these.</summary>
    public class PieceDef
    {
        public int id;
        public string name, mesh, title;
        public float kg, value, thick;
        public Kind kind;
        public Tag tags;
        /// <summary>How common it is in each of the five layers.</summary>
        public float[] w = new float[5];
        public bool Magnetic => kind == Kind.Metal && !nonFerrous;
        public bool nonFerrous;
        public bool Keep => (tags & Tag.Keepsake) != 0;
        public bool Has(Tag t) => (tags & t) != 0;
        public Mesh Mesh, MeshMid, MeshFar;
        /// <summary>The mesh for a band of detail: 0 full, 1 half, 2 a fifth.</summary>
        public Mesh Lod(int band) => band == 0 ? Mesh : band == 1 ? MeshMid : MeshFar;
        public Bounds Box;
    }

    /// <summary>Everything that can lie in the heap, how heavy it is, what it pays, and where it is found.</summary>
    public static class Defs
    {
        public static readonly List<PieceDef> All = new List<PieceDef>();
        static readonly Dictionary<string, PieceDef> byName = new Dictionary<string, PieceDef>();
        public static PieceDef Get(string n) => byName.TryGetValue(n, out var d) ? d : null;

        public const int Layers = 5;
        /// <summary>Depth below the original surface where each layer starts.</summary>
        public static readonly float[] LayerTop = { 0, 5, 11, 18, 25 };
        public const float Floor = 32;
        public static readonly string[] LayerName = { "Household", "Bulky", "Heavy metal", "Car graveyard", "Old harbour" };
        public static readonly Color[] LayerTint = {
            new Color(.62f, .55f, .46f), new Color(.52f, .5f, .5f), new Color(.45f, .47f, .52f), new Color(.5f, .42f, .38f), new Color(.36f, .38f, .42f)
        };
        public static int LayerAt(float depth)
        {
            for (int i = Layers - 1; i > 0; i--)
                if (depth >= LayerTop[i]) return i;
            return 0;
        }

        static PieceDef D(string name, string title, Kind k, float kg, float value, float thick, float l1, float l2 = 0, float l3 = 0,
                          float l4 = 0, float l5 = 0, Tag tags = Tag.None, string mesh = null, bool nonFerrous = false)
        {
            var d = new PieceDef {
                id = All.Count, name = name, title = title, kind = k, kg = kg, value = value, thick = thick, tags = tags,
                mesh = mesh ?? name, nonFerrous = nonFerrous, w = new[] { l1, l2, l3, l4, l5 }
            };
            All.Add(d);
            byName[name] = d;
            return d;
        }

        static Defs()
        {
            //   name             title                kind        kg    value  thick  L1   L2   L3   L4   L5
            D("TinCan", "Tin can", Kind.Metal, 1, 2.2f, .05f, 10, 4, 2, 1);
            D("SodaCan", "Crushed soda can", Kind.Metal, .4f, 1.4f, .03f, 9, 3, 1, 1, nonFerrous: true);
            D("CardboardBox", "Cardboard box", Kind.Paper, 3, 3, .2f, 10, 4);
            D("NewspaperStack", "Newspaper stack", Kind.Paper, 6, 3.6f, .14f, 7, 3);
            D("PlasticBottle", "Plastic bottle", Kind.Plastic, .5f, 1.6f, .05f, 9, 3, 1);
            D("MilkJug", "Milk jug", Kind.Plastic, 1, 2, .1f, 6, 2);
            D("PizzaBox", "Pizza box", Kind.Paper, 1, 1.8f, .04f, 7, 2);
            D("Sneaker", "Odd sneaker", Kind.Rubber, 1, 2.4f, .07f, 6, 3, 1);
            D("CookingPot", "Cooking pot", Kind.Metal, 3, 5, .1f, 4, 3, 1);
            D("ZincBucket", "Zinc bucket", Kind.Metal, 3, 4.6f, .14f, 4, 3, 1);
            D("Toaster", "Toaster", Kind.Metal, 4, 6, .1f, 4, 4, 2);
            D("DeskLamp", "Desk lamp", Kind.Metal, 3, 5, .08f, 3, 3, 1);
            D("Keyboard", "Keyboard", Kind.Plastic, 2, 4, .04f, 4, 3, 1);
            D("RubberDuck", "Rubber duck", Kind.Plastic, .4f, 6, .07f, 2, 1, .5f, .5f, .5f);
            D("TrashBag", "Bin bag", Kind.Plastic, 5, 3.2f, .2f, 9, 3);
            D("PaintCan", "Paint tin", Kind.Metal, 4, 5, .1f, 4, 3, 1);
            D("FlowerPot", "Flower pot", Kind.Other, 3, 3.4f, .1f, 4, 2, 1);
            D("VhsTape", "VHS tape", Kind.Plastic, .3f, 2.8f, .03f, 4, 2, 1);
            D("Kettle", "Kettle", Kind.Metal, 2, 4.4f, .1f, 4, 3, 1);
            D("TeddyBear", "Teddy bear", Kind.Cloth, 1, 4, .1f, 3, 1, .5f);
            D("GasCan", "Gas can", Kind.Metal, 6, 9, .14f, 2, 2, 1.5f, 1, tags: Tag.Gas);
            D("Tire", "Tyre", Kind.Rubber, 12, 14, .3f, 1, 8, 4, 3, 1);
            D("Microwave", "Microwave", Kind.Metal, 15, 18, .3f, .5f, 6, 4, 2);
            D("WoodCrate", "Wooden crate", Kind.Wood, 15, 12, .4f, .5f, 6, 3, 1, 1);
            D("TrafficCone", "Traffic cone", Kind.Plastic, 3, 6, .2f, 1, 5, 2);
            D("OfficeChair", "Office chair", Kind.Other, 14, 16, .4f, .2f, 5, 3, 1);
            D("PcTower", "PC tower", Kind.Metal, 12, 22, .3f, .3f, 5, 4, 2);
            D("CrtTv", "CRT telly", Kind.Glass, 25, 26, .4f, .2f, 5, 3, 1);
            D("Radiator", "Radiator", Kind.Metal, 30, 30, .3f, 0, 4, 4, 2);
            D("OilDrum", "Oil drum", Kind.Metal, 40, 34, .5f, 0, 4, 4, 3, 1);
            D("Suitcase", "Suitcase", Kind.Cloth, 8, 14, .2f, .3f, 4, 2, 1, 1);
            D("Guitar", "Guitar", Kind.Wood, 4, 18, .1f, .2f, 2, 1, .5f);
            D("BicycleWheel", "Bike wheel", Kind.Metal, 3, 10, .05f, .2f, 4, 2, 1);
            D("PropaneTank", "Propane tank", Kind.Metal, 18, 24, .35f, 0, 3, 3, 1, tags: Tag.Gas);
            D("WashingMachine", "Washing machine", Kind.Metal, 70, 60, .7f, 0, .5f, 6, 3, 1);
            D("Fridge", "Fridge", Kind.Metal, 90, 74, .7f, 0, .2f, 5, 3, 1);
            D("EngineBlock", "Engine block", Kind.Metal, 150, 120, .45f, 0, 0, 4, 6, 2);
            D("MiningRig", "Retired mining rig", Kind.Metal, 40, 140, .5f, 0, .1f, 3, 3, 1);
            D("Gpu", "Retired GPU", Kind.Metal, 2, 46, .05f, .2f, 1, 4, 3, 1);
            D("CarDoor", "Car door", Kind.Metal, 25, 38, .12f, 0, .5f, 2, 8, 2);
            D("ServerRack", "Server rack", Kind.Metal, 120, 130, .6f, 0, 0, 2, 4, 1);
            D("VendingMachine", "Vending machine", Kind.Metal, 250, 210, .9f, 0, 0, .5f, 4, 1);
            D("Anvil", "Anvil", Kind.Metal, 100, 90, .3f, 0, 0, 1, 2, 2);
            D("ManholeCover", "Manhole cover", Kind.Metal, 60, 55, .05f, 0, .2f, 2, 3, 2);
            D("SteelBeam", "Steel beam", Kind.Metal, 200, 160, .33f, 0, 0, 1, 4, 3);
            D("Anchor", "Old anchor", Kind.Metal, 300, 300, .4f, 0, 0, 0, .3f, 6);
            D("ShipWheel", "Ship's wheel", Kind.Wood, 30, 120, .1f, 0, 0, 0, .2f, 5);
            D("Barrel", "Rum barrel", Kind.Wood, 45, 90, .6f, 0, 0, 0, .5f, 7);
            D("MessageBottle", "Message in a bottle", Kind.Glass, 1, 60, .1f, 0, 0, 0, .1f, 3);
            D("Cannon", "Ship's cannon", Kind.Metal, 400, 420, .4f, 0, 0, 0, .1f, 4, nonFerrous: true);
            D("TreasureCoins", "Old coins", Kind.Metal, 2, 160, .03f, 0, 0, .1f, .2f, 3, nonFerrous: true);
            // things to keep
            D("UsbStick0", "USB stick", Kind.Plastic, .1f, 0, .02f, .25f, .25f, .25f, .25f, .3f, Tag.Stick);
            D("UsbStick1", "USB stick", Kind.Plastic, .1f, 0, .02f, .22f, .22f, .22f, .22f, .3f, Tag.Stick);
            D("UsbStick2", "USB stick", Kind.Plastic, .1f, 0, .02f, .22f, .22f, .22f, .22f, .3f, Tag.Stick);
            D("HardWallet", "Hardware wallet", Kind.Metal, .2f, 0, .02f, 0, 0, 0, 0, 0, Tag.Stick | Tag.Wallet);
            D("CatFood", "Cat food", Kind.Metal, .4f, 1, .03f, .3f, .3f, .2f, .1f, .1f, Tag.CatFood);
            D("RobotHead", "Robot head", Kind.Metal, 4, 0, .1f, 0, 0, 0, 0, 0, Tag.Part);
            D("RobotArm", "Robot arm", Kind.Metal, 3, 0, .1f, 0, 0, 0, 0, 0, Tag.Part);
            D("RobotTread", "Robot tread", Kind.Rubber, 5, 0, .1f, 0, 0, 0, 0, 0, Tag.Part);
            D("RobotCore", "Robot core", Kind.Metal, 6, 0, .1f, 0, 0, 0, 0, 0, Tag.Part);
            D("LockedCrate", "Locked crate", Kind.Wood, 40, 0, .7f, 0, .12f, .12f, .12f, .15f, Tag.Crate);
            D("Safe", "Safe", Kind.Metal, 160, 0, .8f, 0, 0, .1f, .12f, .15f, Tag.Safe);
        }

        // ---- the heap's recipe ------------------------------------------------------------------
        static float[][] cum;
        static float[] tot;
        static void Prep()
        {
            cum = new float[Layers][];
            tot = new float[Layers];
            for (int l = 0; l < Layers; l++)
            {
                cum[l] = new float[All.Count];
                float s = 0;
                for (int i = 0; i < All.Count; i++)
                {
                    s += All[i].w[l];
                    cum[l][i] = s;
                }
                tot[l] = s;
            }
        }
        /// <summary>Which piece lies at this depth, given a random number in [0,1).</summary>
        public static PieceDef Pick(int layer, float r)
        {
            if (cum == null) Prep();
            var c = cum[layer];
            float t = r * tot[layer];
            int lo = 0, hi = c.Length - 1;
            while (lo < hi)
            {
                int m = (lo + hi) >> 1;
                if (c[m] > t) hi = m;
                else lo = m + 1;
            }
            return All[lo];
        }
        /// <summary>Average height a piece takes up in a column, used to count what is left.</summary>
        public static float MeanThick(int layer)
        {
            if (cum == null) Prep();
            float s = 0;
            foreach (var d in All) s += d.w[layer] * d.thick;
            return s / tot[layer];
        }
        /// <summary>What an ordinary piece from this layer burns for, before upgrades.</summary>
        public static float MeanValue(int layer)
        {
            if (cum == null) Prep();
            float s = 0;
            foreach (var d in All) s += d.w[layer] * d.value;
            return s / tot[layer];
        }
        public static readonly string[] KindName = { "Metal", "Plastic", "Paper", "Wood", "Rubber", "Glass", "Cloth", "Other" };
    }
}
