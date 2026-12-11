using System;

namespace NntMoba.Simulation
{
    public readonly struct ArenaPoint
    {
        public float X { get; }
        public float Z { get; }

        public ArenaPoint(float x, float z)
        {
            if (float.IsNaN(x) || float.IsInfinity(x))
                throw new ArgumentOutOfRangeException(nameof(x));
            if (float.IsNaN(z) || float.IsInfinity(z))
                throw new ArgumentOutOfRangeException(nameof(z));

            X = x;
            Z = z;
        }
    }
}
