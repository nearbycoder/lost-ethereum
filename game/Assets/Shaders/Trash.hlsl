#ifndef LOST_TRASH
#define LOST_TRASH
#include "LostCommon.hlsl"
// Everything made in Blender shares one look: vertex colour, baked AO in alpha, a grime and wear detail map,
// and a few material kinds told apart by a number in uv2.x (Paint, Metal, Wood, Plastic, Rubber, Cloth, Glass, Emit, Paper, Rock, Screen).
TEXTURE2D(_Grime); SAMPLER(sampler_Grime);

struct Kind { half spec, metal, emit, grime, grain; };
Kind KindOf(float k)
{
    Kind o;
    int i = (int)round(k);
    o.spec = 0.12h; o.metal = 0; o.emit = 0; o.grime = 0.6h; o.grain = 0;
    if (i == 1) { o.spec = 0.55h; o.metal = 1; o.grime = 0.9h; }
    else if (i == 2) { o.spec = 0.04h; o.grime = 0.5h; o.grain = 1; }
    else if (i == 3) { o.spec = 0.38h; o.grime = 0.35h; }
    else if (i == 4) { o.spec = 0.05h; o.grime = 0.45h; }
    else if (i == 5) { o.spec = 0.0h; o.grime = 0.7h; }
    else if (i == 6) { o.spec = 0.9h; o.grime = 0.25h; }
    else if (i == 7) { o.spec = 0.0h; o.emit = 1.6h; o.grime = 0.05h; }
    else if (i == 8) { o.spec = 0.0h; o.grime = 0.55h; }
    else if (i == 9) { o.spec = 0.05h; o.grime = 0.9h; o.grain = 2; }
    else if (i == 10) { o.spec = 0.6h; o.emit = 0.7h; o.grime = 0.1h; }
    return o;
}
// Sharp highlights from the lamps and the Burner, for puddles to catch.
half3 LampGlints(float3 w, float4 posCS, half3 n, half3 V, half power)
{
    half3 c = 0;
#if defined(_ADDITIONAL_LIGHTS)
    InputData inputData = (InputData)0;
    inputData.positionWS = w;
    inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(posCS);
    uint lc = GetAdditionalLightsCount();
    LIGHT_LOOP_BEGIN(lc)
        Light a = GetAdditionalLight(lightIndex, w, half4(1, 1, 1, 1));
        half3 h = normalize(a.direction + V);
        c += a.color * min(a.distanceAttenuation, 0.5) * pow(saturate(dot(n, h)), power) * 3.0h;
    LIGHT_LOOP_END
#endif
    return c;
}
// gold = turn the piece to solid gold; glow = lavender outline for whatever the player is pointing at
// No two pieces of the same thing come out of the ground looking alike: each a little lighter or darker,
// and cardboard and paper bleached grey by the weather in about half of them, so the heap isn't one tan mass.
// h is the piece's own 0-1 seed (Heap.Shade), the same on the heap and once it's been picked up.
half3 Vary(half3 c, float kind, float h)
{
    c *= 0.8h + 0.32h * frac(h * 7.31);
    // and a cool or a warm cast, so the pile under the dusk sun doesn't read as one orange
    c *= lerp(half3(1.04h, 1.0h, 0.94h), half3(0.86h, 0.94h, 1.1h), frac(h * 3.71));
    if (abs(kind - 8) < 0.5) c = lerp(c, dot(c, half3(0.3h, 0.55h, 0.15h)) * half3(0.9h, 0.93h, 1.0h), saturate(h * 1.5 - 0.35) * 0.8h);
    return c;
}
half3 TrashColor(float3 w, float4 posCS, half3 n, half4 vc, float2 uv, float kind, half gold, half glow, half3 tint)
{
    Kind k = KindOf(kind);
    half3 alb = vc.rgb * tint;
    half4 g;
    half wet = 0;
    if (k.grain > 1.5h && n.y > 0.8h && w.y > -0.2 && w.y < 0.3 && w.z < 1.95)
    {
        // the deck after rain: damp all over, with puddles in the low spots
        half p = SAMPLE_TEXTURE2D(_LNoise, sampler_LNoise, w.xz * 0.035 + 0.13).r * 0.65h + SAMPLE_TEXTURE2D(_LNoise, sampler_LNoise, w.xz * 0.11).g * 0.35h;
        wet = max(0.25h, smoothstep(0.61h, 0.66h, p));
    }
    if (k.grain > 1.5h)
    {
        // stone and concrete: mapped in world space so big walls and slabs get fine, even detail instead of huge blotches
        float2 q = abs(n.y) > 0.6h ? w.xz : (abs(n.x) > abs(n.z) ? w.zy : w.xy);
        half4 a = SAMPLE_TEXTURE2D(_Grime, sampler_Grime, q * 0.21);
        half4 b = SAMPLE_TEXTURE2D(_Grime, sampler_Grime, q * 1.7 + 0.37);
        half speck = SAMPLE_TEXTURE2D(_LNoise, sampler_LNoise, q * 3.1).r;
        g = half4(a.r * 0.6h + b.r * 0.4h, b.g * 0.5h, a.b, 1);
        alb *= 0.9h + (speck - 0.5h) * 0.22h;
        k.grime *= 0.55h;
        k.grain = 0;
    }
    else g = SAMPLE_TEXTURE2D(_Grime, sampler_Grime, (k.grain > 0 ? uv * float2(0.6, 2.5) : uv) * 0.9);
    // r: soft grime, g: scratches (brighter worn edges), b: rust/stain blotches, a: wood grain
    alb *= lerp(1, (g.r * 0.7h + 0.65h), k.grime);
    alb = lerp(alb, alb * 1.35h + 0.05h, g.g * k.grime * 0.6h);
    half3 rust = lerp(half3(0.42h, 0.2h, 0.1h), half3(0.22h, 0.16h, 0.12h), k.metal * 0.3h);
    alb = lerp(alb, rust * (0.7h + g.r * 0.5h), saturate(g.b * 1.6h - 0.55h) * k.grime * (k.metal * 0.7h + 0.25h));
    alb *= lerp(1, 0.75h + g.a * 0.5h, k.grain);
    half spec = k.spec, metal = k.metal, ao = vc.a;
    alb *= 1 - wet * 0.35h;
    if (gold > 0.5h)
    {
        half l = dot(alb, half3(0.3h, 0.5h, 0.2h));
        alb = half3(1.0h, 0.72h, 0.22h) * (0.55h + l * 0.9h);
        spec = 0.8h; metal = 1;
    }
    half3 V = normalize(GetWorldSpaceViewDir(w));
    half3 c = LLight(w, posCS, n, alb, ao, 0, spec, V);
    if (spec > 0.01h) c = Shine(c, n, V, alb, spec, metal, ao);
    if (wet > 0)
    {
        // a still puddle is a mirror: the painted dusk sky and sharp lamp glints, strongest at grazing angles
        half f = 0.02h + 0.98h * pow(1 - saturate(dot(n, V)), 5);
        half pud = saturate((wet - 0.25h) / 0.75h);
        c *= 1 - pud * 0.2h;
        c = lerp(c, EnvSky(reflect(-V, n)) * 0.85h, f * (0.3h + 0.7h * pud) * ao);
        c += LampGlints(w, posCS, n, V, lerp(60.0h, 900.0h, pud)) * (0.3h + 0.7h * pud) * ao;
    }
    c += vc.rgb * tint * k.emit;
    half f = pow(1 - saturate(dot(n, V)), 2.5h);
    if (gold > 0.5h)
    {
        half tw = SAMPLE_TEXTURE2D(_LNoise, sampler_LNoise, w.xz * 0.9 + w.y * 0.7 + _Time.y * 0.15).r;
        c += half3(1.0h, 0.75h, 0.3h) * (0.25h + f * 0.9h + pow(saturate(tw * 1.6h - 0.6h), 6) * 6);
    }
    if (glow > 0.5h) c += half3(0.62h, 0.55h, 1.0h) * (0.12h + f * 1.4h) * (0.75h + 0.25h * sin(_Time.y * 7));
    return c;
}
#endif
