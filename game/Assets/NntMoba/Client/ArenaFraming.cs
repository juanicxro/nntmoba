using System;
using NntMoba.Simulation;
using UnityEngine;

namespace NntMoba.Client
{
    public static class ArenaFraming
    {
        // Distance along the view axis to the center of the body, in unscaled arena units.
        public const float Zoom = 74f, MinZoom = 60f, MaxZoom = 88f;
        public const float Fov = 27f;
        public const float Yaw = 8f;
        public const float Pitch = 56f, MinPitch = 55f, MaxPitch = 58f, PitchStep = 1f;
        public const float FollowSmoothness = 0.12f; // seconds
        public const float PanSpeed = 24f * Arena.Scale; // ground units per second
        public const float EdgePixels = 16f;
        public const float OverviewPitch = 60f;
        private const float Padding = Arena.BorderWidth + 2.5f * Arena.Scale;

        public static Vector2 ClampFocus(Vector2 focus, float aspect, float zoom, float pitch)
        {
            CheckAspect(aspect);
            // Keep the outer lanes and both spawns near the center. Clamping the far
            // corners of a perspective frustum would push the player off screen.
            float halfHeight = zoom * Arena.Scale * Mathf.Tan(Fov * Mathf.Deg2Rad / 2);
            float insetX = Mathf.Min(Arena.HalfWidth - Arena.SpawnOffset, halfHeight * aspect * .45f);
            // Bias the view into the arena near the lanes, without hiding the near edge.
            float insetZ = Mathf.Min(1.35f * Arena.LaneWidth, halfHeight * .62f / Mathf.Sin(pitch * Mathf.Deg2Rad));
            float x = Arena.HalfWidth - insetX, z = Arena.HalfDepth - insetZ;
            return new Vector2(Mathf.Clamp(focus.x, -x, x), Mathf.Clamp(focus.y, -z, z));
        }

        public static float OverviewSize(float aspect)
        {
            CheckAspect(aspect);
            float pitch = OverviewPitch * Mathf.Deg2Rad;
            float vertical = Arena.HalfDepth * Mathf.Sin(pitch) + ArenaGreybox.TowerHeight * Mathf.Cos(pitch);
            return Mathf.Max(vertical, (Arena.HalfWidth + Padding) / aspect);
        }

        private static void CheckAspect(float aspect)
        {
            if (!(aspect > 0f) || float.IsInfinity(aspect))
                throw new ArgumentOutOfRangeException(nameof(aspect));
        }
    }
}
