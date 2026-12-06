using UnityEngine;

namespace LostEth
{
    /// <summary>Fixed places in the world.</summary>
    public static class World
    {
        /// <summary>Where a new game starts: on the deck, facing the heap.</summary>
        public static readonly Vector3 Spawn = new Vector3(1.2f, .1f, -.6f);
        public const float SpawnYaw = 192;
        /// <summary>Where anything that falls out of the world comes back.</summary>
        public static Vector3 Rescue => new Vector3(Random.Range(-4f, 4f), 1.5f, -12);
        public const float DeckY = 0;
        public const float DeckBack = -34, DeckFront = 2, DeckHalf = 44;
        public static bool OnDeck(Vector3 p) => p.z < DeckFront && p.z > DeckBack && Mathf.Abs(p.x) < DeckHalf && p.y > -1;
    }
}
