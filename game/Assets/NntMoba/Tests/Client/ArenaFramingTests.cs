using System;
using NntMoba.Simulation;
using NUnit.Framework;

namespace NntMoba.Client.Tests
{
    public class ArenaFramingTests
    {
        [TestCase(16, 9)]
        [TestCase(20, 9)]
        [TestCase(4, 3)]
        public void EntireFloorAndBothSpawnsFitWithAMargin(int width, int height)
        {
            float aspect = (float)width / height;
            float size = ArenaFraming.SizeFor(aspect);
            double pitch = ArenaFraming.Pitch * Math.PI / 180;
            double halfWidth = size * aspect;
            double floorDepth = Arena.HalfDepth * Math.Sin(pitch);
            Assert.That(halfWidth - Arena.HalfWidth, Is.GreaterThan(0.5));
            Assert.That(size - floorDepth, Is.GreaterThan(0.5));
            Assert.That(halfWidth, Is.GreaterThan(Arena.SpawnOffset + 0.85f));
            Assert.That(Math.Max(Arena.HalfWidth / halfWidth, floorDepth / size),
                Is.GreaterThan(0.8), "The floor should fill most of at least one screen axis.");
        }

        [TestCase(0f)]
        [TestCase(-1f)]
        [TestCase(float.NaN)]
        [TestCase(float.PositiveInfinity)]
        public void InvalidAspectIsRejected(float aspect)
        {
            Assert.Throws<ArgumentOutOfRangeException>(() => ArenaFraming.SizeFor(aspect));
        }
    }
}
