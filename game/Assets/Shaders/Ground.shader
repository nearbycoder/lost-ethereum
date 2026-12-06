Shader "Lost/Ground"
{
    // The packed rubbish under the loose pieces: a dark, lumpy mat tinted by the layer it is in.
    Properties { _Junk ("Junk (rgb colour scraps, a height)", 2D) = "gray" {} _Scale ("Scale", Float) = 0.35 }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "LostCommon.hlsl"
        TEXTURE2D(_Junk); SAMPLER(sampler_Junk);
        CBUFFER_START(UnityPerMaterial) float _Scale; CBUFFER_END
        struct A { float4 p:POSITION; float3 n:NORMAL; float4 c:COLOR; float2 uv:TEXCOORD0; };
        ENDHLSL
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fog
            struct V { float4 p:SV_POSITION; float3 w:TEXCOORD0; half3 n:TEXCOORD1; half4 c:COLOR; half fog:TEXCOORD2; };
            V vert(A i)
            {
                V o; o.w = TransformObjectToWorld(i.p.xyz); o.n = TransformObjectToWorldNormal(i.n);
                o.p = TransformWorldToHClip(o.w); o.c = half4(Srgb(i.c.rgb), i.c.a); o.fog = ComputeFogFactor(o.p.z);
                return o;
            }
            half4 frag(V i):SV_Target
            {
                half3 n = normalize(i.n);
                float2 uv = i.w.xz * _Scale;
                // triplanar, so the steep walls of a dug crater don't smear the scraps into streaks
                half3 tw = pow(abs(n), 4); tw /= (tw.x + tw.y + tw.z);
                float3 q = i.w * _Scale;
                half4 j = SAMPLE_TEXTURE2D(_Junk, sampler_Junk, q.zy) * tw.x + SAMPLE_TEXTURE2D(_Junk, sampler_Junk, q.xz) * tw.y
                        + SAMPLE_TEXTURE2D(_Junk, sampler_Junk, q.xy + 0.5) * tw.z;
                half4 j2 = SAMPLE_TEXTURE2D(_Junk, sampler_Junk, uv * 0.37 + 0.31);
                float3 q3 = q * 2.6;
                half4 j3 = SAMPLE_TEXTURE2D(_Junk, sampler_Junk, float2(q3.y, -q3.z) + 0.2) * tw.x + SAMPLE_TEXTURE2D(_Junk, sampler_Junk, float2(q3.z, -q3.x) + 0.57) * tw.y
                         + SAMPLE_TEXTURE2D(_Junk, sampler_Junk, float2(q3.y, q3.x) + 0.8) * tw.z;
                // relief: the scraps' height bends the normal (screen-space surface gradient), so their edges catch light
                float h = j.a * 0.06 + j3.a * 0.02;
                float3 dpx = ddx(i.w), dpy = ddy(i.w);
                float3 r1 = cross(dpy, n), r2 = cross(n, dpx);
                float det = dot(dpx, r1);
                float3 grad = sign(det) * (ddx(h) * r1 + ddy(h) * r2);
                n = normalize(abs(det) * n - grad);
                // finer rubble in the gaps, muted so the scraps read as dirty, shadowed junk rather than paper cut-outs
                half3 scrap = lerp(j.rgb, j3.rgb, 0.3h);
                scrap = lerp(dot(scrap, half3(0.3h, 0.59h, 0.11h)).xxx, scrap, 0.7h);
                half cav = saturate(j.a * 0.8h + j3.a * 0.35h);
                half3 alb = lerp(i.c.rgb, scrap * i.c.rgb * 2.2h, 0.55h) * (0.4h + cav * 0.75h) * (0.8h + j2.a * 0.35h);
                half ao = 0.3h + cav * cav * 0.7h;
                half3 c = LLight(i.w, i.p, n, alb, ao, 0, 0.05h, normalize(GetWorldSpaceViewDir(i.w)));
                return half4(MixFog(c, i.fog), 1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster" Tags { "LightMode"="ShadowCaster" } ColorMask 0
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float4 vert(A i):SV_POSITION { return ShadowPos(TransformObjectToWorld(i.p.xyz), TransformObjectToWorldNormal(i.n)); }
            half4 frag():SV_Target { return 0; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly" Tags { "LightMode"="DepthOnly" } ColorMask R
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float4 vert(A i):SV_POSITION { return TransformObjectToHClip(i.p.xyz); }
            half frag(float4 p:SV_POSITION):SV_Target { return p.z; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals" Tags { "LightMode"="DepthNormals" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            struct V2 { float4 p:SV_POSITION; half3 n:TEXCOORD0; };
            V2 vert(A i) { V2 o; o.p = TransformObjectToHClip(i.p.xyz); o.n = TransformObjectToWorldNormal(i.n); return o; }
            half4 frag(V2 i):SV_Target { return half4(normalize(i.n), 0); }
            ENDHLSL
        }
    }
}
