using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

namespace WinterDistrict
{
    [UdonBehaviourSyncMode(BehaviourSyncMode.None)]
    public class WinterSound : UdonSharpBehaviour
    {
        private AudioSource rail;
        private AudioSource platform;
        private AudioSource score;
        private Material train;
        private AudioSource[] music;
        private Vector4[] rooms;
        private Vector2[] sizes;
        private int activeShop = -1;
        private float nextProbe;
        private float nextSeek;
        private float railGain = .32f;
        private float echoGain = .18f;
        private float scoreGain = .16f;

        private void Link(int i, string node, float x, float z, float dx, float dz, float width, float depth)
        {
            music[i] = GameObject.Find(node).GetComponent<AudioSource>();
            rooms[i] = new Vector4(x, z, dx, dz);
            sizes[i] = new Vector2(width, depth);
        }

        private void Start()
        {
            rail = GameObject.Find("RailResonance").GetComponent<AudioSource>();
            platform = GameObject.Find("PlatformResonance").GetComponent<AudioSource>();
            score = GameObject.Find("Score").GetComponent<AudioSource>();
            train = GameObject.Find("NightTrain").GetComponent<MeshRenderer>().material;
            // GENERATED:ROOMS
            music = new AudioSource[12];
            rooms = new Vector4[12];
            sizes = new Vector2[12];
            Link(0, "CounterMusic012", -61.5045f, 2.7485f, 0.99552952f, -0.09445095f, 9.8f, 10.4f);
            Link(1, "CounterMusic043", -33.325f, 41.398f, 0.0948825f, 0.99548848f, 9.8f, 12.7f);
            Link(2, "CounterMusic046", 37.101f, -3.0605f, 0.0092493f, 0.99995722f, 9.8f, 9.3f);
            Link(3, "CounterMusic057", -48.5115f, 42.0635f, 0.05769824f, 0.99833407f, 9.8f, 11.7f);
            Link(4, "CounterMusic098", 98.150652f, -3.538783f, 0.02066207f, 0.99978652f, 9.8f, 7.75f);
            Link(5, "CounterMusic106", 65.001f, 42.371f, 0.10038951f, 0.99494821f, 9.8f, 13f);
            Link(6, "CounterMusic183", -11.3955f, 46.42f, -0.99680555f, 0.07986677f, 9.8f, 12.5f);
            Link(7, "CounterMusic191", 20.9645f, -29.388f, 0.99845986f, -0.05547884f, 9.8f, 11.7f);
            Link(8, "CounterMusic200", 96.5755f, -21.825f, -0.02050982f, -0.99978965f, 9.8f, 11.7f);
            Link(9, "CounterMusic204", -51.799f, 17.5945f, -0.10573212f, -0.99439465f, 9.8f, 7.4f);
            Link(10, "CounterMusic224", 53.987f, -3.33f, 0.02829493f, 0.99959962f, 7.523453f, 8.15f);
            Link(11, "CounterMusic247", -28.62f, -6.7525f, 0.10809618f, 0.99414044f, 9.8f, 12.4f);
            // END:ROOMS
        }

        // Exact eastward displacement in metres, using the PCM playback head as
        // the master clock. Identical braking and departure curves in City.shader.
        private float DistanceAt(float t)
        {
            if (t < 20f) return 14f * t;
            if (t < 36f) return 392f - .4375f * (36f - t) * (36f - t);
            if (t <= 44f) return 392f;
            return 392f + .4375f * (t - 44f) * (t - 44f);
        }

        private int RoomAt(Vector3 p)
        {
            if (p.y > 4.35f || p.y < -.5f) return -1;
            for (int i = 0; i < rooms.Length; i++)
            {
                Vector4 r = rooms[i];
                float x = p.x - r.x;
                float z = p.z - r.y;
                float depth = x * r.z + z * r.w;
                if (depth < .08f || depth > sizes[i].y) continue;
                float across = x * r.w - z * r.z;
                if (Mathf.Abs(across) > sizes[i].x * .5f) continue;
                // The southwest electronics bay has a recessed rear wall.
                if (i == 0 && depth > 4.1f && across < -3.7f) continue;
                return i;
            }
            return -1;
        }

        private void Probe(Vector3 listener)
        {
            int next = RoomAt(listener);
            if (next != activeShop)
            {
                if (activeShop >= 0) music[activeShop].volume = 0f;
                activeShop = next;
            }
            bool indoors = activeShop >= 0;
            bool onPlatform = listener.y > 7f && listener.x > 106f && listener.z > -12f && listener.z < 24f;
            scoreGain = indoors ? .022f : onPlatform ? .065f : .16f;
            // The default layer contains the building shells, station barriers
            // and platform. No avatars or triggers should muffle the rail mix.
            bool covered = Physics.Linecast(listener, rail.transform.position, 1, QueryTriggerInteraction.Ignore);
            bool underDeck = listener.y < 6f && listener.x > 106f && listener.z > -12f && listener.z < 24f;
            railGain = .32f * (covered ? .44f : 1f) * (indoors ? .40f : 1f) * (underDeck ? .60f : 1f);
            echoGain = .18f * (listener.y >= 7.5f ? 1f : underDeck ? .13f : .35f);
        }

        private void Update()
        {
            VRCPlayerApi local = Networking.LocalPlayer;
            if (!Utilities.IsValid(local) || !Utilities.IsValid(rail) || !Utilities.IsValid(train)) return;
            Vector3 ear = local.GetTrackingData(VRCPlayerApi.TrackingDataType.Head).position;
            if (!rail.isPlaying) rail.Play();
            float time = rail.timeSamples / (float)rail.clip.frequency;
            train.SetFloat("_InspectionTime", time);
            float distance = DistanceAt(time);
            // Keep the closest sounding point on the 3-car consist. This removes
            // implausible hard left/right panning while a carriage is alongside.
            float x = -246.211f + distance;
            float z = 47.721f - .103f * distance;
            float along = Mathf.Clamp(((ear.x-x) - .103f*(ear.z-z))/1.010609f, -22f, 22f);
            rail.transform.position = new Vector3(x+along, 8.12f, z-.103f*along);
            if (Time.time >= nextProbe)
            {
                Probe(ear);
                nextProbe = Time.time + .10f;
            }
            if (Time.time >= nextSeek)
            {
                if (!platform.isPlaying) platform.Play();
                float delay = Mathf.Abs(platform.timeSamples / (float)platform.clip.frequency - time);
                if (delay > .035f && delay < 59.965f)
                    platform.timeSamples = Mathf.Min(rail.timeSamples, platform.clip.samples - 1);
                nextSeek = Time.time + .5f;
            }
            float blend = Mathf.Min(1f, Time.deltaTime * 6f);
            rail.volume = Mathf.Lerp(rail.volume, railGain, blend);
            platform.volume = Mathf.Lerp(platform.volume, echoGain, blend);
            score.volume = Mathf.Lerp(score.volume, scoreGain, blend);
            if (activeShop >= 0)
            {
                AudioSource musicSource = music[activeShop];
                musicSource.volume = Mathf.Lerp(musicSource.volume, .23f, blend);
            }
        }
    }
}
