using System;
using System.Collections.Generic;

namespace NntMoba.Simulation
{
    public enum BlockKind { Boundary, Wall, Core, InnerTower, OuterTower }

    // The same footprint creates the Unity collider and blocks movement in the simulation.
    public readonly struct ArenaBlock
    {
        public readonly BlockKind Kind;
        public readonly float X, Z, Width, Depth, Height;

        internal ArenaBlock(BlockKind kind, float x, float z, float width, float depth, float height)
        {
            Kind = kind;
            X = x * Arena.Scale;
            Z = z * Arena.Scale;
            Width = width * Arena.Scale;
            Depth = depth * Arena.Scale;
            Height = height * Arena.Scale;
        }

        public float Left => X - Width / 2;
        public float Right => X + Width / 2;
        public float Bottom => Z - Depth / 2;
        public float Top => Z + Depth / 2;

        public bool Contains(float x, float z, float margin) =>
            x >= Left - margin && x <= Right + margin &&
            z >= Bottom - margin && z <= Top + margin;
    }

    public static class Arena
    {
        // Layout values below are in design units. Apply Scale once, at the data boundary.
        public const float Scale = 1f;
        private const float Width = 144, Depth = 88;
        private const float SpawnX = 62, CoreX = 67;
        private const float LaneZ = 34, BendX = 46;
        // Keep the lane center and marker clear of the tower silhouette at 60 degrees.
        private const float InnerX = 44, OuterX = 26, TowerZ = LaneZ + 6.25f;
        private const float ResourceX = 24, ResourceZ = 14;
        private const float Rim = 1.5f;

        public const float HalfWidth = Width / 2 * Scale;
        public const float HalfDepth = Depth / 2 * Scale;
        public const float SpawnOffset = SpawnX * Scale;
        public const float LaneWidth = 10 * Scale;
        public const float BaseRadius = 9.25f * Scale;
        public const float ResourceRadius = 5.5f * Scale;
        public const float NeutralRadius = 6.5f * Scale;
        public const float MarkerRadius = 1.2f * Scale;
        public const float BorderWidth = Rim * Scale;

        // Ordered from team A to team B. Reverse for the opposite direction.
        public static readonly IReadOnlyList<ArenaPoint> UpperLane = Lane(1);
        public static readonly IReadOnlyList<ArenaPoint> LowerLane = Lane(-1);
        public static readonly IReadOnlyList<ArenaPoint> Resources = Array.AsReadOnly(new[]
        {
            Point(-ResourceX, ResourceZ), Point(ResourceX, ResourceZ),
            Point(-ResourceX, -ResourceZ), Point(ResourceX, -ResourceZ)
        });
        public static readonly ArenaPoint Neutral = Point(0, 0);
        public static readonly IReadOnlyList<ArenaBlock> Blocks = BuildBlocks();

        private static ArenaPoint Point(float x, float z) => new ArenaPoint(x * Scale, z * Scale);

        private static IReadOnlyList<ArenaPoint> Lane(int side)
        {
            float z = side * LaneZ;
            return Array.AsReadOnly(new[]
            {
                Point(-SpawnX, 0), Point(-BendX, z), Point(-OuterX, z), Point(0, z),
                Point(OuterX, z), Point(BendX, z), Point(SpawnX, 0)
            });
        }

        private static IReadOnlyList<ArenaBlock> BuildBlocks()
        {
            var blocks = new List<ArenaBlock>();
            foreach (int side in new[] { -1, 1 })
            {
                blocks.Add(new ArenaBlock(BlockKind.Boundary, side * (Width + Rim) / 2, 0, Rim, Depth, 2));
                blocks.Add(new ArenaBlock(BlockKind.Boundary, 0, side * (Depth + Rim) / 2, Width + 2 * Rim, Rim, 2));
                blocks.Add(new ArenaBlock(BlockKind.Core, side * CoreX, 0, 5, 5, 6));
                blocks.Add(new ArenaBlock(BlockKind.Wall, 0, side * 12, 12, 4, 3));
                // Join the inner ledges to break the straight path between spawns.
                blocks.Add(new ArenaBlock(BlockKind.Wall, side * 24, 0, 4, 8, 3));

                foreach (int lane in new[] { -1, 1 })
                {
                    blocks.Add(new ArenaBlock(BlockKind.InnerTower, side * InnerX, lane * TowerZ, 4, 4, 5));
                    blocks.Add(new ArenaBlock(BlockKind.OuterTower, side * OuterX, lane * TowerZ, 4, 4, 5));

                    // Author one quadrant as rectangles (minX, minZ, maxX, maxZ).
                    void Wall(float x0, float z0, float x1, float z1) =>
                        blocks.Add(new ArenaBlock(BlockKind.Wall, side * (x0 + x1) / 2,
                            lane * (z0 + z1) / 2, x1 - x0, z1 - z0, 3));

                    Wall(11, 6, 15, 17);
                    Wall(5, 22, 19, 27);
                    Wall(19, 4, 30, 7);
                    Wall(29, 22, 40, 27);
                    Wall(34, 11, 39, 22);
                    Wall(36, 4, 47, 7);
                    Wall(44, 12, 48, 19);
                    Wall(65, 16, Width / 2, Depth / 2);
                    Wall(60, 26, 65, Depth / 2);
                    Wall(55, 36, 60, Depth / 2);
                }
            }
            return blocks.AsReadOnly();
        }

        public static bool Contains(float x, float z) =>
            x >= -HalfWidth && x <= HalfWidth && z >= -HalfDepth && z <= HalfDepth;

        public static bool IsWalkable(float x, float z)
        {
            if (!Contains(x, z))
                return false;

            for (int i = 0; i < Blocks.Count; i++)
                if (Blocks[i].Contains(x, z, MarkerRadius))
                    return false;
            return true;
        }
    }
}
