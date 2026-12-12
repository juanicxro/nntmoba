Shader "NntMoba/TrainingFeedback"
{
    Properties
    {
        _Ghost ("Clinch", Float) = 0
        _WriteDepth ("Write depth", Float) = 0
        _Cull ("Cull", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent" "RenderType"="Transparent" }
        Pass
        {
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite [_WriteDepth]
            Cull [_Cull]
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "../ArenaProjection.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float _Ghost;
            CBUFFER_END
            struct Vertex
            {
                float3 vertex : POSITION;
                float3 normal : NORMAL;
                half4 color : COLOR;
            };
            struct Pixel
            {
                float4 clip : SV_POSITION;
                half4 color : COLOR;
            };
            Pixel Vert(Vertex v)
            {
                Pixel o;
                float3 world = TransformObjectToWorld(v.vertex);
                o.clip = TransformWorldToHClip(UprightPosition(world));
                o.color = v.color;
                if (_Ghost > .5)
                {
                    half3 n = TransformObjectToWorldNormal(v.normal);
                    half rim = pow(1 - saturate(dot(n, GetWorldSpaceNormalizeViewDir(world))), 2);
                    half value = dot(v.color.rgb, half3(.2126,.7152,.0722));
                    half3 gold = lerp(half3(.45,.12,.012), half3(1.75,.81,.14), value);
                    o.color = half4(gold + half3(2,1.1,.23) * rim, .53 + .4 * rim);
                }
                return o;
            }
            half4 Frag(Pixel i) : SV_Target { return i.color; }
            ENDHLSL
        }
    }
}
