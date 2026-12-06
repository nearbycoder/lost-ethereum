using UnityEngine;

namespace LostEth
{
    /// <summary>The pit lift: a cage that runs up the retaining wall so you never get stuck at the bottom.</summary>
    public class Lift : Usable
    {
        public static Lift I;
        void Awake() => I = this;
        public Transform Cage;
        public float Top = 0;
        float t = -1;
        Vector3 from;
        public override string Prompt => Game.I.Has("lift") ? "[E] Ride the lift up to the deck" : "Pit lift: buy it at the Exchange (Player)";
        public override bool CanUse => Game.I.Has("lift") && t < 0;
        public override void Use()
        {
            t = 0;
            from = Game.I.Player.transform.position;
            Sfx.Play("lift", .8f, transform.position);
        }
        void Update()
        {
            if (Cage) Cage.gameObject.SetActive(Game.I && Game.I.Has("lift"));
            if (t < 0) return;
            t += Time.deltaTime / 3.5f;
            var p = Game.I.Player;
            var pos = Vector3.Lerp(from, new Vector3(transform.position.x, Top + .2f, transform.position.z), Mathf.SmoothStep(0, 1, Mathf.Min(1, t * 1.2f)));
            if (t >= 1)
            {
                t = -1;
                p.Teleport(new Vector3(transform.position.x, Top + .1f, transform.position.z - 2.5f));
                return;
            }
            p.Teleport(pos);
        }
    }
}
