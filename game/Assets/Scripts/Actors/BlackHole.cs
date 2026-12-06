using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace LostEth
{
    /// <summary>A thrown singularity: it falls, sinks into the heap and swallows a sphere of it, paying for every piece.</summary>
    public class BlackHole : MonoBehaviour
    {
        public Vector3 vel;
        bool landed;
        int bounces;
        Transform ball, ring;
        void Start()
        {
            ball = GameObject.CreatePrimitive(PrimitiveType.Sphere).transform;
            Destroy(ball.GetComponent<Collider>());
            ball.parent = transform;
            ball.localPosition = Vector3.zero;
            ball.localScale = Vector3.one * .4f;
            ball.GetComponent<Renderer>().sharedMaterial = Refs.Mat("BlackHole");
            ring = GameObject.CreatePrimitive(PrimitiveType.Quad).transform;
            Destroy(ring.GetComponent<Collider>());
            ring.parent = transform;
            ring.localPosition = Vector3.zero;
            ring.localScale = Vector3.one * 1.4f;
            ring.GetComponent<Renderer>().sharedMaterial = Refs.Mat("FX_Ring");
        }
        void Update()
        {
            if (Game.I.Player) ring.rotation = Quaternion.LookRotation(ring.position - Game.I.Player.Cam.transform.position);
            if (landed) return;
            vel += Physics.gravity * Time.deltaTime * .6f;
            var step = vel * Time.deltaTime;
            // sinking into the heap counts as landing, even through a gap the colliders don't cover
            var near = transform.position + step;
            near.x = Mathf.Clamp(near.x, Heap.Origin.x + .25f, Heap.Origin.x + Heap.W * Heap.Cell - .25f);
            near.z = Mathf.Clamp(near.z, Heap.Origin.z + .25f, Heap.Origin.z + Heap.D * Heap.Cell - .25f);
            int nc = Heap.At(near);
            bool close = (new Vector2(near.x, near.z) - new Vector2(transform.position.x, transform.position.z)).sqrMagnitude < 2.5f * 2.5f;
            if (nc >= 0 && close && transform.position.y + step.y <= Heap.I.Height(nc) + .1f)
            {
                landed = true;
                transform.position = new Vector3(near.x, Heap.I.Height(nc), near.z);
                StartCoroutine(Eat());
                return;
            }
            if (Physics.Raycast(transform.position, step.normalized, out var h, step.magnitude + .2f, Refs.SolidMask) || transform.position.y < Heap.Bottom)
            {
                // it only stops on the heap: off the deck, rails and walls it bounces, so a throw into a pit still lands in it
                if (h.collider && !h.collider.transform.IsChildOf(Heap.I.transform) && bounces < 3)
                {
                    bounces++;
                    transform.position = h.point + h.normal * .25f;
                    // off a floor it skips onwards; down a wall it slides
                    if (h.normal.y > .5f) vel = Vector3.Reflect(vel, h.normal) * .55f + Vector3.ProjectOnPlane(Game.I.Player.Cam.transform.forward, Vector3.up).normalized * 4;
                    else vel = Vector3.ProjectOnPlane(vel, h.normal) - h.normal * 1.5f;
                    Sfx.Play("bh_fire", .3f, transform.position, 1.6f);
                    return;
                }
                landed = true;
                transform.position = h.collider ? h.point : transform.position;
                StartCoroutine(Eat());
                return;
            }
            transform.position += step;
        }
        /// <summary>Where a swallowed sphere of heap goes: junk into the Burner, small finds to the tray, and anything
        /// precious (crates, safes, your wallet) out onto the deck beside the Burner rather than destroyed.</summary>
        /// <summary>What swallowed junk pays, against burning it by hand: black holes are for digging.</summary>
        public const float Share = .1f;
        /// <summary>How deep a black hole can eat: each Event horizon level breaks into one more layer.</summary>
        public static float Lowest => Game.I.Lv("bhsize") >= 3 ? Heap.Bottom : -Defs.LayerTop[2 + Game.I.Lv("bhsize")];
        public static void Swallow(List<PieceDef> got, int layer)
        {
            int paid = 0, dropped = 0;
            foreach (var d in got)
            {
                if (d.Keep)
                {
                    if (Game.I.ToTray(d)) continue;
                    if ((d.Has(Tag.Crate) || d.Has(Tag.Safe)) && Finds.Crack(d, layer, Burner.I.Mouth.position)) continue;
                    var at = Burner.I.Mouth.position + Burner.I.Mouth.forward * 2.2f + Random.insideUnitSphere * .6f;
                    at.y = Mathf.Max(at.y, 1.2f);
                    var p = Loose.I.Spawn(d, false, at, Random.rotation);
                    p.layer = layer;
                    p.rb.linearVelocity = Burner.I.Mouth.forward * 3 + Vector3.up * 4 + Random.insideUnitSphere;
                    if (dropped++ == 0) Hud.I?.Toast($"The {d.title.ToLowerInvariant()} came out by the Burner.", d.Has(Tag.Wallet) ? "wallet" : "crate");
                    continue;
                }
                Burner.I.Pay(d, false, Burner.I.Mouth.position, false, paid++ > 0, Share);
            }
        }
        IEnumerator Eat()
        {
            float r = Game.I.Val("bhsize");
            var got = new List<PieceDef>();
            Sfx.Play("bh_open", 1, transform.position);
            Cam.Shake(.4f);
            for (float t = 0; t < 2.5f; t += Time.deltaTime)
            {
                float k = t / 2.5f;
                ball.localScale = Vector3.one * Mathf.Lerp(.4f, .6f + r * .2f, Mathf.Sin(k * Mathf.PI));
                ring.localScale = Vector3.one * Mathf.Lerp(1.4f, r * 1.15f, Mathf.Sin(k * Mathf.PI));
                got.Clear();
                Heap.I.Carve(transform.position, r * Mathf.Min(1, k * 1.3f), got, Mathf.CeilToInt(14000 * Time.deltaTime), Lowest);
                if (k > .5f && transform.position.y - r < Lowest + .5f && Lowest > Heap.Bottom && Game.I.Flags.Add("bhfloor" + Game.I.Lv("bhsize")))
                    Hud.I?.Toast($"The black hole can't break into the {Defs.LayerName[2 + Game.I.Lv("bhsize")]} layer yet. A bigger Event horizon can.", "blackhole");
                Swallow(got, Heap.Layer(transform.position.y));
                Sfx.Loop("bh_hum", .7f, .6f + k * .6f);
                Cam.Shake(.08f);
                yield return null;
            }
            Fx.Burst(transform.position, 40);
            Sfx.Play("bh_close", 1, transform.position);
            Destroy(gameObject);
        }
    }

    public static class Build
    {
        public static bool Active;
    }

    /// <summary>The Merge: a column of light from the sky that pulls a whole crater of the heap into the Burner.</summary>
    public class Merge : MonoBehaviour
    {
        public const float Radius = 13, Cooldown = 40;
        public static void Call(Vector3 at)
        {
            var go = new GameObject("The Merge");
            go.transform.position = at;
            go.AddComponent<Merge>();
        }
        IEnumerator Start()
        {
            var at = transform.position;
            var beam = Cine.Light(at + Vector3.down * 40, 1.2f, 160, new Color(.62f, .55f, 1f), 1.6f);
            Sfx.Play("bh_open", 1, at, .6f);
            Hud.I?.Flash(.25f);
            Cam.Shake(.6f);
            In.Buzz(.5f, .6f, .6f);
            var got = new List<PieceDef>();
            for (float t = 0; t < 4.5f; t += Time.deltaTime)
            {
                float k = t / 4.5f;
                beam.transform.localScale = new Vector3(1.2f + k * Radius * .9f, 160, 1.2f + k * Radius * .9f);
                got.Clear();
                Heap.I.Carve(at, Radius * Mathf.SmoothStep(.15f, 1, k), got, Mathf.CeilToInt(20000 * Time.deltaTime));
                BlackHole.Swallow(got, Heap.Layer(at.y - Radius * k * .7f));
                Sfx.Loop("bh_hum", .9f, .4f + k * .5f);
                Cam.Shake(.12f);
                if (Random.value < .2f) Fx.Burst(at + Random.insideUnitSphere * Radius * k, 6);
                yield return null;
            }
            Sfx.Play("bh_close", 1, at, .7f);
            Hud.I?.Flash(.4f);
            beam.Kill();
            Stats.Add("merges");
            Destroy(gameObject);
        }
    }
}
