Shader "NntMoba/ArenaFloor"
{
    Properties
    {
        _BaseColor ("Player tint", Color) = (1, 1, 1, 1)
        _Ground ("Use terrain", Float) = 0
        _LaneRadius ("Lane half width", Float) = 5
        _WorldScale ("World scale", Float) = 1
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor;
            float _Ground;
            float _LaneRadius;
            float _WorldScale;
        CBUFFER_END

        struct Vertex
        {
            float4 positionOS : POSITION;
            float3 normalOS : NORMAL;
            float4 pigment : COLOR;
        };

        struct Pixel
        {
            float4 positionCS : SV_POSITION;
            float3 positionWS : TEXCOORD0;
            half3 normalWS : TEXCOORD1;
            half4 pigment : TEXCOORD2;
        };

        Pixel SurfaceVertex(Vertex v)
        {
            Pixel o;
            o.positionWS = TransformObjectToWorld(v.positionOS.xyz);
            o.positionCS = TransformWorldToHClip(o.positionWS);
            o.normalWS = TransformObjectToWorldNormal(v.normalOS);
            o.pigment = v.pigment;
            return o;
        }

        half4 SurfaceNormals(Pixel i) : SV_Target { return half4(normalize(i.normalWS), 0); }
        ENDHLSL

        Pass
        {
            Name "Painted stone"
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex SurfaceVertex
            #pragma fragment Shade
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "ArenaTerrain.hlsl"

            half4 Shade(Pixel i) : SV_Target
            {
                half3 n = normalize(i.normalWS);
                half3 albedo = i.pigment.rgb;
                half emission = max(i.pigment.a, 0);
                if (_Ground > .5)
                {
                    float height;
                    albedo = ForestFloor(i.positionWS.xz, height);
                    float3 displaced = i.positionWS + float3(0, height * _WorldScale, 0);
                    float3 relief = normalize(cross(ddy(displaced), ddx(displaced)));
                    n = relief * sign(relief.y);
                    emission = 0;
                }
                else
                {
                    // Broad washes, sharp lichen flecks and grain also cover the vertical faces.
                    float2 st = (i.positionWS.xz + i.positionWS.y * float2(.52,.85));
                    half wash = Pigment(st * 1.24);
                    half fleck = Pigment(st.yx * 10.3);
                    half vein = Pigment(st * float2(2.1,5.3) + fleck*.46);
                    albedo *= .63 + .26 * wash + .16 * fleck + .19*vein + .11*smoothstep(.61,.68,vein);
                    if (i.pigment.a < 0)
                        albedo *= _BaseColor.rgb;
                    if (i.pigment.a < -1.5)
                        emission = 1.8;
                }

                InputData inputData = (InputData)0;
                inputData.positionWS = i.positionWS;
                inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(i.positionCS);
                AmbientOcclusionFactor ao = GetScreenSpaceAmbientOcclusion(inputData.normalizedScreenSpaceUV);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half3 sky = max(half3(.10,.14,.19), SampleSH(n));
                half3 light = sky * ao.indirectAmbientOcclusion;
                half diffuse = saturate(dot(n,sun.direction));
                light += sun.color * (diffuse * sun.shadowAttenuation * ao.directAmbientOcclusion);

                #if defined(_ADDITIONAL_LIGHTS) || USE_CLUSTER_LIGHT_LOOP
                    uint count = GetAdditionalLightsCount();
                    LIGHT_LOOP_BEGIN(count)
                        Light local = GetAdditionalLight(lightIndex, i.positionWS);
                        light += local.color * min(1.6, local.distanceAttenuation) * saturate(dot(n, local.direction));
                    LIGHT_LOOP_END
                #endif

                // Broad bands of sunlight break up the forest floor without hiding the lane.
                half sunPatch = Pigment(i.positionWS.xz*.14 + float2(0,42));
                light *= .79 + .31 * smoothstep(.18,.74,sunPatch);
                half3 rgb = albedo * (light + emission);
                // Use eye-space depth for a gentle gradient with the orthographic camera.
                half fog = ComputeFogFactorZ0ToFar(-TransformWorldToView(i.positionWS).z);
                return half4(MixFog(rgb, fog), 1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ColorMask 0
            HLSLPROGRAM
            #pragma vertex ShadowVertex
            #pragma fragment ShadowPassFragment
            #include "Packages/com.unity.render-pipelines.universal/Shaders/ShadowCasterPass.hlsl"
            Varyings ShadowVertex(Vertex v)
            {
                Attributes caster = (Attributes)0;
                caster.positionOS = v.positionOS;
                caster.normalOS = v.normalOS;
                // The selection ring is painted on the floor.
                if (v.pigment.a < -1.5)
                    caster.positionOS.y -= 2;
                return ShadowPassVertex(caster);
            }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ColorMask R
            HLSLPROGRAM
            #pragma vertex SurfaceVertex
            #pragma fragment Depth
            float Depth(Pixel i) : SV_Target { return i.positionCS.z; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode"="DepthNormals" }
            HLSLPROGRAM
            #pragma vertex SurfaceVertex
            #pragma fragment SurfaceNormals
            ENDHLSL
        }
    }
}
