Shader "Lost/Heap"
{
    // The pieces lying on the heap, drawn in their thousands straight from a buffer the Heap fills.
    // The second SubShader is for WebGL 2, which reads the same data from textures.
    Properties { _Grime ("Grime", 2D) = "gray" {} }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        HLSLINCLUDE
        #if !defined(SHADER_API_GLES3)
        #include "Trash.hlsl"
        struct Inst { float4 a; float4 b; };
        StructuredBuffer<Inst> _Inst;
        StructuredBuffer<uint> _Vis;
        uint _Base;
        struct A { float4 p:POSITION; float3 n:NORMAL; float4 c:COLOR; float2 uv:TEXCOORD0; float2 uv2:TEXCOORD1; };
        float3 Rot(float3 v, float4 a, float4 b)
        {
            // the same order as Quaternion.Euler(x, y, z): z first, then x, then y
            float s, c;
            sincos(b.y, s, c); v = float3(v.x * c - v.y * s, v.x * s + v.y * c, v.z);
            sincos(b.x, s, c); v = float3(v.x, v.y * c - v.z * s, v.y * s + v.z * c);
            sincos(a.w, s, c); v = float3(v.x * c + v.z * s, v.y, -v.x * s + v.z * c);
            return v;
        }
        void Place(A i, uint id, out float3 w, out float3 n, out uint flags)
        {
            Inst t = _Inst[_Vis[_Base + id]];
            w = Rot(i.p.xyz * t.b.z, t.a, t.b) + t.a.xyz;
            n = Rot(i.n, t.a, t.b);
            flags = (uint)t.b.w;
        }
        #endif
        ENDHLSL
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 4.5
            #pragma exclude_renderers gles3
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fog
            struct V { float4 p:SV_POSITION; float3 w:TEXCOORD0; half3 n:TEXCOORD1; half4 c:COLOR; float3 uv:TEXCOORD2; half fog:TEXCOORD3; nointerpolation half2 f:TEXCOORD4; };
            V vert(A i, uint id:SV_InstanceID)
            {
                V o; float3 w, n; uint fl; Place(i, id, w, n, fl);
                o.w = w; o.n = n; o.p = TransformWorldToHClip(w);
                o.c = half4(Vary(Srgb(i.c.rgb), i.uv2.x, ((fl >> 2) & 255u) / 255.0), i.c.a); o.uv = float3(i.uv, i.uv2.x); o.fog = ComputeFogFactor(o.p.z);
                o.f = half2(fl & 1, (fl >> 1) & 1);
                return o;
            }
            half4 frag(V i):SV_Target
            {
                half3 c = TrashColor(i.w, i.p, normalize(i.n), i.c, i.uv.xy, i.uv.z, i.f.x, i.f.y, 1);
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
            #pragma target 4.5
            #pragma exclude_renderers gles3
            float4 vert(A i, uint id:SV_InstanceID):SV_POSITION { float3 w, n; uint fl; Place(i, id, w, n, fl); return ShadowPos(w, n); }
            half4 frag():SV_Target { return 0; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly" Tags { "LightMode"="DepthOnly" } ColorMask R
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 4.5
            #pragma exclude_renderers gles3
            float4 vert(A i, uint id:SV_InstanceID):SV_POSITION { float3 w, n; uint fl; Place(i, id, w, n, fl); return TransformWorldToHClip(w); }
            half frag(float4 p:SV_POSITION):SV_Target { return p.z; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals" Tags { "LightMode"="DepthNormals" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 4.5
            #pragma exclude_renderers gles3
            struct V2 { float4 p:SV_POSITION; half3 n:TEXCOORD0; };
            V2 vert(A i, uint id:SV_InstanceID) { V2 o; float3 w, n; uint fl; Place(i, id, w, n, fl); o.p = TransformWorldToHClip(w); o.n = n; return o; }
            half4 frag(V2 i):SV_Target { return half4(normalize(i.n), 0); }
            ENDHLSL
        }
    }

    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        HLSLINCLUDE
        #if defined(SHADER_API_GLES3)
        #include "Trash.hlsl"
        struct Inst { float4 a; float4 b; };
        // WebGL 2 has no structured buffers, so the same data comes in float textures, 4096 texels a row:
        // one row of _InstTex is one chunk of the heap (two texels a piece), and _VisTex lists the pieces to draw.
        Texture2D<float4> _InstTex;
        Texture2D<float> _VisTex;
        uint _Base;
        struct A { float4 p:POSITION; float3 n:NORMAL; float4 c:COLOR; float2 uv:TEXCOORD0; float2 uv2:TEXCOORD1; };
        float3 Rot(float3 v, float4 a, float4 b)
        {
            // the same order as Quaternion.Euler(x, y, z): z first, then x, then y
            float s, c;
            sincos(b.y, s, c); v = float3(v.x * c - v.y * s, v.x * s + v.y * c, v.z);
            sincos(b.x, s, c); v = float3(v.x, v.y * c - v.z * s, v.y * s + v.z * c);
            sincos(a.w, s, c); v = float3(v.x * c + v.z * s, v.y, -v.x * s + v.z * c);
            return v;
        }
        void Place(A i, uint id, out float3 w, out float3 n, out uint flags)
        {
            uint k = _Base + id;
            uint v = (uint)_VisTex.Load(int3(k & 4095u, k >> 12, 0)) * 2u;
            Inst t;
            t.a = _InstTex.Load(int3(v & 4095u, v >> 12, 0));
            t.b = _InstTex.Load(int3((v & 4095u) + 1u, v >> 12, 0));
            w = Rot(i.p.xyz * t.b.z, t.a, t.b) + t.a.xyz;
            n = Rot(i.n, t.a, t.b);
            flags = (uint)t.b.w;
        }
        #endif
        ENDHLSL
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.5
            #pragma only_renderers gles3
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fog
            struct V { float4 p:SV_POSITION; float3 w:TEXCOORD0; half3 n:TEXCOORD1; half4 c:COLOR; float3 uv:TEXCOORD2; half fog:TEXCOORD3; nointerpolation half2 f:TEXCOORD4; };
            V vert(A i, uint id:SV_InstanceID)
            {
                V o; float3 w, n; uint fl; Place(i, id, w, n, fl);
                o.w = w; o.n = n; o.p = TransformWorldToHClip(w);
                o.c = half4(Vary(Srgb(i.c.rgb), i.uv2.x, ((fl >> 2) & 255u) / 255.0), i.c.a); o.uv = float3(i.uv, i.uv2.x); o.fog = ComputeFogFactor(o.p.z);
                o.f = half2(fl & 1, (fl >> 1) & 1);
                return o;
            }
            half4 frag(V i):SV_Target
            {
                half3 c = TrashColor(i.w, i.p, normalize(i.n), i.c, i.uv.xy, i.uv.z, i.f.x, i.f.y, 1);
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
            #pragma target 3.5
            #pragma only_renderers gles3
            float4 vert(A i, uint id:SV_InstanceID):SV_POSITION { float3 w, n; uint fl; Place(i, id, w, n, fl); return ShadowPos(w, n); }
            half4 frag():SV_Target { return 0; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly" Tags { "LightMode"="DepthOnly" } ColorMask R
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.5
            #pragma only_renderers gles3
            float4 vert(A i, uint id:SV_InstanceID):SV_POSITION { float3 w, n; uint fl; Place(i, id, w, n, fl); return TransformWorldToHClip(w); }
            half frag(float4 p:SV_POSITION):SV_Target { return p.z; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals" Tags { "LightMode"="DepthNormals" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.5
            #pragma only_renderers gles3
            struct V2 { float4 p:SV_POSITION; half3 n:TEXCOORD0; };
            V2 vert(A i, uint id:SV_InstanceID) { V2 o; float3 w, n; uint fl; Place(i, id, w, n, fl); o.p = TransformWorldToHClip(w); o.n = n; return o; }
            half4 frag(V2 i):SV_Target { return half4(normalize(i.n), 0); }
            ENDHLSL
        }
    }
}
