using UnityEngine;

namespace LostEth
{
    /// <summary>First thing to run: loads the piece meshes and lays out a heap for the title screen to show.</summary>
    [DefaultExecutionOrder(-100)]
    public class Boot : MonoBehaviour
    {
        void Awake()
        {
            Refs.LoadPieces();
            QualitySettings.vSyncCount = 1;
            Physics.defaultSolverIterations = 6;
            Physics.sleepThreshold = .02f;
        }
        void Start()
        {
            if (Heap.I) Heap.I.Generate(20160730);
        }
    }
}
