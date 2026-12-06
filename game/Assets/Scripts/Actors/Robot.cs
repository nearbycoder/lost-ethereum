using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace LostEth
{
    /// <summary>
    /// VAL, a robot someone threw away in pieces. Crates give up its four parts; bring each one to the workbench in the shed.
    /// Rebuilt, it reads its memory (a seed word), and can be taught to run the stick reader and fetch finds.
    /// </summary>
    public class Robot : Usable
    {
        public static Robot I;
        public static int PartsFound => (int)Stats.Get("parts");
        static readonly string[] Order = { "RobotTread", "RobotCore", "RobotArm", "RobotHead" };
        public Transform[] Parts = new Transform[4];
        public Transform Bot;
        public Transform Eye;
        float fetchT = 40, readT, bob;
        Vector3 roam;

        void Awake() => I = this;
        static bool Has(string p) => Game.I.Flags.Contains("val_" + p);
        public static int Installed => Order.Count(Has);
        public static bool Built => Game.I.Flags.Contains("robot");

        public override string Prompt
        {
            get {
                if (Built) return Game.I.Has("valscan") ? "VAL is working. Beep boop." : "VAL: buy its skills on the Automation page";
                var h = Tools.I ? Tools.I.Held : null;
                if (h && h.def.Has(Tag.Part)) return $"[E] Fit the {h.def.title.ToLowerInvariant()}";
                int inPack = Game.I.CountFinds(d => d != null && d.Has(Tag.Part));
                if (inPack > 0) return "[E] Fit robot parts from your backpack and the tray";
                return $"Workbench: a robot, {Installed}/4 parts fitted";
            }
        }
        public override bool CanUse => !Built;
        public override void Use()
        {
            var h = Tools.I.Held;
            bool any = false;
            if (h && h.def.Has(Tag.Part))
            {
                Tools.I.Drop(false);
                Fit(h.def.name);
                Loose.I.Release(h);
                any = true;
            }
            for (var d = Game.I.TakeFind(x => x != null && x.Has(Tag.Part)); d != null; d = Game.I.TakeFind(x => x != null && x.Has(Tag.Part)))
            {
                Fit(d.name);
                any = true;
            }
            if (!any)
            {
                Hud.I?.Toast("Robot parts come out of locked crates. Bring them here.", "gear");
                return;
            }
            Game.I.Poke();
            if (Installed == 4 && !Built) Wake();
        }
        void Fit(string part)
        {
            if (Has(part)) return;
            Game.I.Flags.Add("val_" + part);
            Sfx.Play("clank", .8f, transform.position);
            Sfx.Play("drill", .6f, transform.position);
            Fx.Sparks(transform.position + Vector3.up);
            Hud.I?.Toast($"Fitted. {Installed}/4 parts.", "gear");
        }
        void Wake()
        {
            Game.I.Flags.Add("robot");
            Sfx.Play("robot_boot", 1, transform.position);
            Fx.Burst(transform.position + Vector3.up, 30);
            Hud.I?.Toast("VAL boots up: \"MEMORY FRAGMENT RECOVERED.\" It recites one of your seed words!", "gear");
            Game.I.Word(Game.WordFrom("robot"));
            Achievements.Check();
        }

        void Update()
        {
            if (!Game.I || Game.I.InMenu) return;
            for (int i = 0; i < 4; i++)
                if (Parts[i])
                    Parts[i].gameObject.SetActive(Has(Order[i]));
            if (!Built || !Bot) return;
            bob += Time.deltaTime;
            if (Eye) Eye.localScale = Vector3.one * (1 + Mathf.Sin(bob * 3) * .1f);
            // VAL potters about the deck near the reader
            if (Terminal.I)
            {
                if ((roam - Bot.position).sqrMagnitude < .3f || roam == Vector3.zero)
                    roam = Terminal.I.transform.position + Terminal.I.transform.forward * 2 + new Vector3(Random.Range(-3f, 3f), 0, Random.Range(-1f, 1f));
                var to = roam - Bot.position;
                to.y = 0;
                if (to.sqrMagnitude > .01f)
                {
                    Bot.rotation = Quaternion.Slerp(Bot.rotation, Quaternion.LookRotation(to), Time.deltaTime * 3);
                    Bot.position += to.normalized * Time.deltaTime * 1.2f;
                }
            }
            // reading: VAL plugs sticks from your backpack in for you
            if (Game.I.Has("valscan") && Terminal.I)
            {
                readT -= Time.deltaTime;
                if (readT < 0)
                {
                    readT = 2;
                    while (Terminal.I.Slots.Count < Mathf.Min(4, (int)Game.I.Val("slots")))
                    {
                        var d = Game.I.TakeFind(x => x != null && x.Has(Tag.Stick) && !x.Has(Tag.Wallet));
                        if (d == null) break;
                        Terminal.I.Insert(d.name);
                        Game.I.Poke();
                    }
                }
            }
            // fetching: VAL rummages in the heap and comes back with a find now and then
            if (Game.I.Has("valfetch"))
            {
                fetchT -= Time.deltaTime;
                if (fetchT < 0)
                {
                    fetchT = Random.Range(50f, 90f);
                    var d = Defs.Get(Random.value < .7f ? "UsbStick" + Random.Range(0, 3) : Random.value < .5f ? "CatFood" : "LockedCrate");
                    var p = Loose.I.Spawn(d, false, Bot.position + Vector3.up * 1.2f + Bot.forward * .6f, Random.rotation);
                    p.rb.linearVelocity = Bot.forward * 2 + Vector3.up * 2;
                    Sfx.Play("robot_beep", .7f, Bot.position);
                    Hud.I?.Toast($"VAL found a {d.title.ToLowerInvariant()} and left it by the reader.", "gear");
                }
            }
        }

        public static string Save() => null;
        public static void Load(string s) { }
    }
}
