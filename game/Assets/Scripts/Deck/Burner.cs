using System.Collections.Generic;
using UnityEngine;

namespace LostEth
{
    /// <summary>
    /// The old boiler at the edge of the deck. Everything thrown into its mouth burns and pays. Pieces in quick succession
    /// build a streak; gas cans set off a fireball that doubles pay for a while. Keepsakes are spat back out.
    /// </summary>
    public class Burner : MonoBehaviour
    {
        public static Burner I;
        public Transform Hatch, Mouth;
        public BoxCollider Throat;
        public Light Glow;
        public float Streak, StreakT;
        float heat, hatchKick, smokeT, hopT, lickT;
        readonly List<Piece> near = new List<Piece>();
        int burnedThisSecond;
        float secondT;
        public static float Yield => Game.I ? Game.I.Val("eff") * Game.I.Bonus : 1;
        public float StreakBonus => Game.I.Has("streak") ? Mathf.Min(Streak * .02f, Game.I.Val("streak")) : 0;
        public float StreakMax => Game.I.Has("streak") ? Game.I.Val("streak") : 0;

        void Awake() => I = this;

        void OnTriggerEnter(Collider c) => Take(c);
        void OnTriggerStay(Collider c) => Take(c);
        void Take(Collider c)
        {
            var p = c.GetComponent<Piece>();
            if (!p || !p.gameObject.activeSelf) return;
            if (p.owner != null && p.owner != Tools.I) return;
            if (Tools.I && Tools.I.Held == p) Tools.I.Drop(false);
            Burn(p);
        }

        public void Burn(Piece p)
        {
            var d = p.def;
            var at = Mouth.position;
            if (d.Keep && Game.I.ToTray(d, p.gold))
            {
                // small finds drop down a chute into the tray by the Stick Reader
                Sfx.Play("stash", .6f, at);
                Fx.Puff(at, 4);
                Hud.I?.Toast($"{d.title} → the tray by the Stick Reader", d.Has(Tag.Stick) ? "stick" : null);
                Loose.I.Release(p);
                return;
            }
            if (d.Keep)
            {
                // never burn anything that matters: spit it back out onto the deck
                p.rb.linearVelocity = Mouth.forward * 5 + Vector3.up * 4;
                p.transform.position = at + Mouth.forward * .9f;
                Sfx.Play("spit", .7f, at);
                Fx.Puff(at, 8);
                hatchKick = 1;
                Hud.I?.Toast(d.Has(Tag.Stick) ? "Not the stick! Read it at the Stick Reader." :
                             d.Has(Tag.Crate) || d.Has(Tag.Safe) ? $"The Burner coughs the {d.title.ToLowerInvariant()} back up. Open it first." :
                             $"The Burner spits out the {d.title.ToLowerInvariant()}. That's worth keeping.", d.Has(Tag.Stick) ? "stick" : null);
                return;
            }
            Pay(d, p.gold, at, p.thrownAt > Time.time - 4);
            Loose.I.Release(p);
        }

        /// <summary>Burn something that never existed as a loose piece (drone loads, black holes).</summary>
        public double Pay(PieceDef d, bool gold, Vector3 at, bool thrown, bool quiet = false, float share = 1)
        {
            // black holes pay a share and leave the streak alone; it's for throwing things in by hand
            if (share >= 1)
            {
                if (Time.time - StreakT < 2.2f) Streak += 1;
                else Streak = 1;
                StreakT = Time.time;
            }
            double v = d.value * (gold ? 40 : 1) * Yield * (1 + StreakBonus) * share;
            Game.I.Earn(v, quiet ? (Vector3?)null : at, "burn");
            Game.I.Burned(v);
            Stats.Add("burned");
            Stats.Add("burned_kg", d.kg);
            Stats.Max("streak", Streak);
            if (gold) Stats.Add("gold");
            heat = Mathf.Min(1.5f, heat + .25f + d.kg * .01f);
            hatchKick = Mathf.Max(hatchKick, .35f + Mathf.Min(d.kg * .01f, .65f));
            burnedThisSecond++;
            if (!quiet || Random.value < .15f)
            {
                Sfx.Play(gold ? "burn_gold" : "burn", Mathf.Clamp(.35f + d.kg * .01f, .35f, .9f), at, Random.Range(.9f, 1.1f) + Mathf.Min(Streak, 40) * .006f);
                Fx.Burn(at, gold ? 30 : 10 + (int)Mathf.Min(d.kg, 30), gold);
            }
            if (d.Has(Tag.Gas) && Game.I.Has("gas"))
            {
                bool was = Game.I.GasOn;
                Game.I.Gas();
                if (!was || !quiet)
                {
                    Fx.Fireball(at);
                    Sfx.Play("whoomp", quiet ? .5f : 1, at);
                }
                if (!was) Hud.I?.Toast($"GAS SPIKE! Double pay for {Game.I.Val("gas"):0} seconds.", "flame");
                if (!quiet)
                {
                    Cam.Shake(.5f);
                    In.Buzz(.6f, .4f, .3f);
                }
            }
            if (thrown) Tips.Did("burn");
            Achievements.Check();
            return v;
        }

        void Update()
        {
            heat = Mathf.MoveTowards(heat, 0, Time.deltaTime * .5f);
            hatchKick = Mathf.MoveTowards(hatchKick, 0, Time.deltaTime * 3);
            if (Hatch) Hatch.localRotation = Quaternion.Euler(-hatchKick * 35 - Mathf.Sin(Time.time * 30) * hatchKick * 6, 0, 0);
            if (Glow) Glow.intensity = 2.5f + heat * 6 + Mathf.PerlinNoise(Time.time * 3, 0) * 1.5f;
            if (Time.time - StreakT > 2.2f) Streak = 0;
            Sfx.Loop("fire", .18f + heat * .25f, .9f + heat * .2f);
            lickT -= Time.deltaTime;
            if (lickT < 0 && Mouth)
            {
                lickT = .09f / (1 + heat);
                Fx.Lick(Mouth.position - transform.forward * .75f + Vector3.down * .45f, heat);
            }
            smokeT -= Time.deltaTime;
            if (smokeT < 0)
            {
                smokeT = .25f / (1 + heat * 2);
                Fx.Smoke(transform.TransformPoint(0, 6.9f, -.9f), heat);
            }
            if (Throat)
            {
                float w = Game.I ? Game.I.Val("mouth") : 1.4f;
                Throat.size = new Vector3(w, 1.3f + (w - 1.4f) * .4f, 1.6f);
            }
            // the auto-hopper sweeps up anything that lands close by
            if (Game.I && Game.I.Has("hopper"))
            {
                hopT -= Time.deltaTime;
                if (hopT < 0)
                {
                    hopT = .25f;
                    float r = Game.I.Val("hopper");
                    Loose.I.Near(Mouth.position + Mouth.forward * (r * .6f) + Vector3.down * 1.4f, r, near);
                    foreach (var p in near)
                        if (!p.def.Keep && p.rb.linearVelocity.sqrMagnitude < 4)
                        {
                            p.rb.linearVelocity = (Mouth.position - p.transform.position).normalized * 8 + Vector3.up * 3;
                            p.thrownAt = Time.time;
                        }
                }
            }
            secondT += Time.deltaTime;
            if (secondT > 1)
            {
                Stats.Max("per_second", burnedThisSecond);
                burnedThisSecond = 0;
                secondT = 0;
            }
        }
    }
}
