#ifndef NNTMOBA_TERRAIN_INCLUDED
#define NNTMOBA_TERRAIN_INCLUDED

float4 _Segments[32]; // start.xz and delta.xz, sourced from the lane waypoints
int _SegmentCount;
TEXTURE2D(_Contact);
SAMPLER(sampler_Contact);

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

// Broken washes of stone, exposed only on parts of the track. There are
// no regularly spaced seams or outlines between patches.
half WornStone(float2 p, float erosion)
{
    float2 q = p * float2(.36, .55) + erosion * .23;
    float2 cell = floor(q);
    float2 uv = frac(q);
    float first = 8, second = 8, tint = 0;
    [unroll] for (int y = -1; y <= 1; y++)
    [unroll] for (int x = -1; x <= 1; x++)
    {
        float2 offset = float2(x,y);
        float2 id = cell + offset;
        float2 site = .15 + .7 * float2(Hash(id), Hash(id + 8.71));
        float2 delta = offset + site - uv;
        float d = dot(delta, delta);
        if (d < first)
            tint = site.x;
        second = min(second, max(first, d));
        first = min(first, d);
    }
    return lerp(.87, .98 + tint * .12, smoothstep(.015, .10, second - first));
}

half3 BankColor(float3 position, half3 stone)
{
    float2 st = (position.xz + position.y * float2(.29, .41)) / _WorldScale;
    float height = saturate(position.y / _BankHeight);
    half wash = Pigment(st * .38);
    half fleck = Pigment(st * 1.46 + wash * .45);
    half grain = Pigment(st * 3.25 + .52 * fleck);
    half light = .58 * wash + .26 * fleck + .16 * grain;
    half3 earth = lerp(half3(.025,.064,.051), half3(.162,.232,.081), light);
    half cover = smoothstep(.90, 1.01, height + (light - .49) * 1.25);
    half3 face = stone * (.69 + .52 * light + .10 * grain);
    return lerp(face, earth, cover);
}

half3 ForestFloor(float2 xz)
{
    float2 p = xz / _WorldScale;
    half contact = SAMPLE_TEXTURE2D(_Contact, sampler_Contact, .5 + .5 * xz / _MapExtents.xy).r;
    half broad = Pigment(p * .116);
    half wash = Pigment(p * .32 + 17);
    half grain = Pigment(p * 1.18 + .48 * wash);
    half wear = Pigment(p * 2.5 + grain * .52);
    half3 grass = lerp(half3(.018,.055,.052), half3(.137,.221,.074), .62 * broad + .38 * wash);
    half3 path = lerp(half3(.174,.218,.209), half3(.315,.311,.231), .68 * broad + .32 * wash);
    path *= lerp(1, WornStone(p, grain), smoothstep(.26, .74, wash * .78 + grain * .22));
    grass *= .85 + .14 * smoothstep(.3, .69, grain) + .16 * wear;

    float d = RoadDistance(xz) / _LaneRadius;
    grass *= lerp(1.09, .76, smoothstep(1, 3.4, d));
    float offset = .37 * (wash - .5) + .26 * (broad - .5) + .21 * (grain - .5) + .1 * (wear - .5);
    float edge = d + offset;
    half moss = smoothstep(.55, 1.12, edge);
    half3 ground = lerp(path, grass, smoothstep(.94, 1.04, edge));
    ground = lerp(ground, grass, .54 * moss);
    ground *= .88 + .12 * wash + .08 * grain + .04 * wear;
    ground *= lerp(half3(1,1,1), half3(.35,.43,.57), contact);

    // Beyond the solid boundary, fade into an unplayable matte surround.
    float2 outside = max(abs(xz) - _MapExtents.xy, 0) / _WorldScale;
    half3 surround = grass * half3(.29,.42,.65) + half3(.007,.014,.018);
    return lerp(ground, surround, smoothstep(0, 4, length(outside)));
}

#endif
