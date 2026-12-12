using System;
using NntMoba.Simulation;
using UnityEngine;

namespace NntMoba.Client
{
    public static class ArenaFraming
    {
        // Virtual distance and vertical FOV at 16:9 give a constant ground width
        // on any desktop aspect ratio, while keeping the orthographic projection.
        public const float Zoom = 25f, MinZoom = 16f, MaxZoom = 36f;
        public const float Fov = 40f;
        public const float Pitch = 57f, MinPitch = 55f, MaxPitch = 59f, PitchStep = 2f;
        public const float FollowSmoothness = 0.12f; // seconds
        public const float PanSpeed = 24f * Arena.Scale; // ground units per second
        public const float EdgePixels = 16f;
        public const float OverviewPitch = 60f;
        private const float Padding = Arena.BorderWidth + 2.5f * Arena.Scale;
        private static readonly float HalfWidthPerZoom = Arena.Scale * (16f / 9f) * Mathf.Tan(Fov * Mathf.Deg2Rad / 2);

        public static float PlaySize(float aspect, float zoom, float pitch)
        {
            CheckAspect(aspect);
            float halfWidth = Mathf.Min(Arena.HalfWidth, zoom * HalfWidthPerZoom);
            return Mathf.Min(halfWidth / aspect, Arena.HalfDepth * Mathf.Sin(pitch * Mathf.Deg2Rad));
        }

        public static Vector2 ClampFocus(Vector2 focus, float aspect, float size, float pitch)
        {
            float limitX = Mathf.Max(0, Arena.HalfWidth - size * aspect);
            float limitZ = Mathf.Max(0, Arena.HalfDepth - size / Mathf.Sin(pitch * Mathf.Deg2Rad));
            return new Vector2(Mathf.Clamp(focus.x, -limitX, limitX), Mathf.Clamp(focus.y, -limitZ, limitZ));
        }

        public static float OverviewSize(float aspect)
        {
            CheckAspect(aspect);
            float vertical = Arena.HalfDepth * Mathf.Sin(OverviewPitch * Mathf.Deg2Rad) + Padding;
            return Mathf.Max(vertical, (Arena.HalfWidth + Padding) / aspect);
        }

        private static void CheckAspect(float aspect)
        {
            if (!(aspect > 0f) || float.IsInfinity(aspect))
                throw new ArgumentOutOfRangeException(nameof(aspect));
        }
    }
}
