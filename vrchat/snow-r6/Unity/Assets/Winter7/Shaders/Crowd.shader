Shader "Winter/StreetCrowd"
{
    Properties
    {
        _LocalFeet ("Observer world feet and validity", Vector) = (0,0,0,0)
        _Density ("Local density", Range(0,1)) = 1
        _InspectionTime ("Pose preview (-1 for real time)", Float) = -1
    }
    SubShader
    {
        Tags { "Queue"="AlphaTest" "RenderType"="TransparentCutout" "DisableBatching"="True" }
        Pass
        {
            ZWrite On
            Cull Back
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile_fog
            #include "UnityCG.cginc"
            float4 _LocalFeet;
            float _Density, _InspectionTime;
            struct Input
            {
                float4 vertex : POSITION;
                float3 normal : NORMAL;
                float4 dye : TEXCOORD0;
                float4 origin : TEXCOORD1;
                float4 delta : TEXCOORD2;
                float4 gait : TEXCOORD3;
                float2 joint : TEXCOORD4;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct Output
            {
                float4 pos : SV_POSITION;
                float4 color : TEXCOORD0;
                float3 cloth : TEXCOORD1;
                UNITY_FOG_COORDS(2)
                UNITY_VERTEX_OUTPUT_STEREO
            };
            // Motion payload is east/north/up, seconds and radians. A single
            // observer comes from a local Udon behaviour, even on mirror passes.
            // BEGIN SHARED
            float3 aboutHip(float3 p, float angle)
            {
                float s=sin(angle), c=cos(angle);
                return float3(p.x,p.y*c-p.z*s,p.z*c+p.y*s);
            }
            float3 faceStreet(float3 p, float s, float c)
            {
                return float3(c*p.y+s*p.x,s*p.y-c*p.x,p.z);
            }
            float3 rootAt(float4 origin, float4 delta, float4 gait, float stamp)
            {
                float halfTime=delta.w+gait.x;
                float t=frac((stamp+gait.y)/(2.0*halfTime))*2.0*halfTime;
                float f=t<halfTime ? min(1.0,t/delta.w) : 1.0-min(1.0,(t-halfTime)/delta.w);
                return origin.xyz+delta.xyz*f;
            }
            float visibility(float3 root, float4 listener, float rank, float density)
            {
                if (rank>=density) return 0.0;
                if (listener.w<0.5) return 1.0;
                float d=distance(root,listener.xyz);
                return smoothstep(1.06,2.36,d)*(1.0-smoothstep(48.0,65.0,d));
            }
            float3 pose(float3 restPosition, float4 origin, float4 delta, float4 gait, float2 joint,
                        float stamp, float3 root)
            {
                float halfTime=delta.w+gait.x;
                float t=frac((stamp+gait.y)/(2.0*halfTime))*2.0*halfTime;
                float back=step(halfTime,t);
                float localTime=t-back*halfTime;
                float moving=step(0.5,gait.z);
                float turn=smoothstep(delta.w,halfTime,localTime);
                float yaw=origin.w+moving*3.14159265*(back+turn);
                float stride=sin(6.2831853*gait.z*min(1.0,localTime/delta.w));
                float3 hinge=float3(0.0,0.0,joint.x);
                float3 p=aboutHip(restPosition-hinge,0.325*stride*joint.y)+hinge;
                p=faceStreet(p,sin(yaw),cos(yaw));
                float lift=max(0.0,abs(0.325*stride)-0.145);
                p.z-=0.80*(1.0-cos(lift));
                p.z+=0.004*sin(2.6*stamp+gait.y)*smoothstep(0.8,1.6,p.z);
                return p+root;
            }
            // Directional accents and a cool skylight. Colors are converted once.
            float3 winterLight(float3 n, float4 dye, float3 restPosition)
            {
                float sky=max(0.0,n.z);
                float warm=max(0.0,dot(n,float3(-.52,-.51,.68)));
                float rim=max(0.0,dot(n,float3(.79,.57,.20)));
                float3 cloth=dye.rgb*(dye.rgb*(dye.rgb*.305306011+.682171111)+.012522878);
                float3 lit=cloth*(float3(.33,.39,.51)+sky*float3(.19,.23,.30)+warm*float3(.85,.56,.31)+rim*float3(.16,.31,.46));
                return (lit+rim*rim*float3(.022,.036,.054))*(.72+.28*smoothstep(.02,.84,restPosition.z));
            }
            // Fixed in garment space, so both eyes sample the same pattern.
            float threshold(float3 cloth)
            {
                float3 p=frac(floor(cloth*93.0)*float3(.1031,.11369,.13787));
                p+=dot(p,p.yzx+19.19);
                return .001+.998*frac((p.x+p.y)*p.z);
            }
            // END SHARED
            Output vert(Input v)
            {
                Output o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(Output,o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                float stamp=_InspectionTime>=0?_InspectionTime:_Time.y;
                float3 root=rootAt(v.origin,v.delta,v.gait,stamp);
                float alpha=visibility(root,_LocalFeet.xzyw,v.dye.w,_Density);
                if (alpha<=0.0)
                {
                    o.pos=float4(2,2,2,1);
                    return o;
                }
                float3 local=v.vertex.xzy;
                float3 w=pose(local,v.origin,v.delta,v.gait,v.joint,stamp,root);
                o.pos=UnityWorldToClipPos(w.xzy);
                o.cloth=local;
                o.color=float4(winterLight(v.normal.xzy,v.dye,local),alpha);
                UNITY_TRANSFER_FOG(o,o.pos);
                return o;
            }
            half4 frag(Output i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                if(i.color.a<.9999) clip(i.color.a-threshold(i.cloth));
                half4 c=half4(i.color.rgb,1);
                #ifdef UNITY_COLORSPACE_GAMMA
                    c.rgb=LinearToGammaSpace(c.rgb);
                #endif
                UNITY_APPLY_FOG(i.fogCoord,c);
                return c;
            }
            ENDCG
        }
    }
    Fallback Off
}
