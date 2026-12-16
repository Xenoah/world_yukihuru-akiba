using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

namespace WinterDistrict.R7
{
    // One observer per client. Every eye, mirror and secondary camera reads
    // the same world-space feet; there is no per-pass distance calculation.
    [UdonBehaviourSyncMode(BehaviourSyncMode.None)]
    public class CrowdObserver : UdonSharpBehaviour
    {
        [HideInInspector] public MeshRenderer[] batches;
        [Range(0f, 1f)] public float density = 1f;

        private Material live;
        private float applied = -1f;

        private void Start()
        {
            Refresh();
        }

        public override void PostLateUpdate()
        {
            // Retry on delayed startup, player rejoin, teleport and respawn.
            Refresh();
        }

        private void Refresh()
        {
            if (!Utilities.IsValid(live))
            {
                if (batches == null || batches.Length == 0 || !Utilities.IsValid(batches[0])) return;

                // Renderer.material gives us one runtime copy. Bind this same
                // instance to all other batches, leaving the project .mat alone.
                live = batches[0].material;
                if (!Utilities.IsValid(live)) return;
                for (int i = 1; i < batches.Length; i++)
                    if (Utilities.IsValid(batches[i])) batches[i].sharedMaterial = live;
                applied = -1f;
            }

            if (applied != density)
            {
                applied = density;
                live.SetFloat("_Density", density);
                for (int i = 0; i < batches.Length; i++)
                    if (Utilities.IsValid(batches[i])) batches[i].enabled = density > 0f;
            }

            if (density <= 0f) return;
            VRCPlayerApi player = Networking.LocalPlayer;
            if (Utilities.IsValid(player))
            {
                Vector3 p = player.GetPosition();
                live.SetVector("_LocalFeet", new Vector4(p.x, p.y, p.z, 1f));
            }
            else
            {
                // The shader's preview fallback is used only before a local
                // player exists; never treat the district origin as a player.
                live.SetVector("_LocalFeet", new Vector4(0f, 0f, 0f, 0f));
            }
        }
    }
}
