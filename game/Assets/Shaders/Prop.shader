Shader "Lost/Prop"
{
    // Deck props, tools and loose pieces of scrap. Material kind comes from uv2.x.
    Properties
    {
        _Grime ("Grime (r grime, g scratches, b stains, a grain)", 2D) = "gray" {}
        _Tint ("Tint", Color) = (1,1,1,1)
        _Gold ("Gold", Float) = 0
        _Glow ("Glow", Float) = 0
        _Flash ("Flash", Color) = (0,0,0,0)
        _Kind ("Kind when there is no uv2", Float) = 0
        _Seed ("Piece seed, -1 for none", Float) = -1
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Cull [_Cull]
        HLSLINCLUDE
        #include "Trash.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _Tint, _Flash; half _Gold, _Glow, _Kind, _Cull; float _Seed;
        CBUFFER_END
        struct A { float4 p:POSITION; float3 n:NORMAL; float4 c:COLOR; float2 uv:TEXCOORD0; float2 uv2:TEXCOORD1; UNITY_VERTEX_INPUT_INSTANCE_ID };
        ENDHLSL
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fog
            struct V { float4 p:SV_POSITION; float3 w:TEXCOORD0; half3 n:TEXCOORD1; half4 c:COLOR; float3 uv:TEXCOORD2; half fog:TEXCOORD3; };
            V vert(A i)
            {
                V o; UNITY_SETUP_INSTANCE_ID(i);
                o.w = TransformObjectToWorld(i.p.xyz); o.n = TransformObjectToWorldNormal(i.n);
                o.p = TransformWorldToHClip(o.w); o.c = half4(Srgb(i.c.rgb), i.c.a); if (_Seed >= 0) o.c.rgb = Vary(o.c.rgb, i.uv2.x + _Kind, _Seed);
                o.uv = float3(i.uv, i.uv2.x + _Kind); o.fog = ComputeFogFactor(o.p.z);
                return o;
            }
            half4 frag(V i, half face:VFACE):SV_Target
            {
                half3 n = normalize(i.n) * (face > 0 ? 1 : -1);
                half3 c = TrashColor(i.w, i.p, n, i.c, i.uv.xy, i.uv.z, _Gold, _Glow, _Tint.rgb);
                half3 V_ = normalize(GetWorldSpaceViewDir(i.w));
                c += _Flash.rgb * _Flash.a * (0.4 + pow(1 - saturate(dot(n, V_)), 2));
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
            #pragma multi_compile_instancing
            float4 vert(A i):SV_POSITION { UNITY_SETUP_INSTANCE_ID(i); return ShadowPos(TransformObjectToWorld(i.p.xyz), TransformObjectToWorldNormal(i.n)); }
            half4 frag():SV_Target { return 0; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly" Tags { "LightMode"="DepthOnly" } ColorMask R
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            float4 vert(A i):SV_POSITION { UNITY_SETUP_INSTANCE_ID(i); return TransformObjectToHClip(i.p.xyz); }
            half frag(float4 p:SV_POSITION):SV_Target { return p.z; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals" Tags { "LightMode"="DepthNormals" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            struct V2 { float4 p:SV_POSITION; half3 n:TEXCOORD0; };
            V2 vert(A i) { V2 o; UNITY_SETUP_INSTANCE_ID(i); o.p = TransformObjectToHClip(i.p.xyz); o.n = TransformObjectToWorldNormal(i.n); return o; }
            half4 frag(V2 i):SV_Target { return half4(normalize(i.n), 0); }
            ENDHLSL
        }
    }
}
