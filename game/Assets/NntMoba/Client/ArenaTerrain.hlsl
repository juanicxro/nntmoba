#ifndef NNTMOBA_TERRAIN_INCLUDED
#define NNTMOBA_TERRAIN_INCLUDED

float4 _Segments[32]; // start.xz and delta.xz, sourced from the lane waypoints
int _SegmentCount;

float Hash(float2 p)
{
    float3 h = frac(p.xyx * float3(.1031, .1030, .0973));
    h += dot(h, h.yzx + 33.33);
    return frac((h.x + h.y) * h.z);
}

float Pigment(float2 p)
{
    // Rotate the sampling lattice away from the axes of the arena.
    p = mul(float2x2(.8,.6,-.6,.8), p);
    float2 f = frac(p);
    float2 i = floor(p);
    f = f * f * (3 - 2 * f);
    return lerp(lerp(Hash(i), Hash(i + float2(1,0)), f.x),
                lerp(Hash(i + float2(0,1)), Hash(i+1), f.x), f.y);
}

float RoadDistance(float2 p)
{
    float nearest = 1e6;
    [loop] for (int i = 0; i < _SegmentCount; ++i)
    {
        float2 delta = _Segments[i].zw;
        float2 offset = p - _Segments[i].xy;
        offset -= delta * saturate(dot(offset, delta) / max(.001, dot(delta, delta)));
        nearest = min(nearest, dot(offset, offset));
    }
    return sqrt(nearest);
}

half3 ForestFloor(float2 xz)
{
    float2 p = xz / _WorldScale;
    half broad = Pigment(p * .105);
    half wash = Pigment(p * .29 + 17);
    half3 grass = lerp(half3(.085,.106,.066), half3(.14,.168,.104), .78 * broad + .22 * wash);
    half3 path = lerp(half3(.32,.29,.235), half3(.39,.357,.298), .70 * broad + .30 * wash);

    // Keep the lane centerline and nominal width. Only soften the painted edge.
    float d = RoadDistance(xz) / _LaneRadius;
    float offset = .18 * (wash - .5) + .09 * (broad - .5);
    half3 ground = lerp(path, grass, smoothstep(.73, 1.27, d + offset));

    // Beyond the solid boundary, fade into an unplayable matte surround.
    float2 outside = max(abs(xz) - _MapExtents.xy, 0) / _WorldScale;
    return lerp(ground, half3(.032,.046,.044), smoothstep(0, 6, length(outside)));
}

#endif
