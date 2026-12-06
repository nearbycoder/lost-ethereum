using UnityEngine;

namespace LostEth
{
    /// <summary>Screen shake, scaled by the player's setting.</summary>
    public static class Cam
    {
        public static float Amount, Scale = 1;
        public static void Shake(float a) => Amount = Mathf.Max(Amount, a * Scale);
        public static Vector3 Offset()
        {
            Amount = Mathf.MoveTowards(Amount, 0, Time.deltaTime * 1.8f);
            if (Amount <= 0) return Vector3.zero;
            float t = Time.time * 32;
            return new Vector3(Mathf.PerlinNoise(t, 0) - .5f, Mathf.PerlinNoise(0, t) - .5f, Mathf.PerlinNoise(t, t) - .5f) * Amount * Amount * 1.2f;
        }
    }
}
