using System.Linq;
using UnityEngine;

namespace LostEth
{
    /// <summary>
    /// Nonce, the landfill cat. She wanders the deck, follows you about, can be petted, and loves cat food. Fed five tins,
    /// she brings you something she found. She meows when a golden piece is nearby.
    /// </summary>
    public class Cat : Usable
    {
        float shinyT = -999;
        int shinyN;
        public static Cat I;
        public Transform Body, Head, Tail;
        public Transform Home;
        Vector3 target;
        float think, speed, sit, purr, meowT, hop;
        bool follow;
        Quaternion headRest = Quaternion.identity, tailRest = Quaternion.identity, look = Quaternion.identity;

        void Awake() => I = this;
        void Start()
        {
            target = transform.position;
            // the model's parts come in with their own rest rotations; the head turn and tail wag go on top of those
            if (Head) headRest = Head.localRotation;
            if (Tail) tailRest = Tail.localRotation;
        }
        /// <summary>Turns a part by q, given in the cat's own frame, on top of its rest pose.</summary>
        void Pose(Transform part, Quaternion rest, Quaternion q)
        {
            var cat = transform.rotation;
            part.rotation = cat * q * Quaternion.Inverse(cat) * (part.parent.rotation * rest);
        }

        public override string Prompt
        {
            get {
                var h = Tools.I ? Tools.I.Held : null;
                if (h && h.def.Has(Tag.CatFood)) return "[E] Feed Nonce";
                int food = Game.I.CountFinds(d => d != null && d.Has(Tag.CatFood));
                if (food > 0) return $"[E] Feed Nonce ({food} tin{(food > 1 ? "s" : "")} in your backpack and the tray)";
                return "[E] Pet Nonce";
            }
        }
        public override void Use()
        {
            var h = Tools.I.Held;
            if (h && h.def.Has(Tag.CatFood))
            {
                Tools.I.Drop(false);
                Loose.I.Release(h);
                Feed();
            }
            else if (Game.I.TakeFind(d => d != null && d.Has(Tag.CatFood)) != null)
            {
                Game.I.Poke();
                Feed();
            }
            else
            {
                purr = 2.5f;
                sit = 3;
                speed = 0;
                Sfx.Play("purr", .7f, transform.position);
                Fx.Hearts(transform.position + Vector3.up * .5f);
                Game.I.Flags.Add("petted");
                Achievements.Check();
            }
        }
        void Feed()
        {
            Game.I.CatFed++;
            sit = 4;
            speed = 0;
            purr = 3;
            Sfx.Play("nom", .8f, transform.position);
            Fx.Hearts(transform.position + Vector3.up * .5f);
            int n = Game.I.CatFed;
            if (n == 5 && !Game.I.Words[Game.WordFrom("cat")])
            {
                Hud.I?.Toast("Nonce drops something at your feet: a soggy note with a seed word on it!", "cat");
                Game.I.Word(Game.WordFrom("cat"));
            }
            else if (n == 3 && !Game.I.Flags.Contains("shelter"))
            {
                Game.I.Flags.Add("shelter");
                Hud.I?.Toast("Nonce has moved into her house. A happy cat: +5% to all earnings.", "cat");
            }
            else if (n == 12 && !Game.I.Flags.Contains("kitten"))
            {
                Game.I.Flags.Add("kitten");
                Hud.I?.Toast("Nonce had a kitten! Another +5% to all earnings.", "cat");
            }
            else if (n > 12 && n % 8 == 0)
            {
                // a well-fed cat goes hunting in the heap and brings you presents
                if (Random.value < .45f)
                {
                    Game.I.Keys++;
                    Hud.I?.Toast("Nonce drops a present at your feet: a key! It opens a safe.", "cat");
                }
                else
                {
                    double pay = Game.I.Windfall(30, 120);
                    Game.I.Earn(pay, transform.position + Vector3.up * .4f, "cat");
                    Hud.I?.Toast($"Nonce drops a present at your feet: an old gold coin worth {Hud.Money(pay)}.", "cat");
                }
                Fx.Coins(transform.position + Vector3.up * .4f, 10);
                Sfx.Play("coins", .6f, transform.position);
            }
            else Hud.I?.Toast(n > 12 ? $"Nonce gobbles it up. {8 - n % 8} more and she'll bring you something." : $"Nonce gobbles it up. ({n} tin{(n == 1 ? "" : "s")} so far)", "cat");
            Achievements.Check();
            Game.I.Poke();
        }

        /// <summary>Where Nonce sits for the title screen.</summary>
        public static Vector3? Perch;
        public static float PerchYaw;
        void Update()
        {
            if (Game.I && Game.I.InMenu && Perch.HasValue)
            {
                // posing for the title screen: sat on the edge of the deck, tail swishing, looking about
                float u = Time.unscaledTime;
                transform.SetPositionAndRotation(Perch.Value, Quaternion.Euler(0, PerchYaw, 0));
                if (Body) Body.localPosition = new Vector3(0, -.05f, 0);
                if (Tail) Pose(Tail, tailRest, Quaternion.Euler(Mathf.Sin(u * 2.3f) * 14, Mathf.Sin(u * 1.7f) * 25, 0));
                if (Head) Pose(Head, headRest, Quaternion.Euler(-6 + Mathf.Sin(u * .7f) * 4, Mathf.Sin(u * .35f) * 35, 0));
                return;
            }
            if (!Game.I || Game.I.InMenu || !Game.I.Player) return;
            float dt = Time.deltaTime;
            var me = Game.I.Player.transform.position;
            think -= dt;
            sit -= dt;
            purr -= dt;
            if (purr > 0) Sfx.Loop("purr_loop", .4f);
            if (think < 0)
            {
                think = Random.Range(3f, 7f);
                follow = World.OnDeck(me) && Random.value < .6f;
                if (follow) target = me + Random.insideUnitSphere.Flat() * 2.2f;
                else if (Home && Random.value < .4f) target = Home.position + Home.forward * 1.2f;
                else target = transform.position + Random.insideUnitSphere.Flat() * 5;
                target.x = Mathf.Clamp(target.x, -World.DeckHalf + 3, World.DeckHalf - 3);
                target.z = Mathf.Clamp(target.z, World.DeckBack + 3, World.DeckFront - 1.5f);
                target.y = 0;
            }
            var to = target - transform.position;
            to.y = 0;
            float want = sit > 0 || to.magnitude < .4f ? 0 : to.magnitude > 4 ? 2.6f : 1.1f;
            speed = Mathf.MoveTowards(speed, want, dt * 4);
            if (speed > .01f)
            {
                transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(to), dt * 5);
                transform.position += transform.forward * speed * dt;
            }
            hop += dt * speed * 9;
            if (Body) Body.localPosition = new Vector3(0, Mathf.Abs(Mathf.Sin(hop)) * .025f * Mathf.Min(1, speed) - (sit > 0 ? .05f : 0), 0);
            if (Tail) Pose(Tail, tailRest, Quaternion.Euler(Mathf.Sin(Time.time * (purr > 0 ? 7 : 2.3f)) * 14, Mathf.Sin(Time.time * 1.7f) * 25, 0));
            if (Head)
            {
                // watch the player when they're close, turning the head at most 50 degrees from where the body points
                var gaze = me + Vector3.up * 1.5f - Head.position;
                var aim = gaze.magnitude < 6 ? Quaternion.Inverse(transform.rotation) * Quaternion.LookRotation(gaze) : Quaternion.identity;
                look = Quaternion.Slerp(look, Quaternion.RotateTowards(Quaternion.identity, aim, 50), dt * 4);
                Pose(Head, headRest, look);
            }
            // she can smell gold
            meowT -= dt;
            if (meowT < 0)
            {
                meowT = Random.Range(10f, 25f);
                bool gold = false;
                foreach (var p in Loose.I.All)
                    if (p.gold && (p.transform.position - transform.position).sqrMagnitude < 64)
                    {
                        gold = true;
                        break;
                    }
                if (gold || Random.value < .3f) Sfx.Play("meow", gold ? .8f : .5f, transform.position, Random.Range(.95f, 1.15f));
                if (gold && Time.time - shinyT > 120 && shinyN < 5)
                {
                    shinyT = Time.time;
                    shinyN++;
                    Hud.I?.Toast("Nonce meows: something shiny is close by.", "cat");
                }
            }
        }

        public string Save() => null;
        public void Load(string s)
        {
            if (Home) transform.position = Home.position + Home.forward * 1.2f;
        }
    }

    public static class Vec
    {
        public static Vector3 Flat(this Vector3 v) => new Vector3(v.x, 0, v.z);
    }
}
