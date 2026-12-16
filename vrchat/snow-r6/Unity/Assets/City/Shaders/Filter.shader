Shader "Winter/Filter"
{
    Properties
    {
        _Mode ("0 glass 1 glow", Float) = 0
        _DstBlend ("Destination blend", Float) = 10
    }
    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "IgnoreProjector"="True" }
        Pass
        {
            Blend SrcAlpha [_DstBlend]
            ZWrite Off
            Cull Off
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile_fog
            #include "UnityCG.cginc"
            float _Mode;
            struct Input { float4 vertex:POSITION; float3 normal:NORMAL; float2 uv:TEXCOORD0;
                float4 tint:TEXCOORD1; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Output { float4 pos:SV_POSITION; float2 uv:TEXCOORD0; float4 tint:TEXCOORD1;
                float3 world:TEXCOORD2;float3 n:TEXCOORD3;
                UNITY_FOG_COORDS(4) UNITY_VERTEX_OUTPUT_STEREO };
            Output vert(Input v)
            {
                Output o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(Output,o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos=UnityObjectToClipPos(v.vertex);
                o.uv=v.uv;o.tint=v.tint;o.n=UnityObjectToWorldNormal(v.normal);
                o.world=mul(unity_ObjectToWorld,v.vertex).xyz;
                #ifndef UNITY_COLORSPACE_GAMMA
                    o.tint.rgb=GammaToLinearSpace(max(0,v.tint.rgb));
                #endif
                UNITY_TRANSFER_FOG(o,o.pos);
                return o;
            }
            half4 frag(Output i):SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                if (_Mode>.5)
                {
                    float2 d=i.uv*2-1;
                    half r2=dot(d,d);
                    half4 glow=half4(i.tint.rgb,saturate(i.tint.a)*pow(saturate(1-r2),3));
                    UNITY_APPLY_FOG_COLOR(i.fogCoord,glow,half4(0,0,0,0));
                    return glow;
                }
                float3 eye=normalize(_WorldSpaceCameraPos-i.world);
                float3 n=normalize(i.n);
                half rim=pow(1-saturate(abs(dot(n,eye))),4);
                half4 c=half4(i.tint.rgb*.8+half3(.19,.27,.39)*rim,.18);
                UNITY_APPLY_FOG(i.fogCoord,c);
                return c;
            }
            ENDCG
        }
    }
    Fallback Off
}
