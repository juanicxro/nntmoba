Shader "NntMoba/ArenaFloor"
{
    Properties
    {
        _BaseColor ("Player tint", Color) = (1, 1, 1, 1)
        _Ground ("Use terrain", Float) = 0
        _BankHeight ("Bank height", Float) = 0
        _Contact ("Ground contact", 2D) = "black" {}
        _ShowSilhouette ("Tracked player", Float) = 0
        _LaneRadius ("Lane half width", Float) = 5
        _WorldScale ("World scale", Float) = 1
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "ArenaProjection.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor;
            float4 _MapExtents;
            float _Ground;
            float _BankHeight;
            float _ShowSilhouette;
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
            // Extend only the rendered floor in perspective, leaving gameplay bounds intact.
            if (_Ground > .5 && unity_OrthoParams.w < .5)
                v.positionOS.xz *= 3;
            o.positionWS = TransformObjectToWorld(v.positionOS.xyz);
            o.positionCS = TransformWorldToHClip(UprightPosition(o.positionWS));
            o.normalWS = TransformObjectToWorldNormal(v.normalOS);
            o.pigment = v.pigment;
            return o;
        }

        half4 SurfaceNormals(Pixel i) : SV_Target { return half4(normalize(i.normalWS), 0); }
        ENDHLSL

        // The player draws after scenery. Paint only hidden fragments first,
        // then let the normal lit pass cover every visible surface.
        Pass
        {
            Name "Occluded"
            Tags { "LightMode"="SRPDefaultUnlit" }
            ZTest Greater
            ZWrite Off
            HLSLPROGRAM
            #pragma vertex Silhouette
            #pragma fragment Tint
            float4 Silhouette(Vertex v) : SV_POSITION
            {
                if (_ShowSilhouette < .5)
                    return float4(0, 0, 0, 1);
                return TransformWorldToHClip(UprightPosition(TransformObjectToWorld(v.positionOS.xyz)));
            }
            half4 Tint() : SV_Target { return half4(_BaseColor.rgb * .8, 1); }
            ENDHLSL
        }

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

            float4 _ArenaPlayerContact;

            half4 Shade(Pixel i) : SV_Target
            {
                half3 n = normalize(i.normalWS);
                half3 albedo = i.pigment.rgb;
                half emission = max(i.pigment.a, 0);
                if (_Ground > .5)
                {
                    albedo = ForestFloor(i.positionWS.xz);
                    emission = 0;
                }
                else if (_BankHeight > 0)
                {
                    albedo = BankColor(i.positionWS, albedo);
                }
                else if (i.pigment.a < 0)
                {
                    albedo *= _BaseColor.rgb;
                    emission = i.pigment.a < -1.5 ? 1.35 : .54;
                }

                InputData inputData = (InputData)0;
                inputData.positionWS = i.positionWS;
                inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(i.positionCS);
                AmbientOcclusionFactor ao = GetScreenSpaceAmbientOcclusion(inputData.normalizedScreenSpaceUV);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half3 sky = max(half3(.29,.33,.39), SampleSH(n));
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

                half3 rgb = albedo * (light + emission);
                // Soft contact inside the local selection ring, also on raised inlays.
                float2 gap = (i.positionWS.xz - _ArenaPlayerContact.xy) * _ArenaPlayerContact.z;
                half contact = saturate(1 - dot(gap, gap)) * _ArenaPlayerContact.w;
                if (i.positionWS.y < .15 && i.pigment.a >= 0)
                    rgb *= 1 - .48 * contact * contact;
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
