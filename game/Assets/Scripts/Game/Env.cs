using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace LostEth
{
    /// <summary>Light, fog and music: golden late afternoon up on the deck, darker and hazier the deeper you dig.</summary>
    public class Env : MonoBehaviour
    {
        public Light sun;
        public Texture2D noise;
        public Volume volume;
        float deep;
        string music;
        static readonly Color fogTop = new Color(.80f, .58f, .54f), fogDeep = new Color(.2f, .17f, .24f);
        void OnEnable()
        {
            Shader.SetGlobalTexture("_LNoise", noise);
            Shader.SetGlobalVector("_LWind", new Vector4(.8f, .6f, 1, 0));
        }
        void LateUpdate()
        {
            var cam = Camera.main;
            if (!cam) return;
            float y = cam.transform.position.y;
            float k = Mathf.Clamp01((-y - 3) / 24);
            deep = Mathf.MoveTowards(deep, k, Time.deltaTime);
            Shader.SetGlobalFloat("_LDeep", deep);
            if (sun) sun.intensity = Mathf.Lerp(1.4f, 1.0f, deep);
            RenderSettings.fogColor = Color.Lerp(fogTop, fogDeep, deep);
            RenderSettings.fogDensity = Mathf.Lerp(.0045f, .016f, deep);
            RenderSettings.ambientSkyColor = Color.Lerp(new Color(.54f, .49f, .76f), new Color(.38f, .36f, .52f), deep);
            RenderSettings.ambientEquatorColor = Color.Lerp(new Color(.64f, .50f, .50f), new Color(.34f, .3f, .36f), deep);
            RenderSettings.ambientGroundColor = Color.Lerp(new Color(.32f, .26f, .26f), new Color(.16f, .14f, .16f), deep);
            var urp = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            Post.Apply(volume, sun, null);
            var g = Game.I;
            if (!g || g.InMenu || Cine.Playing) return;
            string want = y < -9 ? "deep" : "deck";
            if (want != music)
            {
                music = want;
                Sfx.Music(want);
            }
        }
    }
}
