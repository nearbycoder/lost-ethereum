using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace LostEth
{
    /// <summary>The bow of the old steamer Genesis, sticking out of the pit wall at the bottom. Cut in to reach the captain's safe.</summary>
    public class Wreck : Usable
    {
        public Transform Hatch;
        bool Open => Game.I.Flags.Contains("wreck");
        public override string Prompt => Open ? "The Genesis: nothing left inside" : Game.I.Has("torch") ? "Hold [LMB] with the cutting torch to cut the hatch open"
                                                                                                  : "A welded hatch. You'd need a cutting torch";
        public override bool CanUse => false;
        public bool Cuttable => !Open && Game.I.Has("torch");
        public override void Use()
        {
            if (Open) return;
            Game.I.Flags.Add("wreck");
            Sfx.Play("safe_open", 1, transform.position);
            Fx.Shards(transform.position, Kind.Metal, 30);
            Cam.Shake(.4f);
            if (Hatch) Hatch.localRotation = Quaternion.Euler(0, 0, 80);
            Hud.I?.Toast("Inside the captain's safe: an old logbook. On the last page, one of your seed words.", "word");
            Game.I.Word(Game.WordFrom("wreck"));
            Game.I.Earn(Game.I.Windfall(2500, 50000), transform.position);
            Fx.Coins(transform.position, 60);
        }
        void Update()
        {
            if (Hatch && Game.I) Hatch.localRotation = Quaternion.Slerp(Hatch.localRotation, Quaternion.Euler(0, 0, Open ? 80 : 0), Time.deltaTime * 3);
        }
    }
}
