using System;
using NUnit.Framework;

namespace NntMoba.Simulation.Tests
{
    public class MarkerStateTests
    {
        [Test]
        public void MarkerStartsAtRestAtItsSpawnPoint()
        {
            var spawn = new ArenaPoint(-4f, 2.5f);
            var marker = new MarkerState(spawn);

            Assert.That(marker.Position.X, Is.EqualTo(-4f));
            Assert.That(marker.Position.Z, Is.EqualTo(2.5f));
            Assert.That(marker.Destination, Is.EqualTo(marker.Position));
        }

        [TestCase(float.NaN, 0f)]
        [TestCase(0f, float.PositiveInfinity)]
        [TestCase(float.NegativeInfinity, 1f)]
        [TestCase(1f, float.NaN)]
        public void InvalidCoordinatesAreRejected(float x, float z)
        {
            Assert.Throws<ArgumentOutOfRangeException>(() => new ArenaPoint(x, z));
        }
    }
}
