using UnityEngine;

namespace LostEth
{
    /// <summary>All particles, emitted from a handful of shared systems.</summary>
    public class Fx : MonoBehaviour
    {
        static Fx I;
        ParticleSystem dust, puff, star, spark, flame, smoke, coin, shard, soft;
        void Awake() => I = this;
        void Start()
        {
            dust = Make("FX_Puff", .25f, 1.1f, 1);
            puff = Make("FX_Puff", -.05f, 1.2f, 0);
            star = Make("FX_Star", -.1f, .8f, 0);
            spark = Make("FX_Spark", 1.2f, .5f, 0, stretch: true);
            flame = Make("FX_Flame", -.6f, .7f, 1.2f);
            smoke = Make("FX_Smoke", -.08f, 4, .6f);
            coin = Make("FX_Coin", 1.6f, 1.1f, 0);
            shard = Make("FX_Shard", 1.4f, 1.2f, 6);
            soft = Make("FX_Glow", 0, .4f, 0);
            foreach (var p in new[] { puff, dust, smoke })
            {
                var s = p.sizeOverLifetime;
                s.enabled = true;
                s.size = new ParticleSystem.MinMaxCurve(1, AnimationCurve.EaseInOut(0, .5f, 1, 1.8f));
            }
            var fs = flame.sizeOverLifetime;
            fs.enabled = true;
            fs.size = new ParticleSystem.MinMaxCurve(1, AnimationCurve.EaseInOut(0, 1, 1, .2f));
        }
        ParticleSystem Make(string mat, float g, float life, float spin, bool stretch = false)
        {
            var go = new GameObject(mat);
            go.transform.parent = transform;
            var p = go.AddComponent<ParticleSystem>();
            p.Stop();
            var m = p.main;
            m.loop = false;
            m.playOnAwake = false;
            m.startLifetime = life;
            m.gravityModifier = g;
            m.simulationSpace = ParticleSystemSimulationSpace.World;
            m.maxParticles = 2500;
            m.startRotation = new ParticleSystem.MinMaxCurve(0, 6.28f);
            var e = p.emission;
            e.enabled = false;
            var sh = p.shape;
            sh.enabled = false;
            var c = p.colorOverLifetime;
            c.enabled = true;
            var gr = new Gradient();
            gr.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(Color.white, 1) },
                       new[] { new GradientAlphaKey(1, 0), new GradientAlphaKey(.85f, .55f), new GradientAlphaKey(0, 1) });
            c.color = gr;
            if (spin > 0)
            {
                var r = p.rotationOverLifetime;
                r.enabled = true;
                r.z = new ParticleSystem.MinMaxCurve(-spin, spin);
            }
            var rd = go.GetComponent<ParticleSystemRenderer>();
            rd.sharedMaterial = Refs.Mat(mat);
            rd.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            if (stretch)
            {
                rd.renderMode = ParticleSystemRenderMode.Stretch;
                rd.velocityScale = .04f;
                rd.lengthScale = 1;
            }
            return p;
        }
        static void E(ParticleSystem s, Vector3 p, int n, float sp, float up, Color a, Color b, float s0, float s1, float spread = .2f, float life = 0,
                      Vector3? vel = null)
        {
            if (!s) return;
            for (int i = 0; i < n; i++)
            {
                var v = Random.insideUnitSphere * sp;
                v.y = Mathf.Abs(v.y) * .5f + up * Random.Range(.5f, 1.1f);
                if (vel.HasValue) v += vel.Value;
                var e = new ParticleSystem.EmitParams {
                    position = p + Random.insideUnitSphere * spread, velocity = v, startColor = Color.Lerp(a, b, Random.value),
                    startSize = Random.Range(s0, s1), rotation = Random.Range(0, 360f)
                };
                if (life > 0) e.startLifetime = life * Random.Range(.7f, 1.2f);
                s.Emit(e, 1);
            }
        }
        static readonly Color Dust0 = new Color(.55f, .5f, .44f, .5f), Dust1 = new Color(.7f, .66f, .6f, .35f),
                              Fire0 = new Color(1, .55f, .15f), Fire1 = new Color(1, .85f, .4f), Eth = new Color(.62f, .55f, 1f),
                              Gold0 = new Color(1, .75f, .2f), Gold1 = new Color(1, .95f, .6f);

        public static void Dust(Vector3 p, int n = 6)
        {
            if (I) E(I.dust, p, n, .9f, .9f, Dust0, Dust1, .25f, .6f, .25f);
        }
        /// <summary>Something heavy hits the ground: a low ring of dust rolls outwards. w is 0..1 for how hard.</summary>
        public static void Slam(Vector3 p, float w)
        {
            if (!I) return;
            int n = 14 + (int)(w * 20);
            var a = new Color(.82f, .76f, .66f, .85f); var b = new Color(.95f, .9f, .82f, .7f);
            E(I.dust, p + Vector3.up * .15f, n, 2.6f + w * 3f, .35f, a, b, .8f + w * .6f, 1.6f + w * 1.1f, .4f, 1.3f + w * .5f);
            E(I.dust, p, 5 + (int)(w * 8), .7f, 1.8f, a, b, .7f, 1.4f, .3f, 1.2f);
        }
        public static void Puff(Vector3 p, int n = 6)
        {
            if (I) E(I.puff, p, n, 1.2f, .8f, new Color(.9f, .9f, .9f, .6f), new Color(1, 1, 1, .4f), .3f, .7f, .2f);
        }
        public static void Suck(Vector3 nozzle, Vector3 fwd)
        {
            if (!I) return;
            // streaks of air rushing into the nozzle (lifted a little against the spark system's gravity)
            for (int i = 0; i < 2; i++)
            {
                var from = nozzle + fwd * Random.Range(1.4f, 3.8f) + Random.insideUnitSphere * 1.1f;
                E(I.spark, from, 1, 0, 0, new Color(.85f, .9f, 1f, .5f), new Color(1, 1, 1, .3f), .02f, .045f, 0, .28f,
                  (nozzle - from) * 3.5f + Vector3.up * 1.6f);
            }
            if (Random.value > .6f) return;
            var d = nozzle + fwd * Random.Range(2f, 4.5f) + Random.insideUnitSphere * 1.2f;
            E(I.dust, d, 1, 0, 0, new Color(.8f, .76f, .7f, .4f), new Color(.9f, .88f, .84f, .25f), .15f, .38f, 0, .3f, (nozzle - d) * 3);
        }
        public static void Field(Vector3 p)
        {
            if (!I || Random.value > .4f) return;
            var from = p + Random.onUnitSphere * 1.6f;
            E(I.soft, from, 1, 0, 0, Eth, new Color(.4f, .8f, 1), .08f, .16f, 0, .35f, (p - from) * 3);
        }
        public static void Sparks(Vector3 p)
        {
            if (I) E(I.spark, p, 3, 4, 2, Fire1, Color.white, .03f, .06f, .05f);
        }
        public static void Jet(Vector3 p)
        {
            if (!I) return;
            E(I.flame, p, 2, .4f, -3, Fire0, Fire1, .2f, .35f, .05f, .3f, Vector3.down * 3);
            E(I.puff, p + Vector3.down * .5f, 1, .5f, -1, new Color(.6f, .6f, .6f, .3f), new Color(.8f, .8f, .8f, .2f), .3f, .6f);
        }
        public static void Burn(Vector3 p, int n, bool gold)
        {
            if (!I) return;
            E(I.flame, p, n, 1.6f, 2.5f, Fire0, Fire1, .3f, .8f, .3f);
            E(I.spark, p, n, 5, 4, Fire1, Color.white, .03f, .07f, .2f);
            if (gold)
            {
                E(I.star, p, 16, 3, 3, Gold0, Gold1, .2f, .45f, .3f);
                E(I.coin, p, 14, 3, 5, Gold0, Gold1, .12f, .2f, .3f);
            }
        }
        /// <summary>Lazy flames licking around inside the Burner's mouth.</summary>
        public static void Lick(Vector3 p, float heat)
        {
            if (I) E(I.flame, p, 2, .3f, 1f + heat, Fire0, Fire1, .32f + heat * .2f, .62f + heat * .3f, .45f, .5f); // a full bed of flame even when idle
        }
        public static void Fireball(Vector3 p)
        {
            if (!I) return;
            E(I.flame, p, 80, 6, 5, Fire0, Fire1, .8f, 2.2f, 1, 1.1f);
            E(I.smoke, p + Vector3.up * 2, 20, 3, 3, new Color(.2f, .18f, .18f, .6f), new Color(.35f, .3f, .3f, .4f), 1.5f, 3, 1);
            E(I.spark, p, 60, 12, 8, Fire1, Color.white, .04f, .09f, .5f);
        }
        public static void Smoke(Vector3 p, float heat)
        {
            if (I) E(I.smoke, p, 1, .3f, 1.6f + heat, new Color(.32f, .3f, .32f, .45f), new Color(.5f, .48f, .5f, .3f), .9f, 1.6f, .15f);
        }
        public static void Burst(Vector3 p, int n)
        {
            if (!I) return;
            E(I.star, p, n, 4, 3, Eth, Color.white, .18f, .4f, .2f);
            E(I.soft, p, n / 2, 2, 1, Eth, new Color(.8f, .75f, 1), .4f, .9f, .2f);
        }
        public static void Shards(Vector3 p, Kind k, int n)
        {
            if (!I) return;
            Color a = k == Kind.Wood ? new Color(.55f, .38f, .22f) : new Color(.45f, .47f, .5f), b = a * 1.3f;
            E(I.shard, p, n, 4, 4, a, b, .06f, .14f, .3f);
        }
        public static void Hearts(Vector3 p)
        {
            if (I) E(I.star, p, 6, .6f, 1.2f, new Color(1, .45f, .6f), new Color(1, .7f, .8f), .15f, .28f, .15f);
        }
        public static void Coins(Vector3 p, int n)
        {
            if (I) E(I.coin, p, n, 2.5f, 5, Gold0, Gold1, .12f, .2f, .2f);
        }
        /// <summary>An expanding ring along the ground, for the X-ray pulse.</summary>
        public static void Ring(Vector3 p, float r)
        {
            var go = new GameObject("Pulse");
            go.transform.position = p + Vector3.up * .3f;
            go.AddComponent<PulseRing>().Max = r;
        }
    }

    public class PulseRing : MonoBehaviour
    {
        public float Max = 10;
        LineRenderer lr;
        float t;
        void Start()
        {
            lr = gameObject.AddComponent<LineRenderer>();
            lr.positionCount = 64;
            lr.loop = true;
            lr.useWorldSpace = false;
            lr.sharedMaterial = Refs.Mat("FX_Line");
            lr.widthMultiplier = .25f;
            lr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }
        void Update()
        {
            t += Time.deltaTime / 1.1f;
            float r = Mathf.Lerp(.5f, Max, 1 - (1 - t) * (1 - t));
            for (int i = 0; i < 64; i++)
            {
                float a = i / 64f * Mathf.PI * 2;
                lr.SetPosition(i, new Vector3(Mathf.Cos(a) * r, 0, Mathf.Sin(a) * r));
            }
            var c = new Color(.6f, .55f, 1, 1 - t);
            lr.startColor = lr.endColor = c;
            lr.widthMultiplier = .1f + t * .5f;
            if (t >= 1) Destroy(gameObject);
        }
    }
}
