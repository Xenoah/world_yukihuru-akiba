Shader "Winter/Overcast"
{
    SubShader
    {
        Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox" }
        Cull Off
        ZWrite Off
        Pass
        {
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            struct Input { float4 vertex:POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Output { float4 pos:SV_POSITION; float3 ray:TEXCOORD0; UNITY_VERTEX_OUTPUT_STEREO };
            Output vert(Input v)
            {
                Output o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(Output,o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos=UnityObjectToClipPos(v.vertex);
                o.ray=v.vertex.xyz;
                return o;
            }
            float grain(float2 p)
            {
                float3 h=frac(p.xyx*float3(.1031,.1197,.1387));
                h+=dot(h,h.yzx+19.47);
                return frac((h.x+h.y)*h.z);
            }
            float cloud(float2 p)
            {
                float2 i=floor(p),t=frac(p);
                t=t*t*(3-2*t);
                return lerp(lerp(grain(i),grain(i+float2(1,0)),t.x),
                            lerp(grain(i+float2(0,1)),grain(i+1),t.x),t.y);
            }
            half4 frag(Output i):SV_Target
            {
                float3 d=normalize(i.ray);
                float slope=saturate(d.y);
                float2 plane=d.xz*2.7/(.12+slope);
                float bands=cloud(plane)*.65+cloud(plane*2.15+3.7)*.25+cloud(plane*4.2)*.10;
                half3 zenith=half3(.011,.023,.065);
                half3 horizon=half3(.060,.097,.173);
                half3 tone=lerp(horizon,zenith,smoothstep(0,.9,slope));
                tone+=(bands-.45)*half3(.034,.047,.053)*smoothstep(.025,.30,slope);
                return half4(tone,1);
            }
            ENDCG
        }
    }
    Fallback Off
}
