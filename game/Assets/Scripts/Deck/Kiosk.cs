using UnityEngine;

namespace LostEth
{
    /// <summary>The Scrap Exchange: walk up and press [E], or press [TAB] anywhere.</summary>
    public class Kiosk : Usable
    {
        public static Kiosk I;
        public Transform Sign;
        void Awake() => I = this;
        public override string Prompt => "[E] Scrap Exchange (upgrades)";
        public override void Use() => Shop.I?.Open();
        void Update()
        {
            if (Sign) Sign.localRotation = Quaternion.Euler(Mathf.Sin(Time.time * 1.3f) * 1.5f, 0, Mathf.Sin(Time.time * .9f) * 1.2f);
        }
    }
}
