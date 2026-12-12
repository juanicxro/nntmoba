Shader "NntMoba/ArenaFloor"
{
    Properties
    {
        _BaseColor ("Color", Color) = (0.32,0.34,0.36,1)
        _GridSize ("Floor grid spacing", Float) = 0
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
                half4 _BaseColor;
                float _GridSize;
            CBUFFER_END

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                half shade : TEXCOORD1;
            };

            Varyings Vert(float3 positionOS : POSITION, float3 normalOS : NORMAL)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(positionOS);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.shade = 0.42 + 0.58 * saturate(normalOS.y);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                half3 color = _BaseColor.rgb * i.shade;
                if (_GridSize > 0)
                {
                    float2 p = i.positionWS.xz / _GridSize;
                    float2 lines = abs(frac(p + 0.5) - 0.5) / max(fwidth(p), 0.0001);
                    color *= 1 - 0.18 * saturate(1 - min(lines.x, lines.y));
                }
                return half4(color, 1);
            }
            ENDHLSL
        }
    }
}
