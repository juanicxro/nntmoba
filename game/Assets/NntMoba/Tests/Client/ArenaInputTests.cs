using NUnit.Framework;
using UnityEngine;

namespace NntMoba.Client.Tests
{
    public class ArenaInputTests
    {
        [Test]
        public void TiltedRayProjectsOntoTheFloor()
        {
            var ray = new Ray(new Vector3(2, 10, -8), new Vector3(0, -1, 1));
            Assert.That(ArenaInput.TryProject(ray, out var point), Is.True);
            Assert.That(point.X, Is.EqualTo(2).Within(0.0001f));
            Assert.That(point.Z, Is.EqualTo(2).Within(0.0001f));
        }

        [TestCase(Simulation.Arena.HalfWidth + 1, -1)]
        [TestCase(0, 1)]
        [TestCase(0, 0)]
        public void MissingTheFloorDoesNotIssueACommand(float x, float directionY)
        {
            var ray = new Ray(new Vector3(x, 10, 0), new Vector3(0, directionY, 0.1f));
            Assert.That(ArenaInput.TryProject(ray, out _), Is.False);
        }
    }
}
