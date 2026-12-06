using System.Collections;
using UnityEngine;
using UnityEngine.UIElements;

namespace LostEth
{
    /// <summary>The wallet opens: the balance counts up, the camera rises over the landfill, and the run's numbers are shown.</summary>
    public static class Ending
    {
        /// <summary>True from the jackpot until the end card closes; achievement toasts wait for it.</summary>
        public static bool Playing;
        public static void Begin()
        {
            if (Game.I.Finished) return;
            Game.I.Finished = true;
            Playing = true;
            Game.I.Flags.Add("finished");
            Hud.I?.Quiet(); // achievements wait for the end card to close, so no toast hides behind the letterbox
            Cine.Play(Scene());
        }
        static IEnumerator Scene()
        {
            var g = Game.I;
            var t = Terminal.I.transform;
            Sfx.Music("menu");
            var cam = t.position + t.forward * 1.5f + Vector3.up * 1.45f;
            yield return Cine.Look(cam, t.position + Vector3.up * 1.22f, 1.4f);
            Terminal.I.Jackpot = true;
            Sfx.Play("jackpot", 1);
            // the burst comes from behind the monitor, so it frames the screen instead of hitting the lens
            var behind = t.position - t.forward * .5f + Vector3.up * 1.6f;
            Fx.Burst(behind, 60);
            Fx.Coins(behind, 90);
            Hud.I.Flash(.6f);
            yield return Cine.Wait(2);
            var from = cam;
            var to = new Vector3(0, 30, -44);
            yield return Cine.Over(7, k =>
                                   {
                                       var p = g.Player;
                                       float e = Mathf.SmoothStep(0, 1, k);
                                       p.ShotPos = Vector3.Lerp(from, to, e);
                                       p.ShotRot = Quaternion.Slerp(p.ShotRot, Quaternion.LookRotation(new Vector3(0, -6, 60) - p.ShotPos), .05f);
                                   });
            Show();
            while (shown != null) yield return null;
        }

        static VisualElement shown;
        static void Show()
        {
            var g = Game.I;
            UnityEngine.Cursor.lockState = CursorLockMode.None;
            UnityEngine.Cursor.visible = true;
            var v = Menus.I.Veil("endv");
            shown = v;
            Menus.I.Opened(v);
            var b = Menus.I.Box(v, "WALLET UNLOCKED", "endbox");
            b.Text("7,500 ETH", "big h");
            b.Text("Eight years, one landfill, and a cat called Nonce. You found it.", "s");
            var words = b.El("ptags endtags"); // the whole phrase, every tag gold
            for (int i = 0; i < 12; i++)
            {
                var t = words.El("row ptag got");
                t.Text($"{i + 1:00}", "ptn");
                t.Text(Game.Phrase[i], "ptw");
            }
            var grid = b.El("endgrid");
            void S(string k, string val)
            {
                var r = grid.El("row stat");
                r.Text(k, "sk");
                r.El("grow");
                r.Text(val, "sv h");
            }
            S("Play time", $"{(int)g.PlayTime / 3600}h {(int)g.PlayTime / 60 % 60:00}m");
            S("Pieces burned", Hud.Count((long)Stats.Get("burned")));
            S("Deepest point", $"{Stats.Get("deepest"):0.0} m");
            S("Scrap money earned", Hud.Money(g.Earned));
            S("Upgrades bought", Hud.Count((long)Stats.Get("upgrades")));
            S("Sticks read", Hud.Count((long)Stats.Get("read")));
            var r2 = b.El("row btns");
            var keep = r2.Button("Keep digging", "wide go h first", () =>
                                 {
                                     Close(v);
                                     Hud.I.Toast("The heap's still there. Everything you dig still pays.");
                                 });
            r2.Button("Main menu", "wide h", () =>
                      {
                          Close(v);
                          g.Save();
                          Menus.I.Title();
                      });
            Sfx.Play("achievement", 1);
            g.Save();
        }
        static void Close(VisualElement v)
        {
            Menus.I.Closed(v);
            v.RemoveFromHierarchy();
            if (Terminal.I) Terminal.I.Jackpot = false; // back to reading sticks
            Playing = false;
            Achievements.Check();
            shown = null;
            UnityEngine.Cursor.lockState = CursorLockMode.Locked;
            UnityEngine.Cursor.visible = false;
        }
    }
}
