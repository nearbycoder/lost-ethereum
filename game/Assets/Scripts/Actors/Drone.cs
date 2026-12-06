using System.Collections.Generic;
using UnityEngine;

namespace LostEth
{
    public class Drone : MonoBehaviour
    {
        public Transform home;
        public int idx;
        enum S { Out, Fill, Back }
        S s;
        Vector3 goal, vel;
        readonly List<PieceDef> load = new List<PieceDef>();
        readonly List<bool> golds = new List<bool>();
        float t;
        Transform[] rotors;
        void Start()
        {
            var l = new List<Transform>();
            foreach (Transform c in GetComponentsInChildren<Transform>())
                if (c.name.StartsWith("Rotor"))
                    l.Add(c);
            rotors = l.ToArray();
            Pick();
        }
        float Speed => Game.I.Val("dspeed");
        int Cap => (int)Game.I.Val("dcap");
        void Pick()
        {
            var me = Game.I.Player.transform.position;
            // where the player is digging, or the middle of the heap when they're on the deck
            var c = Heap.Inside(me) ? me : new Vector3(Random.Range(-20f, 20f), 0, Random.Range(15f, 40f));
            goal = c + new Vector3(Random.Range(-8f, 8f), 0, Random.Range(-8f, 8f));
            int col = Heap.At(goal);
            if (col >= 0) goal.y = Heap.I.Height(col) + 3;
            s = S.Out;
        }
        void Update()
        {
            if (Game.I.InMenu) return;
            float dt = Time.deltaTime;
            foreach (var r in rotors) r.Rotate(0, 1800 * dt, 0, Space.Self);
            Vector3 target = s == S.Back ? Burner.I.Mouth.position + Burner.I.Mouth.forward * 1.5f + Vector3.up * 1.5f : goal;
            var to = target - transform.position;
            // fly up and over things
            if (to.magnitude > 6) target.y = Mathf.Max(target.y, transform.position.y, 6);
            to = target - transform.position;
            vel = Vector3.Lerp(vel, to.normalized * Mathf.Min(Speed, to.magnitude * 2), dt * 3);
            transform.position += vel * dt;
            var flat = new Vector3(vel.x, 0, vel.z);
            if (flat.sqrMagnitude > .1f) transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(flat) * Quaternion.Euler(Mathf.Min(flat.magnitude * 2, 20), 0, 0), dt * 4);
            Sfx.Loop("drone", .08f, 1 + idx * .03f);
            if (to.magnitude > 1.2f) return;
            switch (s)
            {
                case S.Out:
                    s = S.Fill;
                    t = 0;
                    break;
                case S.Fill:
                    t -= dt;
                    if (t > 0) break;
                    t = .35f;
                    int c = Heap.At(transform.position);
                    if (c >= 0 && !Heap.I.Empty(c))
                    {
                        var top = Heap.I.TopOf(c);
                        if (top.def.Keep && Game.Trayable(top.def))
                        {
                            Heap.I.Take(c);
                            Game.I.ToTray(top.def, top.gold);
                        }
                        else if (!top.def.Keep && top.def.kg <= 60)
                        {
                            Heap.I.Take(c);
                            load.Add(top.def);
                            golds.Add(top.gold);
                            Fx.Dust(top.pos, 3);
                            Stats.Add("dug");
                        }
                        else goal += new Vector3(Random.Range(-1f, 1f), 0, Random.Range(-1f, 1f));
                        goal.x += Random.Range(-.6f, .6f);
                        goal.z += Random.Range(-.6f, .6f);
                        int c2 = Heap.At(goal);
                        if (c2 >= 0) goal.y = Heap.I.Height(c2) + 2.2f;
                    }
                    else Pick();
                    if (load.Count >= Cap) s = S.Back;
                    break;
                case S.Back:
                    for (int i = 0; i < load.Count; i++) Burner.I.Pay(load[i], golds[i], Burner.I.Mouth.position, false, i > 0);
                    load.Clear();
                    golds.Clear();
                    Pick();
                    break;
            }
        }
    }
}
