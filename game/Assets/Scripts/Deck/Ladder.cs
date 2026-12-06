using System.Collections.Generic;
using UnityEngine;

namespace LostEth
{
    /// <summary>
    /// A steel ladder bolted to the pit wall. Walk into it and keep pushing forward to climb; it always gets you back
    /// up to the deck, however deep you have dug.
    /// </summary>
    public class Ladder : MonoBehaviour
    {
        public static readonly List<Ladder> All = new List<Ladder>();
        public float Bottom = -34, Top = 0, Half = .7f;
        void OnEnable() => All.Add(this);
        void OnDisable() => All.Remove(this);

        /// <summary>The ladder the player is standing at and facing, if any.</summary>
        public static Ladder At(Vector3 feet, Vector3 facing)
        {
            foreach (var l in All)
            {
                var p = l.transform.InverseTransformPoint(feet);
                if (Mathf.Abs(p.x) > l.Half || p.z < -.2f || p.z > 1.1f || feet.y < l.Bottom - 1 || feet.y > l.Top + .3f) continue;
                if (Vector3.Dot(facing, -l.transform.forward) < .35f) continue;
                return l;
            }
            return null;
        }
        public static Ladder Nearest(Vector3 p)
        {
            Ladder best = null;
            float bd = float.MaxValue;
            foreach (var l in All)
            {
                float d = (l.transform.position - p).sqrMagnitude;
                if (d < bd)
                {
                    bd = d;
                    best = l;
                }
            }
            return best;
        }
    }
}
