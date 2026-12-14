using System;
using System.Collections.Generic;

namespace NntMoba.Simulation
{
    // All casts use the same floor plane and the same expanded MapObstacle
    // footprints as walking. The camera's visual convergence correction is never involved.
    internal static class CombatGeometry
    {
        private const float Gap = .001f * Arena.Scale;

        public static float Distance(ArenaPoint a, ArenaPoint b)
        {
            float dx = b.X - a.X, dz = b.Z - a.Z;
            return (float)Math.Sqrt(dx * dx + dz * dz);
        }

        public static ArenaPoint Direction(ArenaPoint from, ArenaPoint to, ArenaPoint fallback)
        {
            float d = Distance(from, to);
            return d < Gap ? fallback : new ArenaPoint((to.X - from.X) / d, (to.Z - from.Z) / d);
        }

        public static ArenaPoint Offset(ArenaPoint p, ArenaPoint axis, float length) =>
            new ArenaPoint(p.X + axis.X * length, p.Z + axis.Z * length);

        public static bool Visible(ArenaPoint a, ArenaPoint b) =>
            double.IsInfinity(ArenaPath.FirstObstacle(a, b, 0, true));

        // Distance to the first solid along a dash (body radius) or a beam (zero radius).
        public static float ClearRange(ArenaPoint start, ArenaPoint axis, float range, float margin) =>
            ClearRange(start, axis, range, margin, out _);

        public static float ClearRange(ArenaPoint start, ArenaPoint axis, float range, float margin, out bool blocked)
        {
            double entry = ArenaPath.FirstObstacle(start, Offset(start, axis, range), margin);
            blocked = entry <= 1;
            return blocked ? Math.Max(0, (float)(entry * range) - Gap) : range;
        }

        public static float CircleEntry(ArenaPoint start, ArenaPoint axis, ArenaPoint center, float radius)
        {
            float x = center.X - start.X, z = center.Z - start.Z;
            float along = x * axis.X + z * axis.Z, across = x * axis.Z - z * axis.X;
            float square = radius * radius - across * across;
            if (square < 0) return float.PositiveInfinity;
            float half = (float)Math.Sqrt(square);
            return along + half < 0 ? float.PositiveInfinity : Math.Max(0, along - half);
        }

        // Swept disc: the first point of contact with a body, or with the near
        // face of a solid. Keep the endpoint just outside inclusive walk bounds.
        public static float Sweep(ArenaPoint from, ArenaPoint axis, float travel,
            IReadOnlyList<CombatTarget> targets, CombatTarget moving, out CombatTarget other, out bool wall)
        {
            float fraction = (float)ArenaPath.FirstObstacle(from, Offset(from, axis, travel), Arena.MarkerRadius);
            wall = fraction <= 1;
            float best = wall ? fraction * travel : travel;
            other = null;
            const float diameter = 2 * Arena.MarkerRadius;
            for (int i = 0; i < targets.Count; i++)
            {
                var target = targets[i];
                if (target == moving || !target.Targetable || (moving == null && !target.CanClinch))
                    continue;
                float x = target.Position.X - from.X, z = target.Position.Z - from.Z;
                float along = x * axis.X + z * axis.Z, across = x * axis.Z - z * axis.X;
                if (along < 0 || Math.Abs(across) > diameter)
                    continue;
                float entry = Math.Max(0, along - (float)Math.Sqrt(diameter * diameter - across * across));
                if (entry > best || (entry == best && wall))
                    continue;
                best = entry;
                wall = false;
                other = target;
            }
            return wall ? Math.Max(0, best - Gap) : best;
        }

        // First contact of a disc with a narrow rectangle or a symmetric
        // triangle, in cast coordinates. The ground indicators use these sizes.
        public static float HitDistance(ArenaPoint from, ArenaPoint axis, CombatTarget target, float range,
            float halfWidth, bool triangle)
        {
            float x = target.Position.X - from.X, z = target.Position.Z - from.Z;
            float along = x * axis.X + z * axis.Z;
            float across = Math.Abs(x * axis.Z - z * axis.X);
            const float r = Arena.MarkerRadius;
            if (along < 0 || along > range + r || across > halfWidth + r)
                return float.PositiveInfinity;

            if (triangle)
            {
                // Project onto the sloped edge. Beyond the base use the flat cap.
                if (across * range > along * halfWidth)
                {
                    float t = Math.Min(1, (along * range + across * halfWidth) /
                        (range * range + halfWidth * halfWidth));
                    float dx = along - t * range, dz = across - t * halfWidth;
                    if (dx * dx + dz * dz > r * r)
                        return float.PositiveInfinity;
                }
            }
            float outside = Math.Max(0, across - halfWidth);
            float entry = along - (float)Math.Sqrt(Math.Max(0, r * r - outside * outside));
            return entry <= range && Visible(from, target.Position) ? Math.Max(0, entry) : float.PositiveInfinity;
        }
    }
}
