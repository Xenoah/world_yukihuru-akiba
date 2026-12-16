Shader "Winter/Flurry"
{
    SubShader
    {
        Tags { "Queue"="Transparent+12" "RenderType"="Transparent" "IgnoreProjector"="True" }
        Pass
        {
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            struct Input { float4 vertex:POSITION; float2 uv:TEXCOORD0;
                float4 seed:TEXCOORD1; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Output { float4 pos:SV_POSITION; float2 uv:TEXCOORD0; half a:TEXCOORD1;
                UNITY_VERTEX_OUTPUT_STEREO };
            Output vert(Input v)
            {
                Output o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(Output,o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                float3 world=v.vertex.xyz;
                float phase=frac(v.seed.x-_Time.y*(.042+.036*v.seed.y));
                world.y=.14+phase*15;
                world.xz+=float2(.27,.13)*sin(_Time.y*.49+v.seed.z*123);
                float3 delta=_WorldSpaceCameraPos-world;
                float dist2=dot(delta,delta);
                // All corners of a flake share the same origin. Collapse distant
                // quads outside the clip volume, before doing any raster work.
                if (dist2>=2401 || dist2<=.16)
                {
                    o.pos=float4(-2,-2,-2,1);
                    return o;
                }
                float dist=sqrt(dist2);
                float4 eye=mul(UNITY_MATRIX_V,float4(world,1));
                float diameter=lerp(.013,.042,v.seed.w);
                eye.xy+=(v.uv-.5)*diameter;
                o.pos=mul(UNITY_MATRIX_P,eye);
                o.uv=v.uv*2-1;
                o.a=.76*smoothstep(.40,1.80,dist)*(1-smoothstep(21,49,dist))
                       *smoothstep(.00,.03,phase)*(1-smoothstep(.96,1,phase));
                return o;
            }
            half4 frag(Output i):SV_Target
            {
                half r=dot(i.uv,i.uv);
                return half4(.80,.88,1,i.a*saturate((1-r)*1.3));
            }
            ENDCG
        }
    }
    Fallback Off
}
