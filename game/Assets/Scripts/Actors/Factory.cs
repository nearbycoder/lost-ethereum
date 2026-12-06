using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace LostEth
{
    /// <summary>Build mode and the factory. Not part of this version yet: the tab is hidden in the Exchange.</summary>
    public class Factory : MonoBehaviour
    {
        public static Factory I;
        void Awake() => I = this;
        public string Save() => null;
        public void Load(string s) { }
    }
}
