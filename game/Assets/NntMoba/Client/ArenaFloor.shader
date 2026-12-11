Shader "NntMoba/ArenaFloor"
{
    Properties
    {
        _Arena ("Half width, half depth, spawn offset", Vector) = (8,4,6,0)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
        Pass
        {
            Tags { "LightMode"="SRPDefaultUnlit" }
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float4 _Arena;
            CBUFFER_END

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float top : TEXCOORD1;
            };

            Varyings Vert(float3 positionOS : POSITION, float3 normalOS : NORMAL)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(positionOS);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.top = saturate(normalOS.y);
                return o;
            }

            float Stroke(float distanceToLine, float width, float pixel)
            {
                return 1 - smoothstep(width, width + pixel, abs(distanceToLine));
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float2 p = i.positionWS.xz;
                float pixel = max(length(fwidth(p)) * 0.65, 0.0001);
                float2 edge = _Arena.xy - abs(p);
                float border = min(edge.x, edge.y);
                float2 cell = abs(frac(p + 0.5) - 0.5);
                float radius = length(p);
                half3 team = p.x < 0 ? half3(0.035, 0.76, 0.84) : half3(1, 0.29, 0.12);
                half3 brass = half3(0.85, 0.61, 0.29);
                half3 floorColor = lerp(half3(0.035, 0.084, 0.12), half3(0.013, 0.032, 0.059),
                    saturate(radius / _Arena.x));
                floorColor *= 1 - 0.25 * Stroke(min(cell.x, cell.y), 0.005, pixel);
                floorColor += brass * (0.38 * Stroke(radius - 1.18, 0.014, pixel)
                    + 0.28 * Stroke(abs(p.x) + abs(p.y) - 0.59, 0.018, pixel)
                    + 0.12 * Stroke(p.x, 0.009, pixel) * step(1.18, radius));

                float spawn = length(float2(abs(p.x) - _Arena.z, p.y));
                floorColor += team * (0.17 * saturate(1.45 - spawn)
                    + 0.78 * Stroke(spawn - 0.82, 0.028, pixel)
                    + 0.38 * Stroke(spawn - 0.68, 0.009, pixel)
                    + 0.6 * Stroke(spawn, 0.085, pixel));
                floorColor += lerp(brass, team, smoothstep(3, 7, abs(p.x)))
                    * (0.64 * Stroke(border - 0.08, 0.025, pixel)
                    + 0.18 * Stroke(border - 0.2, 0.008, pixel));
                return half4(lerp(half3(0.012, 0.022, 0.04), floorColor, i.top), 1);
            }
            ENDHLSL
        }
    }
}
