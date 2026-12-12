using System;
using System.Linq;
using NntMoba.Server;
using NUnit.Framework;

namespace NntMoba.Simulation.Tests
{
    public class ArenaLayoutTests
    {
        [Test]
        public void StructuresAndJungleAreMirrored()
        {
            Assert.That(Arena.Resources.Distinct().Count(), Is.EqualTo(4));
            Assert.That(Arena.Blocks.Count(b => b.Kind == BlockKind.Core), Is.EqualTo(2));
            Assert.That(Arena.Blocks.Count(b => b.Kind == BlockKind.Boundary), Is.EqualTo(4));
            foreach (var kind in new[] { BlockKind.InnerTower, BlockKind.OuterTower })
                Assert.That(Arena.Blocks.Count(b => b.Kind == kind), Is.EqualTo(4));

            foreach (var b in Arena.Blocks)
            {
                bool Exists(float x, float z) => Arena.Blocks.Any(c => c.Kind == b.Kind &&
                    c.X == x && c.Z == z && c.Width == b.Width && c.Depth == b.Depth && c.Height == b.Height);
                Assert.That(Exists(-b.X, b.Z) && Exists(b.X, -b.Z), Is.True);
            }

            foreach (var p in Arena.Resources)
            {
                Assert.That(Arena.Resources, Does.Contain(new ArenaPoint(-p.X, p.Z)));
                Assert.That(Arena.Resources, Does.Contain(new ArenaPoint(p.X, -p.Z)));
            }
            for (int i = 0; i < Arena.UpperLane.Count; i++)
            {
                var p = Arena.UpperLane[i];
                Assert.That(Arena.LowerLane[i], Is.EqualTo(new ArenaPoint(p.X, -p.Z)));
                Assert.That(Arena.UpperLane[Arena.UpperLane.Count - 1 - i], Is.EqualTo(new ArenaPoint(-p.X, p.Z)));
            }
        }

        [Test]
        public void BothLanesAndAllFourResourceApproachesAreTraversable()
        {
            foreach (var lane in new[] { Arena.UpperLane, Arena.LowerLane })
            {
                var marker = new MarkerState(lane[0]);
                float elapsed = 0;
                for (int i = 1; i < lane.Count; i++)
                {
                    elapsed += Walk(marker, lane[i]);
                    if (i == 2)
                    {
                        TestContext.WriteLine($"Spawn to outer tower approach: {elapsed:F2} s");
                        Assert.That(elapsed, Is.InRange(12f, 15f));
                    }
                }

                foreach (var resource in Arena.Resources.Where(p => p.Z * lane[1].Z > 0))
                {
                    var approach = new MarkerState(new ArenaPoint(resource.X, lane[1].Z));
                    float seconds = Walk(approach, resource);
                    TestContext.WriteLine($"Lane to resource center: {seconds:F2} s");
                    Assert.That(seconds, Is.InRange(4f, 6f));
                    Walk(approach, Arena.Neutral);
                }
            }
        }

        [Test]
        public void WalkableSamplesAcrossAllCorridorsAreReachableFromSpawn()
        {
            // Two-unit spacing samples even the narrow gaps between expanded blocks.
            int checkedPoints = 0;
            for (float x = -Arena.HalfWidth + Arena.Scale; x < Arena.HalfWidth; x += 2 * Arena.Scale)
            for (float z = -Arena.HalfDepth + Arena.Scale; z < Arena.HalfDepth; z += 2 * Arena.Scale)
            {
                var goal = new ArenaPoint(x, z);
                if (!Arena.IsWalkable(goal.X, goal.Z))
                    continue;

                var marker = new MarkerState(Arena.UpperLane[0]);
                Walk(marker, goal, 0.2f);
                checkedPoints++;
            }
            TestContext.WriteLine($"Reachable floor samples: {checkedPoints}");
            Assert.That(checkedPoints, Is.GreaterThan(1000));
        }

        [Test]
        public void ServerDetoursAndRejectsAnOrderInsideAWallWithoutLosingTheRoute()
        {
            var match = new Match();
            match.TryJoin(1);
            var marker = match.Left.Marker;
            Assert.That(match.TryMove(1, 0, 0), Is.True);
            match.Step(100);
            Assert.That(match.TryMove(1, 0, 22 * Arena.Scale), Is.True);
            match.Step(3 * Arena.Scale);
            Assert.That(Math.Abs(marker.Position.X), Is.GreaterThan(6 * Arena.Scale));
            Assert.That(match.TryMove(1, 0, 12 * Arena.Scale), Is.False);
            match.Step(100);
            Assert.That(marker.Position, Is.EqualTo(new ArenaPoint(0, 22 * Arena.Scale)));
        }

        private static float Walk(MarkerState marker, ArenaPoint goal, float step = 1f / 30)
        {
            if (!marker.TrySetDestination(goal.X, goal.Z))
                Assert.Fail($"No path to {goal.X}, {goal.Z}");
            float elapsed = 0;
            while (!marker.AtDestination && elapsed < 60 * Arena.Scale)
            {
                marker.Step(step);
                elapsed += step;
                if (!Arena.IsWalkable(marker.Position.X, marker.Position.Z))
                    Assert.Fail($"Blocked at {marker.Position.X}, {marker.Position.Z}");
            }
            if (!marker.AtDestination)
                Assert.Fail($"Stuck on the way to {goal.X}, {goal.Z}");
            return elapsed;
        }
    }
}
