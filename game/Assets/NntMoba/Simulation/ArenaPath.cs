using System;
using System.Collections.Generic;

namespace NntMoba.Simulation
{
    // Static map: cache visible edges between clearance corners once, then attach
    // the start and goal for each click. Both the local marker and Match use this.
    internal static class ArenaPath
    {
        private static readonly ArenaPoint[] corners = BuildCorners();
        private static readonly double[,] edges = BuildEdges();

        private static ArenaPoint[] BuildCorners()
        {
            var points = new List<ArenaPoint>();
            const float gap = Arena.MarkerRadius + 0.05f * Arena.Scale;
            foreach (var block in Arena.Blocks)
            {
                Add(block.Left - gap, block.Bottom - gap);
                Add(block.Left - gap, block.Top + gap);
                Add(block.Right + gap, block.Bottom - gap);
                Add(block.Right + gap, block.Top + gap);
            }
            return points.ToArray();

            void Add(float x, float z)
            {
                if (Arena.IsWalkable(x, z))
                    points.Add(new ArenaPoint(x, z));
            }
        }

        private static double[,] BuildEdges()
        {
            var result = new double[corners.Length, corners.Length];
            for (int i = 0; i < corners.Length; i++)
                for (int j = 0; j < i; j++)
                    result[i, j] = result[j, i] = VisibleDistance(corners[i], corners[j]);
            return result;
        }

        private static double Distance(ArenaPoint a, ArenaPoint b)
        {
            double dx = b.X - (double)a.X, dz = b.Z - (double)a.Z;
            return Math.Sqrt(dx * dx + dz * dz);
        }

        // Clip the entire segment against each expanded footprint, including its edges.
        private static double VisibleDistance(ArenaPoint a, ArenaPoint b)
        {
            return double.IsInfinity(FirstObstacle(a, b, Arena.MarkerRadius, true))
                ? Distance(a, b) : double.PositiveInfinity;
        }

        // Fraction along a -> b. A* only needs to know if any footprint blocks
        // the segment. Forced movement needs the nearest one, in either direction.
        internal static double FirstObstacle(ArenaPoint a, ArenaPoint b, float r, bool any = false)
        {
            double first = double.PositiveInfinity;
            for (int i = 0; i < Arena.Blocks.Count; i++)
            {
                var block = Arena.Blocks[i];
                double enter = 0, exit = 1;
                if (Clip(a.X, b.X, block.Left - r, block.Right + r, ref enter, ref exit) &&
                    Clip(a.Z, b.Z, block.Bottom - r, block.Top + r, ref enter, ref exit))
                {
                    if (any) return enter;
                    first = Math.Min(first, enter);
                }
            }
            return first;
        }

        private static bool Clip(double a, double b, double min, double max, ref double enter, ref double exit)
        {
            if (a == b)
                return a >= min && a <= max;

            double t0 = (min - a) / (b - a), t1 = (max - a) / (b - a);
            enter = Math.Max(enter, Math.Min(t0, t1));
            exit = Math.Min(exit, Math.Max(t0, t1));
            return enter <= exit;
        }

        public static bool TryPlan(ArenaPoint start, ArenaPoint goal, Stack<ArenaPoint> turns)
        {
            if (!double.IsInfinity(VisibleDistance(start, goal)))
            {
                turns.Clear();
                return true;
            }

            // A* with straight-line distance as the lower bound.
            int count = corners.Length;
            var costs = new double[count];
            var estimates = new double[count];
            var previous = new int[count];
            var visited = new bool[count];
            for (int i = 0; i < count; i++)
            {
                costs[i] = VisibleDistance(start, corners[i]);
                estimates[i] = Distance(corners[i], goal);
                previous[i] = -1;
            }

            while (true)
            {
                int next = -1;
                double best = double.PositiveInfinity;
                for (int i = 0; i < count; i++)
                {
                    if (!visited[i] && costs[i] + estimates[i] < best)
                    {
                        best = costs[i] + estimates[i];
                        next = i;
                    }
                }
                if (next < 0)
                    return false;

                if (!double.IsInfinity(VisibleDistance(corners[next], goal)))
                {
                    turns.Clear();
                    for (int i = next; i >= 0; i = previous[i])
                        turns.Push(corners[i]);
                    return true;
                }

                visited[next] = true;
                for (int i = 0; i < count; i++)
                {
                    double cost = costs[next] + edges[next, i];
                    if (visited[i] || cost >= costs[i])
                        continue;
                    costs[i] = cost;
                    previous[i] = next;
                }
            }
        }
    }
}
