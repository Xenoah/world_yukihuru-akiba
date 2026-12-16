using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

namespace WinterDistrict
{
    // This component only sets the allowed impulse. The client handles Space,
    // VR bindings, accessibility preferences, ground checks and head collisions.
    [UdonBehaviourSyncMode(BehaviourSyncMode.None)]
    public class WinterJump : UdonSharpBehaviour
    {
        private int attempts;

        private void Start()
        {
            attempts = 0;
            ApplyLocalJump();
            SendCustomEventDelayedSeconds(nameof(ApplyLocalJump), 1f);
        }

        public override void OnPlayerJoined(VRCPlayerApi player)
        {
            if (Utilities.IsValid(player) && player.isLocal) Reapply();
        }

        public override void OnPlayerRespawn(VRCPlayerApi player)
        {
            if (Utilities.IsValid(player) && player.isLocal) Reapply();
        }

        private void Reapply()
        {
            attempts = 0;
            ApplyLocalJump();
            SendCustomEventDelayedFrames(nameof(ApplyLocalJump), 2);
        }

        public void ApplyLocalJump()
        {
            VRCPlayerApi local = Networking.LocalPlayer;
            if (Utilities.IsValid(local))
            {
                local.SetJumpImpulse(3f);
                return;
            }
            attempts++;
            if (attempts < 12) SendCustomEventDelayedSeconds(nameof(ApplyLocalJump), .5f);
        }
    }
}
