using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
#if WINTER_WORLDS && WINTER_BASE
using VRC.SDK3.Components;
using VRC.SDKBase;
#endif

namespace WinterDistrict {
    // Runs only by explicit menu selection in a licensed Unity Editor. No publishing API calls.
    public static class Proof {
#if WINTER_WORLDS && WINTER_BASE
        const string SceneFile="Assets/City/Scenes/City.unity";
        [Serializable] public class Point {
            public float x,y,z;
            public Vector3 ToWorld(){return new Vector3(x,y,z);}
        }
        [Serializable] public class PathSegment { public string kind; public Point[] points; }
        [Serializable] public class View { public string name; public Point eye,target; public float fov,floor,seconds; }
        [Serializable] public class Walk { public Point[] route,shops; public PathSegment[] legs; public View[] views; }
        [Serializable] public class Result {
            public string unity,scene;
            public int meshes,spawnFloors,waypoints,boxes,spatialAudio,legs,groundChecks;
            public float walkedMetres,maxStep,stationPeak;
            public int stationSamples,ascendingSteps,descendingSteps,retailPaths,cafePaths,northernLegs,crossLaneLegs;
            public float northernMetres,crossLaneMetres;
            public long renderedTriangles;
            public int walkers,storeSpeakers,jumpClearanceChecks;
            public long jumpProgramBytes,soundProgramBytes;
            public bool train,snow,guide,reflection;
        }
        static void Require(bool pass,string problem) {
            if (!pass) throw new InvalidOperationException(problem);
        }
        [MenuItem("Winter/0. Open and audit")]
        public static void OpenAndAudit(){
            Open();
            if(SceneManager.GetActiveScene().path==SceneFile) Validate();
        }
        [MenuItem("Winter/1. Open district")]
        public static void Open(){
            if (SceneManager.GetActiveScene().path!=SceneFile && EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                EditorSceneManager.OpenScene(SceneFile);
        }
        static Vector3 VerifyStandingSpace(Vector3 position,string marker) {
            RaycastHit hit;
            Require(Physics.Raycast(position + Vector3.up*.64f, Vector3.down, out hit, 1.26f, 1, QueryTriggerInteraction.Ignore),marker+" has no walkable floor");
            Require(hit.normal.y>.8f,marker+" floor is too steep");
            var clear=hit.point + Vector3.up*.465f;
            Require(!Physics.CheckCapsule(clear,hit.point + Vector3.up*1.50f,.30f,1,QueryTriggerInteraction.Ignore),marker+" overlaps a standing avatar's capsule");
            return hit.point;
        }
        static void VerifyPath(PathSegment path,Result report) {
            var first=path.points.First();
            Vector3 a=first.ToWorld();
            Vector3 last=VerifyStandingSpace(a,"Leg start");
            bool raised=path.kind=="station" || path.kind=="return";
            if(path.kind=="retail")report.retailPaths++;
            if(path.kind=="cafe")report.cafePaths++;
            if(path.kind=="junk")report.northernLegs++;
            if(path.kind=="cut")report.crossLaneLegs++;
            foreach(var p in path.points.Skip(1)){
                Vector3 b=p.ToWorld();
                var steps=Mathf.Max(1,Mathf.CeilToInt(Vector3.Distance(a,b)/(raised ? .04f : .08f)));
                for(int j=1;j<=steps;j++){
                    var foot=VerifyStandingSpace(Vector3.Lerp(a,b,(float)j/steps),path.kind+" "+report.legs+" sample "+report.groundChecks);
                    // At a 3 m/s impulse under the configured gravity, rise is
                    // 0.459 m. Test the swept upper part of a 1.80 m capsule.
                    Require(!Physics.CheckCapsule(foot+Vector3.up*1.50f,foot+Vector3.up*1.959f,.30f,1,QueryTriggerInteraction.Ignore),
                            "Low jump clearance on "+path.kind+" at "+foot);
                    report.jumpClearanceChecks++;
                    var delta=foot-last;
                    report.maxStep=Mathf.Max(report.maxStep,Mathf.Abs(delta.y));
                    Require(Mathf.Abs(delta.y)<=.161f,"Step exceeds 16 cm at "+foot);
                    if(raised){
                        report.stationSamples++;
                        report.stationPeak=Mathf.Max(report.stationPeak,foot.y);
                        if(path.kind=="station" && delta.y>.13f)report.ascendingSteps++;
                        if(path.kind=="return" && delta.y<-.13f)report.descendingSteps++;
                    }
                    if(delta.sqrMagnitude>.000001f){
                        Require(!Physics.CapsuleCast(last+Vector3.up*.465f,last+Vector3.up*1.50f,.30f,delta.normalized,delta.magnitude,1,QueryTriggerInteraction.Ignore),"Obstruction en route at "+foot);
                        report.walkedMetres+=delta.magnitude;
                        if(path.kind=="junk")report.northernMetres+=delta.magnitude;
                        if(path.kind=="cut")report.crossLaneMetres+=delta.magnitude;
                    }
                    report.groundChecks++;
                    last=foot;
                }
                a=b;
            }
            report.legs++;
        }
        static long VerifyProgram(string name){
            var host=GameObject.Find(name);
            Require(host,"Missing local behaviour "+name);
            var behaviours=host.GetComponents<MonoBehaviour>();
            Require(behaviours.All(b=>b),"Missing script on "+name);
            var udon=behaviours.SingleOrDefault(b=>b.GetType().FullName=="VRC.Udon.UdonBehaviour");
            var proxy=behaviours.SingleOrDefault(b=>b.GetType().FullName=="WinterDistrict."+name);
            Require(udon && proxy && udon.enabled && proxy.enabled,"Check SDK and UdonSharp installation for "+name);
            var backing=new SerializedObject(proxy).FindProperty("_udonSharpBackingUdonBehaviour");
            Require(backing!=null && backing.objectReferenceValue==udon,"UdonSharp backing mismatch for "+name);
            var state=new SerializedObject(udon);
            var source=state.FindProperty("programSource").objectReferenceValue;
            Require(source && AssetDatabase.GetAssetPath(source)=="Assets/City/Runtime/"+name+".asset","Missing program source for "+name);
            var compiled=state.FindProperty("serializedProgramAsset").objectReferenceValue;
            Require(compiled,"Wait for UdonSharp compile, reopen the city and check "+name);
            long bytes=Convert.ToInt64(udon.GetType().GetProperty("ProgramSize").GetValue(udon));
            Require(bytes>0,"No generated Udon bytecode. Compile all UdonSharp scripts and check "+name);
            return bytes;
        }
        [MenuItem("Winter/2. Validate project")]
        public static void Validate(){
            Require(Application.unityVersion=="2022.3.22f1","Use Unity 2022.3.22f1");
            Require(SceneManager.GetActiveScene().path==SceneFile,"Open City.unity first");
            Require(GraphicsSettings.defaultRenderPipeline==null && QualitySettings.renderPipeline==null, "Enable Built-in rendering");
            Require(PlayerSettings.colorSpace==ColorSpace.Linear,"Linear light required");
            Require(RenderSettings.skybox && RenderSettings.skybox.shader && !ShaderUtil.ShaderHasError(RenderSettings.skybox.shader),"Missing sky shader");
            var report=new Result {unity=Application.unityVersion,scene=SceneFile};
            var descriptors=UnityEngine.Object.FindObjectsOfType<VRCSceneDescriptor>();
            Require(descriptors.Length==1,"Missing or duplicate descriptor");
            var desc=descriptors[0];
            Require(desc.ReferenceCamera && desc.ReferenceCamera.GetComponent<Camera>() && !desc.ReferenceCamera.GetComponent<Camera>().enabled,"Reference camera must be disabled");
            Require(desc.spawns.Length==4,"Four spawns expected");
            report.jumpProgramBytes=VerifyProgram("WinterJump");
            report.soundProgramBytes=VerifyProgram("WinterSound");
            Physics.SyncTransforms();
            foreach(var spawn in desc.spawns){
                Require(spawn!=null,"Missing spawn");
                VerifyStandingSpace(spawn.position,spawn.name);
                report.spawnFloors++;
            }
            var walk=JsonUtility.FromJson<Walk>(File.ReadAllText("Assets/City/Editor/Waypoints.json"));
            foreach(var leg in walk.legs)VerifyPath(leg,report);
            Require(report.stationSamples>0 && Mathf.Abs(report.stationPeak-8.28f)<.03f,"No continuous route to the platform");
            Require(report.retailPaths>=16,"Interior routes missing");
            if(GameObject.Find("StreetFloorNorth")){
                Require(report.northernLegs>0 && report.northernMetres>0,"Northern route missing");
                Require(report.crossLaneLegs>0 && report.crossLaneMetres>0,"Northern cross lane missing");
                Require(GameObject.Find("StreetFloorNorth").GetComponent<BoxCollider>(),"Missing northern walkable floor");
            }
            foreach(var point in walk.route.Concat(walk.shops)){
                VerifyStandingSpace(point.ToWorld(),"Waypoint "+report.waypoints);
                report.waypoints++;
            }
            foreach(var mf in UnityEngine.Object.FindObjectsOfType<MeshFilter>()){
                var mesh=mf.sharedMesh;
                Require(mesh && mesh.vertexCount>0 && mesh.subMeshCount==1,"Missing or corrupt mesh "+mf.name);
                Require(mesh.HasVertexAttribute(VertexAttribute.TexCoord0) && mesh.HasVertexAttribute(VertexAttribute.TexCoord1),"Missing UV/colour data "+mf.name);
                var material=mf.GetComponent<MeshRenderer>().sharedMaterial;
                Require(material && material.shader && !ShaderUtil.ShaderHasError(material.shader),"Shader or material import failed "+mf.name);
                if (material.name=="train")report.train=material.GetVector("_Travel").w>0;
                if (material.name=="flurry")report.snow=true;
                if (material.name=="reflection")report.reflection=material.GetTexture("_Grain") && material.mainTexture;
                if (material.name=="board")report.guide=material.mainTexture!=null;
                if (material.name=="print"||material.name=="asphalt")Require(material.mainTexture!=null,"Missing texture "+material.name);
                if (material.shader.name=="Winter/City")Require(material.GetTexture("_Field") && material.GetTexture("_UpperField"),"Ground or platform lighting field missing");
                if(mf.name.StartsWith("Commuter_")){
                    Require(!mf.GetComponent<Collider>() && mesh.HasVertexAttribute(VertexAttribute.TexCoord2) && material.GetFloat("_Mode")==6,
                            "Check commuter geometry "+mf.name);
                    report.walkers++;
                }
                report.meshes++;
                report.renderedTriangles+=mesh.GetIndexCount(0)/3;
            }
            Require(report.train && report.snow && report.guide && report.reflection,"Train, snow, reflection or source board not found");
            foreach(var mc in UnityEngine.Object.FindObjectsOfType<MeshCollider>())
                Require(mc.sharedMesh && !mc.isTrigger,"Invalid facade collider");
            report.boxes=UnityEngine.Object.FindObjectsOfType<BoxCollider>().Length;
            foreach(var a in UnityEngine.Object.FindObjectsOfType<AudioSource>()){
                Require(a.clip!=null && a.playOnAwake && a.loop,"Audio invalid "+a.name);
                if(a.spatialBlend>.5f)report.spatialAudio++;
                if(a.name.StartsWith("CounterMusic")){
                    Require(a.spatialBlend>.95f && a.maxDistance<=8.51f && a.minDistance>0f,"Check local speaker "+a.name);
                    report.storeSpeakers++;
                }
                if(a.name=="RailResonance" || a.name=="PlatformResonance")
                    Require(Mathf.Abs(a.clip.length-60)<.05f && a.dopplerLevel==0,"Rail phase mismatch");
            }
            Require(report.walkers==11 && report.storeSpeakers==12,"Expected 11 commuters and 12 shop speakers");
            Require(report.spatialAudio>0,"Spatial audio absent");
            Directory.CreateDirectory("Validation");
            File.WriteAllText("Validation/editor.json",JsonUtility.ToJson(report,true));
            Debug.Log("District validation passed. Proceed to ClientSim and SDK Build & Test.");
        }
        [Serializable] class PlayState {
            public Vector3 position,railEmitter;
            public float jumpImpulse,railTime,platformTime,visualTime,drift;
            public string music;
            public int audible;
        }

        [MenuItem("Winter/5. Check local player in ClientSim")]
        public static void CheckLocal(){
            Require(EditorApplication.isPlaying,"Start ClientSim first");
            var player=Networking.LocalPlayer;
            Require(Utilities.IsValid(player),"Wait for the ClientSim local player");
            var state=new PlayState {position=player.GetPosition(),jumpImpulse=player.GetJumpImpulse()};
            var rail=GameObject.Find("RailResonance").GetComponent<AudioSource>();
            var echo=GameObject.Find("PlatformResonance").GetComponent<AudioSource>();
            state.railTime=rail.timeSamples/(float)rail.clip.frequency;
            state.platformTime=echo.timeSamples/(float)echo.clip.frequency;
            state.railEmitter=rail.transform.position;
            state.visualTime=GameObject.Find("NightTrain").GetComponent<MeshRenderer>().sharedMaterial.GetFloat("_InspectionTime");
            state.drift=Mathf.Abs(Mathf.DeltaAngle(state.railTime*6,state.visualTime*6))/6;
            foreach(var src in UnityEngine.Object.FindObjectsOfType<AudioSource>()){
                if(!src.name.StartsWith("CounterMusic") || src.volume<.001f)continue;
                state.audible++;
                state.music=src.name+" "+src.clip.name;
            }
            Directory.CreateDirectory("Validation");
            File.WriteAllText("Validation/local.json",JsonUtility.ToJson(state,true));
            Require(Mathf.Abs(state.jumpImpulse-3f)<.01f,"Check local jump impulse");
            Require(state.audible<=1,"Overlapping store music");
            Require(state.visualTime>=0 && rail.isPlaying && echo.isPlaying && state.drift<.25f,"Check motion and audio clock");
            Debug.Log("ClientSim local snapshot recorded in Validation/local.json");
        }

        [MenuItem("Winter/3. Capture spawn (Editor)")]
        public static void Capture(){CaptureViews(false);}
        [MenuItem("Winter/4. Capture district and station (Editor)")]
        public static void CaptureDistrict(){CaptureViews(true);}
        static void CaptureViews(bool district){
            Validate();
            var descriptor=UnityEngine.Object.FindObjectOfType<VRCSceneDescriptor>();
            var camera=descriptor.ReferenceCamera.GetComponent<Camera>();
            var oldTarget=camera.targetTexture;
            var oldActive=RenderTexture.active;
            var oldPosition=camera.transform.position;
            var oldRotation=camera.transform.rotation;
            var oldFov=camera.fieldOfView;
            var trains=UnityEngine.Object.FindObjectsOfType<MeshRenderer>().Where(r=>r.sharedMaterial && (r.sharedMaterial.name=="train" || r.name.StartsWith("Commuter_"))).ToArray();
            var oldBlocks=new MaterialPropertyBlock[trains.Length];
            for(int k=0;k<trains.Length;k++){
                oldBlocks[k]=new MaterialPropertyBlock();
                trains[k].GetPropertyBlock(oldBlocks[k]);
            }
            var rt=RenderTexture.GetTemporary(1920,1080,24,RenderTextureFormat.ARGB32);
            var pixels=new Texture2D(1920,1080,TextureFormat.RGB24,false);
            try {
                camera.targetTexture=rt;
                var views=JsonUtility.FromJson<Walk>(File.ReadAllText("Assets/City/Editor/Waypoints.json")).views;
                for(int idx=0;idx<(district?views.Length:1);idx++){
                    string output="Validation/spawn.png";
                    if(district){
                        var view=views[idx];
                        camera.transform.position=view.eye.ToWorld();
                        camera.transform.LookAt(view.target.ToWorld());
                        camera.fieldOfView=view.fov;
                        foreach(var train in trains){
                            var block=new MaterialPropertyBlock();
                            train.GetPropertyBlock(block);
                            block.SetFloat("_InspectionTime",view.seconds);
                            train.SetPropertyBlock(block);
                        }
                        output="Validation/View"+(idx+1).ToString("00")+".png";
                    }
                    camera.Render();RenderTexture.active=rt;
                    pixels.ReadPixels(new Rect(0,0,1920,1080),0,0);pixels.Apply();
                    File.WriteAllBytes(output,pixels.EncodeToPNG());
                }
            } finally {
                for(int k=0;k<trains.Length;k++)trains[k].SetPropertyBlock(oldBlocks[k].isEmpty?null:oldBlocks[k]);
                camera.transform.SetPositionAndRotation(oldPosition,oldRotation);
                camera.fieldOfView=oldFov;
                camera.targetTexture=oldTarget;RenderTexture.active=oldActive;
                RenderTexture.ReleaseTemporary(rt);UnityEngine.Object.DestroyImmediate(pixels);
            }
        }
#else
        [MenuItem("Winter/0. Open and audit")]
        public static void OpenAndAudit(){
            EditorUtility.DisplayDialog("雪降る秋葉原",
                "ワールド用パッケージの復元が必要です。シーンを保存せずに閉じ、Creator Companion から Worlds SDK と Base 3.10.7 を復元してください。手順は docs/UNITY.md にあります。",
                "閉じる");
        }
#endif
    }
}
