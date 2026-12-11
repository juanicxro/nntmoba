using NntMoba.Simulation;
using UnityEngine;

namespace NntMoba.Client
{
    public static class ArenaProjection
    {
        public static Vector3 ToWorld(ArenaPoint point, float height)
        {
            return new Vector3(point.X, height, point.Z);
        }

        public static ArenaPoint FromWorld(Vector3 point)
        {
            return new ArenaPoint(point.x, point.z);
        }
    }
}
