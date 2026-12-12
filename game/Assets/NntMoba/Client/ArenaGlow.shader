Shader "NntMoba/CrystalVolume"
{
    Properties
    {
        [HDR] _BaseColor ("Light", Color) = (1,1,1,1)
        _Radius ("Radius", Float) = 1
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent" "RenderType"="Transparent" }
        Pass
        {
            Blend One One
            ZWrite Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            #include "ArenaProjection.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                float _Radius;
            CBUFFER_END
            struct Pixel
            {
                float4 clip : SV_POSITION;
                float3 position : TEXCOORD0;
                float3 center : TEXCOORD1;
            };
            Pixel Vert(float3 p : POSITION)
            {
                Pixel o;
                float3 center = TransformObjectToWorld(float3(0,0,0));
                o.center = UprightPosition(center);
                o.position = TransformObjectToWorld(p) + (o.center - center);
                o.clip = TransformWorldToHClip(o.position);
                return o;
            }
            half4 Frag(Pixel i) : SV_Target
            {
                float2 uv = GetNormalizedScreenSpaceUV(i.clip);
                float rawDepth = SampleSceneDepth(uv);
                float depth = unity_OrthoParams.w > .5
                    ? LinearDepthToEyeDepth(rawDepth) : LinearEyeDepth(rawDepth, _ZBufferParams);
                float3 ray = -GetWorldSpaceNormalizeViewDir(i.position);
                float3 p = (i.position - i.center) / _Radius;
                // Integrate the luminous mist only along the visible portion of the sphere.
                float mid = -dot(p,ray);
                float halfChord = sqrt(saturate(1 - dot(p,p) + mid*mid));
                float start = mid - halfChord;
                // Eye depth measures distance along the camera axis, not along the pixel ray.
                float axis = max(.001, -TransformWorldToViewDir(ray).z);
                float stop = min(mid + halfChord, (depth + TransformWorldToView(i.position).z) / (_Radius * axis));
                float stepSize = max(0, stop-start) / 8;
                float density = 0;
                [unroll] for (int j=0; j<8; j++)
                {
                    float3 samplePos = p + ray * (start + (j+.5) * stepSize);
                    density += exp2(-7 * dot(samplePos, samplePos));
                }
                half pulse = 1.2 + .12 * sin(2 * _Time.y + unity_ObjectToWorld._m03);
                return half4(_BaseColor.rgb * (pulse * density * stepSize), 0);
            }
            ENDHLSL
        }
    }
}
