using System.Collections.Generic;
using UnityEngine;

namespace LostEth
{
    /// <summary>A piece of scrap that has left the heap: it tumbles, gets carried, thrown, sucked and burned.</summary>
    public class Piece : MonoBehaviour
    {
        public PieceDef def;
        public bool gold;
        public Rigidbody rb;
        public Collider col;
        public MeshRenderer mr;
        public MeshFilter mf;
        public float born, rest;
        /// <summary>The layer it came out of, so a deep crate opened up on the deck still holds deep loot.</summary>
        public int layer;
        /// <summary>Someone has it: a hand, a magnet, a vacuum or a drone. Physics leaves it alone.</summary>
        public Object owner;
        /// <summary>Thrown by the player, so a landing in the Burner counts as a throw.</summary>
        public float thrownAt = -9;
        /// <summary>The shade it had lying in the heap (0-1), so picking it up doesn't change its colour.</summary>
        public float seed;
        public float lastHit;
        public string Title => (gold ? "Golden " + def.title.ToLowerInvariant() : def.title);
        public float Value => def.value * (gold ? 40 : 1);
        public bool Busy => owner != null;

        public void Glow(bool on)
        {
            var p = Loose.Props;
            p.SetFloat("_Gold", gold ? 1 : 0);
            p.SetFloat("_Glow", on ? 1 : 0);
            p.SetFloat("_Seed", seed);
            mr.SetPropertyBlock(p);
        }

        void OnCollisionEnter(Collision c)
        {
            float v = c.relativeVelocity.magnitude;
            if (v < 2.2f || Time.time - lastHit < .12f || Time.time - born < .2f) return;
            lastHit = Time.time;
            Sfx.Hit(def.kind, transform.position, Mathf.Clamp01((v - 2) / 8) * Mathf.Clamp(def.kg / 6, .35f, 1.3f));
        }
    }
}
