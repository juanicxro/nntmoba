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

// Staggered, chipped sandstone paving. Return the stone height for relief shading.
half3 Pavers(float2 p, float grain, float wear, out float height)
{
    float2 uv = p * float2(.6, .91);
    uv += .14 * float2(Pigment(p*.94), Pigment(p.yx*1.4+13)) + .045 * (grain-.5);
    uv.x *= .78 + .46 * Hash(floor(uv.y).xx+14);
    uv.x += Hash(floor(uv.y).xx) * .83;
    float2 id = floor(uv);
    float2 q = abs(frac(uv)-.5);
    float seed = Hash(id);
    float2 edge = (.5-q) * float2(1.61,1.10);
    float dist = min(min(edge.x,edge.y), (edge.x + edge.y - .07 - seed*.105)*.71);
    float aa = min(.10, .5*fwidth(uv.y));
    float joint = smoothstep(.009-aa,.028+aa,dist);
    float bevel = smoothstep(0,.089+aa,dist);
    float exposed = smoothstep(.21,.5,wear*.72 + seed*.28);
    half3 tile = lerp(half3(.29,.205,.12),half3(.52,.426,.289),seed);
    tile *= .82 + .27 * grain + .19 * (1-bevel);
    // Broken seams branch in from some corners of the older slabs.
    float seam = abs(q.x - q.y*.72 - seed*.32 + .064*(grain-.5));
    tile *= 1 - .35*(1-smoothstep(.002,.009+aa,seam))*smoothstep(.32,.5,q.x+q.y*.38)*step(.62,seed);
    half3 soil = lerp(half3(.107,.082,.045), half3(.32,.205,.103), wear);
    height = joint * (.036 + .034 * bevel) * exposed + .018*grain;
    return lerp(soil, lerp(soil*.54,tile,joint), exposed);
}

half3 ForestFloor(float2 xz, out float height)
{
    float2 p = xz / _WorldScale;
    float field = Pigment(p*.16);
    float2 warp = p + .12*float2(Pigment(p*.74),Pigment(p.yx*1.7+7));
    float patch = Pigment(warp*.59+8);
    float scatter = Pigment(warp*2.45);
    float grain = Pigment(p.yx*9.1);
    float brush = Pigment(float2(warp.x*6.8,warp.y*5.5)+scatter*.34);
    float detail = scatter*.37 + grain*.31 + brush*.32;
    float growth = field*.44 + patch*.30 + detail*.26;

    half3 earth = lerp(half3(.032,.023,.019),half3(.16,.10,.055), patch);
    half3 grass = lerp(half3(.012,.053,.047),half3(.068,.162,.066),smoothstep(.29,.65,growth));
    grass = lerp(grass,half3(.166,.235,.054),smoothstep(.43,.81,growth+.12*(brush-.5)));
    grass *= .74 + .38*detail + .15*smoothstep(.53,.61,brush);
    half3 forest = lerp(earth,grass,smoothstep(.22,.39,growth));
    float d = RoadDistance(xz) / _LaneRadius;
    float margin = d + (patch-.5)*.19 + (detail-.5)*.17;
    float stoneHeight;
    half3 path = Pavers(p,grain,patch*.55 + field*.27 + scatter*.18,stoneHeight);
    float dirt = smoothstep(.59,1.06,margin+(scatter-.5)*.22);
    path = lerp(path,earth * (1.7+.28*grain),dirt);
    float moss = smoothstep(.77,1.05,margin + .32*(growth-.48));
    float flecks = smoothstep(.76,.88,brush) * smoothstep(.42,.63,scatter);
    height = lerp(stoneHeight, .023*detail+.008*flecks, max(dirt,moss));
    return lerp(path,forest,moss) + half3(.075,.09,.028)*flecks;
}

#endif
