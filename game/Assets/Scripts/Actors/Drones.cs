using System.Collections.Generic;
using UnityEngine;

namespace LostEth
{
    /// <summary>
    /// Collector drones: they fly from the pad to wherever the player is digging, fill their baskets with junk and drop
    /// it into the Burner. Miners are little machines that chew through the heap on their own; the drones collect for them too.
    /// </summary>
    public class Drones : MonoBehaviour
    {
        public static Drones I;
        public Transform Pad;
        public GameObject DronePrefab, MinerPrefab;
        readonly List<Drone> drones = new List<Drone>();
        readonly List<Miner> miners = new List<Miner>();
        void Awake() => I = this;

        void Update()
        {
            if (!Game.I || Game.I.InMenu) return;
            int want = Game.I.Lv("drones");
            while (drones.Count < want && DronePrefab)
            {
                var go = Instantiate(DronePrefab, Pad.position + Vector3.up * (1 + drones.Count * .3f), Quaternion.identity, transform);
                var d = go.AddComponent<Drone>();
                d.home = Pad;
                d.idx = drones.Count;
                drones.Add(d);
            }
            while (drones.Count > want)
            {
                Destroy(drones[drones.Count - 1].gameObject);
                drones.RemoveAt(drones.Count - 1);
            }
            int mw = Game.I.Lv("miner");
            while (miners.Count < mw && MinerPrefab)
            {
                var go = Instantiate(MinerPrefab, transform);
                var m = go.AddComponent<Miner>();
                m.Spot(miners.Count);
                miners.Add(m);
            }
            while (miners.Count > mw)
            {
                Destroy(miners[miners.Count - 1].gameObject);
                miners.RemoveAt(miners.Count - 1);
            }
        }
        public void Clear()
        {
            foreach (var d in drones) Destroy(d.gameObject);
            foreach (var m in miners) Destroy(m.gameObject);
            drones.Clear();
            miners.Clear();
        }
    }
}
