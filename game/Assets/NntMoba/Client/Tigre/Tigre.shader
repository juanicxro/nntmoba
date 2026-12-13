Shader "NntMoba/Tigre"
{
    Properties
    {
        [MainTexture] [NoScaleOffset] _BaseMap ("Albedo", 2D) = "white" {}
        [Normal] [NoScaleOffset] _NormalMap ("Normal", 2D) = "bump" {}
        [NoScaleOffset] _SurfaceMap ("Heat mask / roughness / metallic", 2D) = "white" {}
        [NoScaleOffset] _EmberMap ("Thermal gradient", 2D) = "black" {}
        _EmberStrength ("Hot radiance", Float) = 6.65
        _Heated ("Lombra", Float) = 0
        _Clinch ("Clinch", Float) = 0
        _BaseColor ("Team silhouette", Color) = (1, 1, 1, 1)
        _ShowSilhouette ("Tracked player", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry+11" }
        Cull Off
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "../ArenaProjection.hlsl"

        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor;
            half _EmberStrength;
            half _Heated;
            half _Clinch;
            half _ShowSilhouette;
        CBUFFER_END
        struct Vertex
        {
            float4 positionOS : POSITION;
            float3 normalOS : NORMAL;
            float4 tangentOS : TANGENT;
            float2 uv : TEXCOORD0;
        };
        struct Pixel
        {
            float4 positionCS : SV_POSITION;
            float3 positionWS : TEXCOORD0;
            half3 normalWS : TEXCOORD1;
            half4 tangentWS : TEXCOORD2;
            float2 uv : TEXCOORD3;
        };
        Pixel Skin(Vertex v)
        {
            Pixel o;
            o.positionWS = TransformObjectToWorld(v.positionOS.xyz);
            o.positionCS = TransformWorldToHClip(UprightPosition(o.positionWS));
            o.normalWS = TransformObjectToWorldNormal(v.normalOS);
            o.tangentWS = half4(TransformObjectToWorldDir(v.tangentOS.xyz), v.tangentOS.w * GetOddNegativeScale());
            o.uv = v.uv;
            return o;
        }
        ENDHLSL

        Pass
        {
            Name "Occluded"
            Tags { "LightMode"="SRPDefaultUnlit" }
            ZTest Greater
            ZWrite Off
            Cull Back
            HLSLPROGRAM
            #pragma vertex Silhouette
            #pragma fragment Tint
            float4 Silhouette(Vertex v, out float height : TEXCOORD0) : SV_POSITION
            {
                float3 world = TransformObjectToWorld(v.positionOS.xyz);
                height = world.y;
                if (_ShowSilhouette < .5) return float4(0, 0, 0, 1);
                return TransformWorldToHClip(UprightPosition(world));
            }
            half4 Tint(float height : TEXCOORD0) : SV_Target
            {
                // Raised paving stones and the selection circle can overlap the soles.
                clip(height - .15);
                return half4(_BaseColor.rgb * .8, 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "Tigre"
            Tags { "LightMode"="UniversalForwardOnly" }
            Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Skin
            #pragma fragment Shade
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            TEXTURE2D(_NormalMap); SAMPLER(sampler_NormalMap);
            TEXTURE2D(_SurfaceMap); SAMPLER(sampler_SurfaceMap);
            TEXTURE2D(_EmberMap); SAMPLER(sampler_EmberMap);

            half4 Shade(Pixel i, FRONT_FACE_TYPE side : FRONT_FACE_SEMANTIC) : SV_Target
            {
                half3 albedo = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).rgb;
                half3 surface = SAMPLE_TEXTURE2D(_SurfaceMap, sampler_SurfaceMap, i.uv).rgb;
                half3 ts = UnpackNormal(SAMPLE_TEXTURE2D(_NormalMap, sampler_NormalMap, i.uv));
                half3 binormal = cross(i.normalWS, i.tangentWS.xyz) * i.tangentWS.w;
                half3 n = normalize(ts.x * i.tangentWS.xyz + ts.y * binormal + ts.z * i.normalWS);
                n *= IS_FRONT_VFACE(side, 1, -1);
                half3 eye = GetWorldSpaceNormalizeViewDir(i.positionWS);
                AmbientOcclusionFactor ao = GetScreenSpaceAmbientOcclusion(GetNormalizedScreenSpaceUV(i.positionCS));
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half3 sky = max(half3(.32,.32,.38), SampleSH(n)) * ao.indirectAmbientOcclusion;
                half3 key = sun.color * (sun.shadowAttenuation * ao.directAmbientOcclusion);
                half facing = saturate(dot(n, sun.direction));
                half rim = Pow4(1 - saturate(dot(n, eye)));
                half alpha = 1;
                BRDFData brdf;
                InitializeBRDFData(albedo, surface.b, 0, 1 - surface.g, alpha, brdf);
                half3 spec = brdf.specular * DirectBRDFSpecular(brdf, n, sun.direction, eye);
                half3 fill = half3(.21,.17,.16) * saturate(dot(n, eye));
                half3 rgb = albedo * (sky + fill) + key * (albedo * lerp(.15, 1, facing) + min(spec, 1) * facing);
                rgb += rim * (albedo + .08) * half3(.54,.47,.38);

                // The GLB's RGB ramp was evaluated in linear light. Filter the
                // colors, not a threshold on the mask, to keep thin stripes at MOBA scale.
                half3 ember = SAMPLE_TEXTURE2D_BIAS(_EmberMap, sampler_EmberMap, i.uv, -.35).rgb;
                // Reserve the brightest gold for the hot core under URP tone mapping.
                ember.gb *= half2(.18 + .32 * ember.b, .28);
                half spill = SAMPLE_TEXTURE2D_LOD(_EmberMap, sampler_EmberMap, i.uv, 4).r;
                half3 bounce = albedo * (spill * 2.3 + surface.r) * half3(1,.26,.045);
                rgb += _Heated * (_EmberStrength * ember + bounce);
                half value = dot(rgb, half3(.2126,.7152,.0722));
                half3 gold = half3(.43,.095,.01) + half3(1.8,.95,.19) * (value + rim);
                rgb = lerp(rgb, gold, _Clinch);
                half fog = ComputeFogFactorZ0ToFar(-TransformWorldToView(i.positionWS).z);
                return half4(MixFog(rgb, fog), lerp(1, .54 + rim * .4, _Clinch));
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ColorMask 0
            HLSLPROGRAM
            #pragma vertex ShadowPassVertex
            #pragma fragment ShadowPassFragment
            #include "Packages/com.unity.render-pipelines.universal/Shaders/ShadowCasterPass.hlsl"
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ColorMask R
            HLSLPROGRAM
            #pragma vertex Skin
            #pragma fragment Depth
            float Depth(Pixel i) : SV_Target { return i.positionCS.z; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode"="DepthNormals" }
            HLSLPROGRAM
            #pragma vertex Skin
            #pragma fragment Normals
            half4 Normals(Pixel i) : SV_Target { return half4(normalize(i.normalWS), 0); }
            ENDHLSL
        }
    }
}
