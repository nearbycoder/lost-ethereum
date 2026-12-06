using System.Collections.Generic;
using UnityEngine;

namespace LostEth
{
    /// <summary>Shared assets and layers, loaded once.</summary>
    public static class Refs
    {
        static readonly Dictionary<string, Material> mats = new Dictionary<string, Material>();
        public static Material Mat(string n)
        {
            if (!mats.TryGetValue(n, out var m)) mats[n] = m = Resources.Load<Material>("Mats/" + n);
            return m;
        }
        public const int Default = 0, Pieces = 8, Player = 9, Held = 10, Deck = 11;
        public static int SolidMask => (1 << Default) | (1 << Deck);
        public static int AimMask => (1 << Default) | (1 << Deck) | (1 << Pieces);
        static PhysicsMaterial rubble, slick;
        public static PhysicsMaterial Rubble => rubble ??= new PhysicsMaterial("rubble") { dynamicFriction = .7f, staticFriction = .85f, bounciness = .05f };
        public static PhysicsMaterial Slick => slick ??= new PhysicsMaterial("slick") { dynamicFriction = .35f, staticFriction = .45f, bounciness = .15f };
        public static bool HeapShadows = true;
        static Mesh cube;
        public static Mesh Cube
        {
            get {
                if (!cube)
                {
                    var g = GameObject.CreatePrimitive(PrimitiveType.Cube);
                    cube = g.GetComponent<MeshFilter>().sharedMesh;
                    Object.Destroy(g);
                }
                return cube;
            }
        }
        /// <summary>Meshes for every piece of scrap, made by the editor from the Blender models.</summary>
        public static void LoadPieces()
        {
            foreach (var d in Defs.All)
            {
                if (d.Mesh) continue;
                d.Mesh = Resources.Load<Mesh>("Pieces/" + d.mesh);
                d.MeshMid = Resources.Load<Mesh>("Pieces/" + d.mesh + "_mid") ?? d.Mesh;
                d.MeshFar = Resources.Load<Mesh>("Pieces/" + d.mesh + "_far") ?? d.MeshMid;
                if (d.Mesh) d.Box = d.Mesh.bounds;
                else
                {
                    Debug.LogWarning("No mesh for " + d.mesh);
                    d.Mesh = d.MeshMid = d.MeshFar = Cube;
                    d.Box = new Bounds(Vector3.zero, Vector3.one * .3f);
                }
            }
        }
    }
}
