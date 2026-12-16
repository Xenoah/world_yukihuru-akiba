Shader "Winter/WetPrint"
{
    Properties
    {
        _MainTex ("Luminous panels", 2D) = "white" {}
        _Grain ("Street grain and smoothness", 2D) = "black" {}
        _Strength ("Wet reflection", Range (0,1)) = .58
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent-40" "DisableBatching"="True" }
        Pass
        {
            Cull Off
            ZTest LEqual
            ZWrite Off
            Blend SrcAlpha One
            ColorMask RGB
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            sampler2D _MainTex, _Grain;
            float _Strength;
            struct Input
            {
                float4 vertex:POSITION;
                float3 normal:NORMAL;
                float2 uv:TEXCOORD0;
                float4 tint:TEXCOORD1;
                float4 artBounds:TEXCOORD2;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct Output
            {
                float4 pos:SV_POSITION;
                float2 uv:TEXCOORD0;
                float3 mirror:TEXCOORD1;
                float energy:TEXCOORD2;
                float4 artBounds:TEXCOORD3;
                UNITY_VERTEX_OUTPUT_STEREO
            };
            Output vert(Input v)
            {
                Output o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(Output,o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                float3 panel=mul(unity_ObjectToWorld,v.vertex).xyz;
                float3 mirror=panel;
                mirror.y=-.006-panel.y;
                float3 eye=_WorldSpaceCameraPos;
                float3 ray=mirror-eye;
                // Perspective projection per eye. Position on the street just over the asphalt.
                // Scaling the whole clip vector restores perspective-correct UV interpolation.
                float scale=max(.02,eye.y+.001)/max(.02,-ray.y);
                float3 road=eye+ray*scale;
                o.pos=UnityWorldToClipPos(road)/scale;
                o.uv=v.uv;
                o.artBounds=v.artBounds;
                o.mirror=mirror;
                float facing=dot(UnityObjectToWorldNormal(v.normal),normalize(eye-panel));
                o.energy=v.tint.a*saturate(facing*5)*saturate(eye.y*6);
                return o;
            }
            half4 frag(Output i):SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float3 eye=_WorldSpaceCameraPos;
                float3 ray=i.mirror-eye;
                float2 road=eye.xz+ray.xz*(eye.y+.003)/max(.02,-ray.y);
                float2 groundUV=(road+float2(320,315))*.125;
                half4 grain=tex2D(_Grain,groundUV);
                half gloss=smoothstep(.36,.965,grain.a);
                half detail=tex2D(_Grain,groundUV*float2(6.7,8.9)).r;
                half ripple=grain.g-.195+(detail-.18)*.32;
                float2 drift=float2(ripple*.027,ripple*.051)*(1.32-gloss*.65);
                float2 px=i.uv*4096;
                float footprint=max(length(ddx(px)),length(ddy(px)));
                float mip=clamp(log2(max(footprint,1))+lerp(3.2,1.8,gloss),2,5.5);
                float inset=exp2(ceil(mip))*.55/4096;
                float2 art=clamp(i.uv+drift,i.artBounds.xy+inset,i.artBounds.zw-inset);
                half3 panel=tex2Dlod(_MainTex,float4(art,0,mip)).rgb;
                // Only red-rich ink receives the amber fill. Preserve neutral type and cyan.
                half warm=smoothstep(.08,.50,panel.r-panel.g*.66-panel.b*.34);
                panel+=warm*half3(.17*panel.r,.16*panel.r,-.44*panel.b);
                half gold=smoothstep(.12,.60,min(panel.r,panel.g)-panel.b);
                panel.g*=1.-.20*gold;
                // Preserve cold sky and cyan in the coloured reflection.
                half amber=smoothstep(.008,.17,panel.r-.65*panel.b);
                panel+=amber*half3(.43*panel.r,.115*panel.r,-.20*panel.b);
                half distanceFade=1-smoothstep(22,58,length(ray));
                half response=saturate(.74+2.1*ripple)*(.20+.80*gloss);
                half opacity=_Strength*i.energy*response*distanceFade;
                return half4(panel,opacity);
            }
            ENDCG
        }
    }
    Fallback Off
}
