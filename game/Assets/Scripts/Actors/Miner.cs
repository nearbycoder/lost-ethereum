using System.Collections.Generic;
using UnityEngine;

namespace LostEth
{
    /// <summary>A little digging machine parked on the heap. It eats down into the pile and sends the junk to the Burner.</summary>
    public class Miner : MonoBehaviour
    {
        Vector3 spot;
        float t;
        Transform drill;
        float yaw;
        readonly List<int> high = new List<int>();
        public void Spot(int i)
        {
            float a = i * 2.4f;
            spot = new Vector3(Mathf.Cos(a) * (20 + i * 4), 0, 50 + Mathf.Sin(a) * (20 + i * 3));
            drill = transform.Find("Drill");
        }
        void Update()
        {
            if (Game.I.InMenu) return;
            int c = Heap.At(spot);
            if (c < 0) return;
            // sit in the hole it is digging: on the lowest of the ground under its tracks, tilted with the slope
            var p = spot;
            float gl = Heap.I.Ground(spot + transform.right * .7f), gr = Heap.I.Ground(spot - transform.right * .7f);
            float gf = Heap.I.Ground(spot + transform.forward * .9f), gb = Heap.I.Ground(spot - transform.forward * .9f);
            p.y = Mathf.Min(Heap.I.Ground(spot), (gl + gr + gf + gb) * .25f) - .05f;
            transform.position = Vector3.Lerp(transform.position, p, Time.deltaTime * 3);
            var up = new Vector3(gr - gl, 1.4f * 2, gb - gf).normalized;
            transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.FromToRotation(Vector3.up, up) * Quaternion.Euler(0, yaw, 0), Time.deltaTime * 2);
            yaw += Time.deltaTime * 6;
            if (drill) drill.Rotate(0, 400 * Time.deltaTime, 0, Space.Self);
            t -= Time.deltaTime * Game.I.Val("mspeed");
            if (t > 0) return;
            t = 1.2f;
            // chew the highest columns under it, a few pieces a second, so it bores a funnel and sinks into it
            high.Clear();
            for (float dx = -1.25f; dx <= 1.26f; dx += Heap.Cell)
                for (float dz = -1.25f; dz <= 1.26f; dz += Heap.Cell)
                {
                    if (dx * dx + dz * dz > 1.6f * 1.6f) continue;
                    int hc = Heap.At(spot + new Vector3(dx, 0, dz));
                    if (hc >= 0 && !Heap.I.Empty(hc) && !high.Contains(hc)) high.Add(hc);
                }
            high.Sort((x, y) => Heap.I.Height(y).CompareTo(Heap.I.Height(x)));
            bool chewed = false;
            for (int k = 0; k < 3 && k < high.Count; k++)
            {
                int cc = high[k];
                if (cc < 0 || Heap.I.Empty(cc)) continue;
                var top = Heap.I.TopOf(cc);
                if (top.def.Keep && Game.Trayable(top.def))
                {
                    Heap.I.Take(cc);
                    Game.I.ToTray(top.def, top.gold);
                    continue;
                }
                if ((top.def.Has(Tag.Crate) || top.def.Has(Tag.Safe)) && Finds.Crack(top.def, Heap.Layer(top.pos.y), top.pos))
                {
                    Heap.I.Take(cc);
                    continue;
                }
                if (top.def.Keep)
                {
                    // finds are pushed up for the player rather than eaten
                    var lp = Loose.I.Pop(cc);
                    lp.rb.linearVelocity = Vector3.up * 4;
                    continue;
                }
                Heap.I.Take(cc);
                Burner.I.Pay(top.def, top.gold, Burner.I.Mouth.position, false, true);
                chewed = true;
            }
            if (chewed)
            {
                Fx.Dust(transform.position + Vector3.up * .3f, 3);
                if (Game.I.Player && (Game.I.Player.transform.position - transform.position).sqrMagnitude < 900) Fx.Shards(transform.position + Vector3.up * .4f, Kind.Other, 4);
            }
            if (Heap.I.Height(c) <= Heap.Bottom + .1f)
                spot = new Vector3(Random.Range(-70f, 70f), 0, Random.Range(10f, 125f));
        }
    }
}
