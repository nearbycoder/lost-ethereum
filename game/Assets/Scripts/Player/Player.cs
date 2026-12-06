using UnityEngine;

namespace LostEth
{
    /// <summary>First-person walking, jumping, the grappling hook's pull and the head lamp.</summary>
    [RequireComponent(typeof(CharacterController))]
    public class Player : MonoBehaviour
    {
        public static float Fov = 75, Bob = 1;
        public Camera Cam;
        public Transform Head;
        public Light Lamp;
        public CharacterController cc;
        public float Yaw, Pitch;
        public Vector3 Vel;
        public bool Grounded;
        /// <summary>Somewhere the grappling hook is pulling us.</summary>
        public Vector3? Hook;
        public float Kick;
        /// <summary>Scripted moments take the camera: ShotW blends from the player's eyes to ShotPos/ShotRot.</summary>
        public bool Frozen;
        public float ShotW;
        public Vector3 ShotPos;
        public Quaternion ShotRot;
        float bobT, land, coyote, jumpBuf, fall, stuckT, fovNow;
        Vector3 lastSafe;
        public const float Eye = 1.62f;

        void Awake()
        {
            cc = GetComponent<CharacterController>();
            cc.height = 1.8f;
            cc.radius = .38f;
            cc.center = Vector3.up * .9f;
            cc.stepOffset = .5f;
            cc.slopeLimit = 58;
            cc.skinWidth = .05f;
            cc.minMoveDistance = 0;
            gameObject.layer = Refs.Player;
            fovNow = Fov;
        }
        void Start()
        {
            Game.I.Player = this;
            Physics.IgnoreLayerCollision(Refs.Player, Refs.Pieces);
            Physics.IgnoreLayerCollision(Refs.Player, Refs.Held);
            Physics.IgnoreLayerCollision(Refs.Held, Refs.Held);
        }

        public void Place(Vector3 p, float yaw)
        {
            cc.enabled = false;
            transform.position = p;
            cc.enabled = true;
            Yaw = yaw;
            Pitch = 8;
            Vel = Vector3.zero;
            Hook = null;
            lastSafe = p;
            Apply();
        }

        /// <summary>Move without turning the head (lifts, rescues).</summary>
        public void Teleport(Vector3 p)
        {
            cc.enabled = false;
            transform.position = p;
            cc.enabled = true;
            Vel = Vector3.zero;
            Hook = null;
        }

        public float Speed => Game.I.Val("walk") * 1.1f;
        public float JumpH => Game.I.Val("springs");
        public bool Moving => new Vector2(Vel.x, Vel.z).sqrMagnitude > 1;
        float climbT;
        public bool Climbing => Ladder.At(transform.position, Quaternion.Euler(0, Yaw, 0) * Vector3.forward) && In.Move.y > .1f;
        bool Busy => Game.I.InMenu || Game.I.Paused || Cine.Playing || Frozen;

        void Update()
        {
            if (Busy)
            {
                Apply();
                return;
            }
            float dt = Mathf.Min(Time.deltaTime, .05f);
            var look = In.Look;
            Yaw += look.x;
            Pitch = Mathf.Clamp(Pitch - look.y, -88, 88);

            var m = In.Move;
            var fwd = Quaternion.Euler(0, Yaw, 0);
            bool sprint = In.Sprint && m.y > .1f;
            var want = fwd * new Vector3(m.x, 0, m.y) * Speed * (sprint ? 1.55f : 1) * (Tools.I && Tools.I.Slow ? .7f : 1);

            var ladder = !Hook.HasValue && m.y > .1f ? Ladder.At(transform.position, fwd * Vector3.forward) : null;
            if (ladder)
            {
                // climbing: up at a steady pace, hugging the rungs, over the top onto the deck
                Vel = -ladder.transform.forward * 1.2f + Vector3.up * (sprint ? 6.5f : 4.6f);
                climbT -= dt;
                if (climbT <= 0)
                {
                    climbT = .32f;
                    Sfx.Play("step_deck", .25f, transform.position, 1.3f);
                }
                coyote = .12f;
            }
            else if (Hook.HasValue)
            {
                var to = Hook.Value - (transform.position + Vector3.up * 1);
                float d = to.magnitude;
                float pull = 24;
                Vel = Vector3.Lerp(Vel, to.normalized * Mathf.Min(pull, d * 6) + want * .3f, dt * 6);
                if (d < 1.6f || In.JumpDown())
                {
                    Hook = null;
                    Vel.y = Mathf.Max(Vel.y, 5);
                }
            }
            else
            {
                float accel = Grounded ? 14 : 3.5f;
                var h = new Vector3(Vel.x, 0, Vel.z);
                h = Vector3.MoveTowards(h, want, accel * dt * Mathf.Max(Speed, 5));
                Vel.x = h.x;
                Vel.z = h.z;
                if (Grounded) coyote = .12f;
                else coyote -= dt;
                if (In.JumpDown()) jumpBuf = .15f;
                else jumpBuf -= dt;
                if (jumpBuf > 0 && coyote > 0)
                {
                    Vel.y = Mathf.Sqrt(2 * 22 * JumpH);
                    jumpBuf = coyote = 0;
                    Sfx.Play("jump", .35f);
                }
                // holding jump with the jet pack lifts you
                if (Game.I.Has("jetpack") && In.Jump && !Grounded && Vel.y < 6)
                {
                    Vel.y += 34 * dt;
                    Sfx.Loop("jet", .4f);
                    Fx.Jet(transform.position + Vector3.up * .4f - transform.forward * .3f);
                }
                Vel.y -= (Vel.y < 0 ? 26 : 22) * dt;
            }
            Vel.y = Mathf.Max(Vel.y, -40);
            bool was = Grounded;
            var flags = cc.Move(Vel * dt);
            Grounded = (flags & CollisionFlags.Below) != 0;
            if ((flags & CollisionFlags.Above) != 0 && Vel.y > 0) Vel.y = 0;
            if (Grounded)
            {
                if (!was && fall < -7)
                {
                    land = Mathf.Clamp01(-fall / 20);
                    Sfx.Play("land", .25f + land * .5f, transform.position);
                    In.Buzz(.2f * land, .1f, .12f);
                }
                if (Vel.y < -2) Vel.y = -2;
                lastSafe = transform.position;
            }
            fall = Vel.y;
            Mantle(flags, m, fwd * Vector3.forward, dt);
            Unstick(dt);
            Steps(dt, sprint);
            Push();
            if (In.LampDown && Game.I.Has("lamp"))
            {
                Game.I.Toggle("lamp");
                Sfx.Play("click", .5f);
            }
            Apply();
            Stats.Max("deepest", -transform.position.y);
            Layers();
        }

        static readonly string[] LayerNews = {
            null, "The Bulky layer! Black holes are on sale at the Exchange.", null,
            "The Car graveyard! There's a jetpack at the Exchange now.", "The Old harbour! The Merge is on sale at the Exchange.",
        };
        /// <summary>Reaching a new layer for the first time opens new gear.</summary>
        void Layers()
        {
            float depth = -transform.position.y;
            for (int l = 1; l < Defs.Layers; l++)
            {
                string f = l == 4 ? "harbour" : "layer" + l;
                if (depth < Defs.LayerTop[l] || Game.I.Flags.Contains(f)) continue;
                Game.I.Flags.Add(f);
                Game.I.Poke();
                Hud.I?.Toast(LayerNews[l] ?? $"The {Defs.LayerName[l]} layer: heavier junk, better pay.", l >= 2 ? "cart" : "layers");
            }
        }

        float mantleT;
        /// <summary>Walking into a ledge up to chest height hops you up onto it: the deck lip, a crate, the rim of a hole.</summary>
        void Mantle(CollisionFlags flags, Vector2 m, Vector3 f, float dt)
        {
            mantleT -= dt;
            if ((flags & CollisionFlags.Sides) == 0 || m.y < .3f || mantleT > 0 || Hook.HasValue) return;
            var top = transform.position + Vector3.up * 2.1f + f * .7f;
            if (Physics.CheckSphere(top, .25f, Refs.SolidMask, QueryTriggerInteraction.Ignore)) return;
            if (!Physics.SphereCast(top, .25f, Vector3.down, out var hit, 2.1f, Refs.SolidMask, QueryTriggerInteraction.Ignore)) return;
            float dy = hit.point.y - transform.position.y;
            if (dy < .4f || dy > 1.8f || hit.normal.y < .6f) return;
            Vel.y = Mathf.Sqrt(2 * 22 * (dy + .3f));
            Vel += f * 1.2f;
            mantleT = .45f;
            Kick = .25f;
            Sfx.Play("grab", .3f, transform.position);
        }

        /// <summary>If the heap rose around us (an avalanche) or we fell out of the world, lift us back up.</summary>
        void Unstick(float dt)
        {
            var p = transform.position;
            if (p.y < Heap.Bottom - 6)
            {
                Place(World.Rescue, Yaw);
                Hud.I?.Toast("Back up you go.");
                return;
            }
            int c = Heap.At(p);
            if (c >= 0)
            {
                float g = Heap.I.Height(c);
                if (p.y < g - .6f)
                {
                    stuckT += dt;
                    if (stuckT > .25f)
                    {
                        cc.enabled = false;
                        transform.position = new Vector3(p.x, g + .1f, p.z);
                        cc.enabled = true;
                        stuckT = 0;
                    }
                }
                else stuckT = 0;
            }
        }

        /// <summary>Walking scatters the loose junk you wade through.</summary>
        static readonly Collider[] hits = new Collider[24];
        void Push()
        {
            var p = transform.position;
            int n = Physics.OverlapCapsuleNonAlloc(p + Vector3.up * .2f, p + Vector3.up * 1.2f, .5f, hits, 1 << Refs.Pieces);
            for (int i = 0; i < n; i++)
            {
                var pc = hits[i].attachedRigidbody;
                if (!pc || pc.isKinematic) continue;
                var away = pc.position - p;
                away.y = 0;
                var v = new Vector3(Vel.x, 0, Vel.z);
                pc.AddForce((away.normalized * 2 + v * .5f + Vector3.up * .6f) * Mathf.Min(pc.mass, 20), ForceMode.Impulse);
            }
        }

        void Steps(float dt, bool sprint)
        {
            var h = new Vector2(Vel.x, Vel.z);
            if (!Grounded || h.sqrMagnitude < 1)
            {
                bobT = Mathf.MoveTowards(bobT, Mathf.Round(bobT / Mathf.PI) * Mathf.PI, dt * 4);
                return;
            }
            float before = Mathf.Sin(bobT);
            bobT += dt * h.magnitude * (sprint ? 1.6f : 1.9f);
            if (Mathf.Sign(before) != Mathf.Sign(Mathf.Sin(bobT)))
            {
                int c = Heap.At(transform.position);
                bool onHeap = c >= 0 && transform.position.y < Heap.I.Height(c) + .4f;
                Sfx.Play(onHeap ? "step_junk" : "step_deck", sprint ? .32f : .22f, transform.position + Vector3.down);
            }
        }

        void Apply()
        {
            transform.rotation = Quaternion.Euler(0, Yaw, 0);
            land = Mathf.MoveTowards(land, 0, Time.deltaTime * 3);
            Kick = Mathf.MoveTowards(Kick, 0, Time.deltaTime * 8);
            float b = Mathf.Sin(bobT) * .045f * Bob, s = Mathf.Cos(bobT * .5f) * .03f * Bob;
            Head.localPosition = new Vector3(s, Eye + b - land * .25f, 0);
            var sh = LostEth.Cam.Offset();
            Head.localRotation = Quaternion.Euler(Pitch - Kick * 3 + sh.x * 6, sh.y * 6, s * 20 + sh.z * 4);
            bool sprinting = In.Sprint && Moving && Grounded;
            fovNow = Mathf.Lerp(fovNow, Fov + (sprinting ? 6 : 0) + (Hook.HasValue ? 10 : 0), Time.deltaTime * 6);
            Cam.fieldOfView = fovNow;
            if (!Game.I.InMenu)
            {
                if (ShotW > 0)
                {
                    Cam.transform.position = Vector3.Lerp(Head.position, ShotPos, ShotW);
                    Cam.transform.rotation = Quaternion.Slerp(Head.rotation, ShotRot, ShotW);
                }
                else
                {
                    Cam.transform.localPosition = Vector3.zero;
                    Cam.transform.localRotation = Quaternion.identity;
                }
            }
            if (Lamp)
            {
                bool deep = transform.position.y < -6;
                // a weak torch until you buy the real lamp, so the deep layers are never pitch black
                Lamp.enabled = Game.I.Has("lamp") ? Game.I.On("lamp") : deep;
                Lamp.intensity = Game.I.Has("lamp") ? 5 + Game.I.Lv("lamp") : 2.5f;
                Lamp.range = Game.I.Has("lamp") ? Game.I.Val("lamp") : 9;
            }
        }

        public Ray Aim => new Ray(Cam.transform.position, Cam.transform.forward);
    }
}
