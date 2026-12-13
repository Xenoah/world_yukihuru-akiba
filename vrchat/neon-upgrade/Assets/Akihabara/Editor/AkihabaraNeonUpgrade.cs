using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering.PostProcessing;
using UnityEngine.SceneManagement;
using VRC.SDK3.Components;
using VRC.SDKBase;

public static class AkihabaraNeonUpgrade {
 const string Root="Assets/Akihabara/";
 const string SceneFile=Root+"Scenes/AkihabaraSnow.unity";
 const string LayerName="AkihabaraPostFX";
 static T Asset<T>(string path) where T:UnityEngine.Object {
  var a=AssetDatabase.LoadAssetAtPath<T>(Root+path);
  if(a==null) throw new InvalidOperationException("Missing "+Root+path);
  return a;
 }
 static T Component<T>(GameObject g) where T:Component {
  var c=g.GetComponent<T>(); return c!=null?c:g.AddComponent<T>();
 }
 static Scene WorldScene(bool mayResume=false){
  var active=SceneManager.GetActiveScene();
  if(active.path!=SceneFile){
   for(int i=0;i<SceneManager.sceneCount;i++)
    if(SceneManager.GetSceneAt(i).isDirty) throw new InvalidOperationException("Save the open scene before applying the Akihabara update.");
   active=EditorSceneManager.OpenScene(SceneFile);
  }
  if(active.isDirty){
   var pending=Find(active,"BGM - After the Last Train");
   bool ownInterrupted=mayResume && pending!=null && pending.GetComponent<AudioSource>()!=null &&
     pending.GetComponent<VRC_SpatialAudioSource>()==null && Find(active,"Akihabara Neon Bloom")!=null;
   if(!ownInterrupted)throw new InvalidOperationException("Save this scene before applying the update; existing edits were not touched.");
  }
  return active;
 }
 static GameObject Find(Scene active,string name) {
  return Resources.FindObjectsOfTypeAll<GameObject>().FirstOrDefault(g=>g.scene==active&&g.name==name);
 }
 static GameObject Group(Scene scene,string name) {
  var g=Find(scene,name); if(g!=null)return g;
  g=new GameObject(name); SceneManager.MoveGameObjectToScene(g,scene); return g;
 }
 static int BloomLayer(){
  var n=LayerMask.NameToLayer(LayerName);
  if(n>=22) return n;
  var objects=AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset");
  if(objects.Length==0)throw new InvalidOperationException("TagManager not available");
  var tags=new SerializedObject(objects[0]); var layers=tags.FindProperty("layers");
  for(var i=31;i>=22;i--){
   var elt=layers.GetArrayElementAtIndex(i);
   if(!string.IsNullOrEmpty(elt.stringValue))continue;
   elt.stringValue=LayerName;tags.ApplyModifiedPropertiesWithoutUndo();return i;
  }
  throw new InvalidOperationException("No unused project layer for the world bloom volume.");
 }
 static PostProcessResources ResourcesAsset() {
  var ids=AssetDatabase.FindAssets("t:PostProcessResources");
  foreach(var id in ids){
   var val=AssetDatabase.LoadAssetAtPath<PostProcessResources>(AssetDatabase.GUIDToAssetPath(id));
   if(val!=null)return val;
  }
  throw new InvalidOperationException("Post-processing stack resources not installed.");
 }
 static void ConfigureLayer(Camera cam, int index, PostProcessResources res){
  cam.allowHDR=true;
  var layer=Component<PostProcessLayer>(cam.gameObject);
  layer.Init(res); layer.volumeTrigger=cam.transform; layer.volumeLayer=layer.volumeLayer.value|(1<<index);
 }
 [MenuItem("Akihabara/4. Apply Neon, Puddles and BGM")]
 public static void Apply(){
  var scene=WorldScene(true);
  var road=Asset<Material>("Materials/Road.mat");
  var signs=Asset<Material>("Materials/Street.mat");
  var map=Asset<Texture2D>("Textures/NeonWetStreet.png");
  var loop=Asset<AudioClip>("Audio/AfterTheLastTrain.ogg");
  var desc=Find(scene,"World")?.GetComponent<VRCSceneDescriptor>();
  if(desc==null||desc.ReferenceCamera==null)throw new InvalidOperationException("VRChat reference camera not found.");
  var cam=desc.ReferenceCamera.GetComponent<Camera>();
  if(cam==null)throw new InvalidOperationException("Reference camera component missing.");
  if(!road.HasProperty("_NeonRoad")||!road.HasProperty("_StreetNeon"))
   throw new InvalidOperationException("Updated road shader is not available.");
  var res=ResourcesAsset(); var index=BloomLayer();
  if(AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(map)) is TextureImporter ti){
   if(ti.wrapMode!=TextureWrapMode.Clamp || !ti.mipmapEnabled || !ti.sRGBTexture || ti.alphaIsTransparency){
    ti.wrapMode=TextureWrapMode.Clamp;ti.mipmapEnabled=true;ti.sRGBTexture=true;ti.alphaIsTransparency=false;
    ti.alphaSource=TextureImporterAlphaSource.FromInput;ti.anisoLevel=4;ti.SaveAndReimport();
   }
  }
  if(AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(loop)) is AudioImporter ai){
   var settings=ai.defaultSampleSettings;
   if(settings.loadType!=AudioClipLoadType.Streaming || settings.compressionFormat!=AudioCompressionFormat.Vorbis || ai.forceToMono){
    settings.loadType=AudioClipLoadType.Streaming;settings.compressionFormat=AudioCompressionFormat.Vorbis;
    settings.sampleRateSetting=AudioSampleRateSetting.PreserveSampleRate;settings.quality=.68f;
    ai.defaultSampleSettings=settings;ai.forceToMono=false;ai.SaveAndReimport();
   }
  }
  road.SetTexture("_NeonRoad",map);road.SetFloat("_StreetNeon",2.6f);EditorUtility.SetDirty(road);
  signs.SetFloat("_EmissionGain",2.3f);EditorUtility.SetDirty(signs);
  RenderSettings.reflectionIntensity=1.0f;
  const string look="Looks";
  if(!AssetDatabase.IsValidFolder(Root+look)) AssetDatabase.CreateFolder(Root.TrimEnd('/'),look);
  var name=Root+look+"/AkihabaraNeonBloom.asset";
  var profile=AssetDatabase.LoadAssetAtPath<PostProcessProfile>(name);
  if(profile==null){profile=ScriptableObject.CreateInstance<PostProcessProfile>();AssetDatabase.CreateAsset(profile,name);}
  if(!profile.TryGetSettings(out Bloom bloom)){
   bloom=profile.AddSettings<Bloom>();bloom.hideFlags=HideFlags.HideInHierarchy|HideFlags.HideInInspector;
   AssetDatabase.AddObjectToAsset(bloom,profile);
  }
  bloom.enabled.Override(true);bloom.intensity.Override(4.1f);bloom.threshold.Override(1.12f);
  bloom.softKnee.Override(.48f);bloom.clamp.Override(7.5f);bloom.diffusion.Override(5.2f);
  bloom.fastMode.Override(true);EditorUtility.SetDirty(bloom);EditorUtility.SetDirty(profile);
  var volumeGo=Group(scene,"Akihabara Neon Bloom");volumeGo.layer=index;
  var vol=Component<PostProcessVolume>(volumeGo);vol.isGlobal=true;vol.weight=1;vol.priority=5;vol.sharedProfile=profile;
  ConfigureLayer(cam,index,res);
  var bgmGo=Group(scene,"BGM - After the Last Train");
  var bgm=Component<AudioSource>(bgmGo);
  bgm.clip=loop;bgm.playOnAwake=true;bgm.loop=true;bgm.spatialBlend=0;bgm.spatialize=false;
  bgm.volume=.25f;bgm.dopplerLevel=0;bgm.priority=168;
  Component<VRCSpatialAudioSource>(bgmGo).EnableSpatialization=false;
  AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(scene);
  if(!EditorSceneManager.SaveScene(scene)) throw new InvalidOperationException("Could not save the Akihabara scene.");
  Directory.CreateDirectory("Validation");
  File.WriteAllText("Validation/neon-apply.json",JsonUtility.ToJson(new Applied{
   scene=scene.path,bgmSeconds=loop.length,environmentReflection=RenderSettings.reflectionIntensity,
   bloom=bloom.intensity.value,neonRoad=road.GetFloat("_StreetNeon"),worlds=1}));
  Debug.Log("Akihabara local: stronger signs, pond reflections, bloom and original BGM saved; no online operation.");
 }
 [Serializable] class Applied {public string scene;public float bgmSeconds,environmentReflection,bloom,neonRoad;public int worlds;}
 [MenuItem("Akihabara/5. Render Neon Previews (Local)")]
 public static void Preview(){
  var scene=WorldScene(); var group=Find(scene,"Akihabara Neon Bloom");
  if(group==null)throw new InvalidOperationException("Apply the upgrade first.");
  var d=Find(scene,"World").GetComponent<VRCSceneDescriptor>();
  var src=d.ReferenceCamera.GetComponent<Camera>();
  var go=new GameObject("Temporary local preview camera"){hideFlags=HideFlags.HideAndDontSave};
  var cam=go.AddComponent<Camera>();cam.CopyFrom(src);cam.enabled=false;
  ConfigureLayer(cam,group.layer,ResourcesAsset());
  var rt=RenderTexture.GetTemporary(1200,675,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
  var tex=new Texture2D(1200,675,TextureFormat.RGB24,false,false);
  var previous=RenderTexture.active;
  try{
   cam.targetTexture=rt;cam.fieldOfView=52f;
   Directory.CreateDirectory("Validation");
   Shot(cam,rt,tex,"neon-street",new Vector3(-6.47f,1.62f,-9.16f),-.56f,.239f);
   Shot(cam,rt,tex,"neon-puddles",new Vector3(-3.82f,1.04f,-10.4f),-.345f,-.105f);
   var shader=Shader.Find("Akihabara/Source Surface");
   if(shader==null||ShaderUtil.ShaderHasError(shader))throw new InvalidOperationException("Street shader reported a compile error.");
   Debug.Log("Akihabara local: two GPU preview views saved. Street shader reports no errors.");
  }finally{
   cam.targetTexture=null;RenderTexture.active=previous;RenderTexture.ReleaseTemporary(rt);
   UnityEngine.Object.DestroyImmediate(tex);UnityEngine.Object.DestroyImmediate(go);
  }
 }
 static void Shot(Camera cam,RenderTexture rt,Texture2D tex,string name,Vector3 pos,float yaw,float pitch){
  cam.transform.position=pos;
  cam.transform.rotation=Quaternion.LookRotation(new Vector3(-Mathf.Sin(yaw),Mathf.Sin(pitch)*Mathf.Cos(yaw),Mathf.Cos(pitch)*Mathf.Cos(yaw)));
  cam.Render();RenderTexture.active=rt;tex.ReadPixels(new Rect(0,0,1200,675),0,0);tex.Apply();
  File.WriteAllBytes("Validation/"+name+".png",tex.EncodeToPNG());
 }
}
