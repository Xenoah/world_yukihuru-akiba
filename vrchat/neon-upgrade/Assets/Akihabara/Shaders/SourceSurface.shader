Shader "Akihabara/Source Surface" {
 Properties {
  _Sheet("Original sign atlas",2D)="white"{}
  _Goods("Original display atlas",2D)="white"{}
  _Ground("Source road albedo",2D)="white"{}
  _Wetness("Source road wetness (linear)",2D)="black"{}
  _NeonRoad("Projected neon RGB and puddle coverage A",2D)="black"{}
  _IsGround("Road",Float)=0
  _EmissionGain("Sign brightness",Range(0,4))=1.1
  _StreetNeon("Wet pavement neon",Range(0,4))=0
 }
 SubShader { Tags { "RenderType"="Opaque" } LOD 200
 Cull Off
 CGPROGRAM
 #pragma surface surf Standard fullforwardshadows vertex:vert
 #pragma target 3.0
 #include "UnityCG.cginc"
 sampler2D _Sheet,_Goods,_Ground,_Wetness,_NeonRoad;
 float _IsGround,_EmissionGain,_StreetNeon;
 struct Input { float2 rawUV; float4 tint; float kind; float atlas; float3 worldPos; };
 void vert(inout appdata_full v,out Input o){
  UNITY_INITIALIZE_OUTPUT(Input,o);o.rawUV=v.texcoord.xy;o.tint=v.color;
  o.kind=v.texcoord1.x;o.atlas=v.texcoord1.y;
 }
 void surf(Input i,inout SurfaceOutputStandard o){
  float3 tint=i.tint.rgb;
  #ifndef UNITY_COLORSPACE_GAMMA
   tint=GammaToLinearSpace(tint);
  #endif
  float3 c=tint;
  float k=i.kind;
  if(_IsGround>.5){
   c=tex2D(_Ground,i.rawUV).rgb;
   float wet=tex2D(_Wetness,i.rawUV).r;
   float2 mapUV=(i.worldPos.xz+float2(64,72))/float2(128,144);
   float inside=step(0,mapUV.x)*step(0,mapUV.y)*step(mapUV.x,1)*step(mapUV.y,1);
   float4 neon=tex2D(_NeonRoad,saturate(mapUV));
   // Driver supports softened rims while the puddle interiors retain sharp reflections.
   float pool=neon.a*inside*step(.001,_StreetNeon);
   float2 rip=float2(sin(i.worldPos.z*4.2+_Time.y*1.4),cos(i.worldPos.x*4.6-_Time.y*1.2));
   float3 sheared=tex2D(_NeonRoad,saturate(mapUV+rip*(.0012*pool))).rgb;
   float cosView=abs(normalize(UnityWorldSpaceViewDir(i.worldPos)).y);
   float fresnel=.24+.76*pow(1-saturate(cosView),3);
   float nearWet=max(wet*.46,pool);
   c*=lerp(1,.58,pool);
   o.Metallic=lerp(.11,.34,pool);
   o.Smoothness=lerp(.28,.975,nearWet);
   o.Emission=sheared*_StreetNeon*inside*lerp(.10,.85,pool)*(.32+fresnel)*lerp(.48,1,wet);
  }else{
   if(i.atlas>.5&&i.atlas<1.5)c*=tex2D(_Sheet,i.rawUV).rgb;
   else if(i.atlas>1.5)c*=tex2D(_Goods,i.rawUV).rgb;
   o.Smoothness=.36;
   if(k<-.5&&k>-2.5){o.Metallic=.35;o.Smoothness=.75;}
   if(k<-3.5&&k>-5.5){o.Metallic=.45;o.Smoothness=.78;}
   if(k>0){
    // Keep dark lettering intact; only the original emissive surface is boosted.
    o.Emission=min(c*min(k,3.25)*_EmissionGain,float3(5.5,5.5,5.5));
    o.Smoothness=.36;
   }
  }
  o.Albedo=c;o.Alpha=1;
 }
 ENDCG
 } FallBack "Diffuse"
}
