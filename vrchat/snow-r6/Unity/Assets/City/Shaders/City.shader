Shader "Winter/City"
{
    Properties
    {
        _MainTex ("Surface", 2D) = "white" {}
        _Field ("Baked neon and contact shading", 2D) = "black" {}
        _UpperField ("Elevated concourse and platform lighting", 2D) = "black" {}
        _District ("Easting northing and inverse extents", Vector) = (0,0,1,1)
        _Platform ("Platform coordinates", Vector) = (0,0,1,1)
        _Travel ("Rail displacement XYZ, duration", Vector) = (0,0,0,1)
        [HideInInspector] _InspectionTime ("Editor still-frame seconds", Float) = -1
        _Pivot ("Walker origin and heading", Vector) = (0,0,0,0)
        _Gait ("Pause, offset, gait cycles", Vector) = (0,0,0,0)
        _Mode ("0 solid 1 print 2 asphalt 3 train 4 snowbank 5 guide 6 walker", Float) = 0
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" "DisableBatching"="True" }
        Pass
        {
            Cull Off
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile_fog
            #include "UnityCG.cginc"
            sampler2D _MainTex, _Field, _UpperField;
            float4 _District, _Travel,_Platform,_Pivot,_Gait;
            float _Mode,_InspectionTime;
            struct Input
            {
                float4 vertex:POSITION;
                float3 normal:NORMAL;
                float2 uv:TEXCOORD0;
                float4 tint:TEXCOORD1;
                float2 joint:TEXCOORD2;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct Output
            {
                float4 pos:SV_POSITION;
                float2 uv:TEXCOORD0;
                float3 normal:TEXCOORD1;
                float3 world:TEXCOORD2;
                float4 tint:TEXCOORD3;
                UNITY_FOG_COORDS(4)
                UNITY_VERTEX_OUTPUT_STEREO
            };
            float2 rotatePair(float2 v, float angle)
            {
                float s,c;
                sincos(angle,s,c);
                return float2(c*v.x-s*v.y,s*v.x+c*v.y);
            }
            float3 posed(float3 v,float yaw,float swing)
            {
                // Positive rotation about the left lateral axis in Z-up space.
                float2 axis=float2(cos(_Pivot.w),sin(_Pivot.w));
                float fwd=dot(axis,v.xz);
                float2 pitched=rotatePair(float2(fwd,v.y),-swing);
                v.xz=rotatePair(v.xz+axis*(pitched.x-fwd),yaw);
                v.y=pitched.y;
                return v;
            }
            float eastAt(float t)
            {
                if (t<20) return 14*t;
                if (t<36) return 392-.4375*(36-t)*(36-t);
                if (t<=44) return 392;
                return 392+.4375*(t-44)*(t-44);
            }
            Output vert(Input v)
            {
                Output o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(Output,o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                float3 w=mul(unity_ObjectToWorld,v.vertex).xyz;
                float stamp=(_InspectionTime>=0?_InspectionTime:_Time.y);
                if (_Mode==3)
                    w+=_Travel.xyz*(eastAt(fmod(stamp,_Travel.w))/504.0);
                float3 normal=UnityObjectToWorldNormal(v.normal);
                if (_Mode==6)
                {
                    float leg=_Travel.w+_Gait.x;
                    float lap=fmod(stamp+_Gait.y,2*leg);
                    float reverse=step(leg,lap);
                    float local=lap-leg*reverse;
                    float f=saturate(local/_Travel.w);
                    float yaw=3.14159265*(reverse+smoothstep(_Travel.w,leg,local));
                    float stride=sin(6.28318531*_Gait.z*f);
                    float3 joint=_Pivot.xyz+float3(0,v.joint.x,0);
                    w=joint+posed(w-joint,yaw,v.joint.y*stride);
                    w+=_Travel.xyz*lerp(f,1-f,reverse);
                    w.y-=.8*(1-cos(max(0.0,abs(.39*stride)-.14)));
                    normal=posed(normal,yaw,v.joint.y*stride);
                }
                o.world=w;
                o.normal=normal;
                o.pos=UnityWorldToClipPos(w);
                o.uv=v.uv;
                o.tint=v.tint;
                #ifndef UNITY_COLORSPACE_GAMMA
                    o.tint.rgb=GammaToLinearSpace(max(0,v.tint.rgb));
                #endif
                // Only GlowRun_solid owns this reserved UV range. Advance a
                // smooth five-second crest, leaving all other lights untouched.
                if (_Mode==0 && v.uv.x<=-5.0 && v.uv.x>=-6.0 && v.uv.y==1.0)
                {
                    o.tint.rgb=half3(1.0,.325,.051);
                    float phase=-5.0-v.uv.x;
                    float crest=max(0.0,cos(6.283185*(phase-stamp/5.0)));
                    float peak=crest*crest*crest;
                    o.tint.a*=.62+.95*peak*peak;
                }
                else if (_Mode==0)
                {
                    // Restrict the warmer lamp response to emitting warm and pink fittings.
                    half lamp=smoothstep(.035,.38,o.tint.r-.65*o.tint.g-.35*o.tint.b)*smoothstep(.14,.68,o.tint.a);
                    o.tint.rgb+=lamp*half3(.18*o.tint.r,.046*o.tint.r,-.32*o.tint.b);
                    o.tint.g*=1.-.16*lamp;
                }
                UNITY_TRANSFER_FOG(o,o.pos);
                return o;
            }
            float2 districtUV(float2 world) {return (world-_District.xy)*_District.zw;}
            half3 projected(float2 world,half mip)
            {
                float2 uv=districtUV(world);
                float edge=min(min(uv.x,uv.y),min(1-uv.x,1-uv.y));
                return tex2Dlod(_Field,float4(uv,0,mip)).rgb*saturate(edge*22);
            }
            half4 frag(Output i):SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float3 n=normalize(i.normal);
                half3 albedo=i.tint.rgb;
                float2 p=i.world.xz;
                half4 field=tex2Dlod(_Field,float4(districtUV(p),0,lerp(.18,1.8,saturate(i.world.y*.65))));
                half3 sky=lerp(half3(.047,.044,.061),half3(.235,.278,.405),saturate(.50+.50*n.y));
                sky+=half3(.071,.082,.123)*max(0,dot(n,half3(-.35,.81,-.47)));
                half h=saturate(1-i.world.y*.071);
                if(i.world.y>4.5 && i.world.y<16 && p.x>104 && p.y<24 && p.y>-12)
                {
                    // Keep ground and platform lighting independent across the deck.
                    float2 uv=(p-_Platform.xy)*_Platform.zw;
                    half edge=saturate(10*min(min(uv.x,uv.y),min(1-uv.x,1-uv.y)));
                    half above=edge*smoothstep(4.5,8.15,i.world.y)*(1-smoothstep(12,16,i.world.y));
                    half4 upper=tex2Dlod(_UpperField,float4(uv,0,lerp(.12,1.7,saturate((i.world.y-8.28)*.63))));
                    field=lerp(field,upper,above);
                    h=lerp(h,1-saturate((i.world.y-8.28)*.16),above);
                }
                half3 bounce=field.rgb*.78*h;
                if (_Mode==0 || _Mode==2)
                {
                    // Bounce from lit shop bays, attenuated above their canopies.
                    half shop=smoothstep(.005,.16,bounce.r-.45*bounce.b)*(1.-smoothstep(3.4,5.1,i.world.y));
                    bounce+=shop*half3(.32*bounce.r+.038,.054*bounce.r,-.20*bounce.b);
                }
                half occlusion=lerp(1,field.a,h*h);
                half3 reflected=0;
                if (_Mode==0)
                {
                    // World-space material grain breaks up uninterrupted concrete,
                    // while keeping printed glyphs and illuminated tubes undisturbed.
                    float2 panel=abs(n.y)>.75?p:float2(abs(n.z)>.71?p.x:p.y,i.world.y);
                    half tooth=tex2D(_MainTex,panel*float2(.24,.21)).g;
                    half pattern=clamp((tooth-.205)*1.75,-.18,.18);
                    albedo*=1+pattern*saturate(1.0-i.tint.a*2.2);
                }
                if (_Mode==1 || _Mode==5) albedo*=tex2D(_MainTex,i.uv).rgb;
                if (_Mode==1)
                {
                    // Only red-rich ink receives the amber fill. Preserve neutral type and cyan.
                    half warm=smoothstep(.08,.50,albedo.r-albedo.g*.66-albedo.b*.34);
                    albedo+=warm*half3(.17*albedo.r,.16*albedo.r,-.44*albedo.b);
                    half gold=smoothstep(.12,.60,min(albedo.r,albedo.g)-albedo.b);
                    albedo.g*=1.-.20*gold;
                }
                if (_Mode==2)
                {
                    half4 grain=tex2D(_MainTex,i.uv);
                    albedo*=grain.rgb*4.6;
                    // Intersections of the reflection ray with horizontal bands of neon.
                    // No second camera, screen history, full-screen effect or eye warping.
                    float3 view=normalize(_WorldSpaceCameraPos-i.world);
                    float2 ray=-view.xz/max(.12,view.y);
                    half gloss=smoothstep(.31,.95,grain.a);
                    float2 jitter=(grain.rg-.215)*lerp(1.5,.30,gloss);
                    float2 q=p+jitter;
                    half blur=lerp(3.6,.65,gloss);
                    half3 lower=projected(q+ray*2.35,blur);
                    half3 upper=projected(q+ray*6.8,blur+.85);
                    half3 farTint=projected(q+ray*13.5,blur+1.4);
                    half fresnel=pow(saturate(1.0-view.y),3.0);
                    reflected=(lower*.69+upper*.50+farTint*.30+half3(.015,.029,.043))*(
                        .018+.105*gloss)*(.28+.76*fresnel);
                    // Preserve cold sky and cyan in the coloured reflection.
                    half amber=smoothstep(.0004,.012,reflected.r-.65*reflected.b);
                    reflected+=amber*half3(.43*reflected.r,.115*reflected.r,-.20*reflected.b);
                    albedo*=lerp(1.15,.70,gloss);
                }
                if (_Mode==4) sky*=1.35;
                half3 color=albedo*((sky+bounce)*occlusion+max(0,i.tint.a))+reflected;
                if (_Mode==5) color=albedo*max(1.0,i.tint.a);
                // Smooth shoulder keeps individual glyphs and high-contrast facades legible.
                color=color/(1+max(color-.64,0)*.78);
                half4 c=half4(color,1);
                UNITY_APPLY_FOG(i.fogCoord,c);
                return c;
            }
            ENDCG
        }
    }
    Fallback Off
}
