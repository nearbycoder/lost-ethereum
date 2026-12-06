Shader "Lost/Monitor"
{
    // An old CRT showing whatever is drawn into _MainTex: scanlines, a curved glowing glass and a little flicker.
    Properties { _MainTex ("Screen", 2D) = "black" {} _Tint ("Phosphor", Color) = (0.55,1,0.7,1) _Power ("Power", Float) = 1.6 _Size ("Glass size (m), sign flips", Vector) = (-0.62, 0.46, 0, 0) }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "LostCommon.hlsl"
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            CBUFFER_START(UnityPerMaterial) half4 _Tint; float _Power; float4 _Size; CBUFFER_END
            struct V { float4 p:SV_POSITION; float2 uv:TEXCOORD0; half fog:TEXCOORD1; };
            V vert(float4 p:POSITION, float2 uv:TEXCOORD0) { V o; o.p = TransformObjectToHClip(p.xyz); o.uv = p.xy / _Size.xy + 0.5; o.fog = ComputeFogFactor(o.p.z); return o; }
            half4 frag(V i):SV_Target
            {
                float2 u = i.uv * 2 - 1;
                u *= 1 + dot(u, u) * 0.06;
                float2 uv = u * 0.5 + 0.5;
                half4 t = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, uv);
                half4 b = SAMPLE_TEXTURE2D_LOD(_MainTex, sampler_MainTex, uv, 3);
                half3 c = t.rgb * _Power + b.rgb * 0.6;
                c *= 0.82 + 0.18 * sin(uv.y * 620);
                c *= 0.96 + 0.04 * sin(_Time.y * 50);
                half edge = smoothstep(1.02, 0.9, max(abs(u.x), abs(u.y)));
                c = (c + half3(0.015, 0.035, 0.025)) * edge;
                return half4(MixFog(c, i.fog), 1);
            }
            ENDHLSL
        }
    }
}
