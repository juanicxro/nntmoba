using System;
using NntMoba.Simulation;

namespace NntMoba.Client
{
    public static class ArenaFraming
    {
        public const float Pitch = 60f;
        private const float Padding = Arena.BorderWidth + 2.5f * Arena.Scale;

        public static float SizeFor(float aspect)
        {
            if (!(aspect > 0f) || float.IsInfinity(aspect))
                throw new ArgumentOutOfRangeException(nameof(aspect));

            double vertical = Arena.HalfDepth * Math.Sin(Pitch * Math.PI / 180) + Padding;
            return (float)Math.Max(vertical, (Arena.HalfWidth + Padding) / aspect);
        }
    }
}
