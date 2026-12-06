using System.Collections;
using UnityEngine;
using UnityEngine.UIElements;

namespace LostEth
{
    /// <summary>The wallet opens: the balance counts up, the camera rises over the landfill, and the run's numbers are shown.</summary>
    public static class Ending
    {
        public static void Begin()
        {
            if (Game.I.Finished) return;
            Game.I.Finished = true;
            Game.I.Flags.Add("finished");
            Hud.I?.Quiet();
            Achievements.Check();
            Cine.Play(Scene());
        }
        static IEnumerator Scene()
        {
            var g = Game.I;
            var t = Terminal.I.transform;
            Sfx.Music("menu");
            yield return Cine.Look(t.position + t.forward * 1.6f + Vector3.up * 1.5f, t.position + Vector3.up * 1.3f, 1.4f);
            Sfx.Play("jackpot", 1);
            Fx.Burst(t.position + Vector3.up * 1.5f, 60);
            Fx.Coins(t.position + Vector3.up * 1.5f, 120);
            Hud.I.Flash(.6f);
            yield return Cine.Wait(2);
            var from = t.position + t.forward * 1.6f + Vector3.up * 1.5f;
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
            shown = null;
            UnityEngine.Cursor.lockState = CursorLockMode.Locked;
            UnityEngine.Cursor.visible = false;
        }
    }
}
