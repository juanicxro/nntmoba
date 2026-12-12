using System;
using NntMoba.Simulation;
using NUnit.Framework;
using UnityEngine;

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
            float size = ArenaFraming.OverviewSize(aspect);
            double pitch = ArenaFraming.OverviewPitch * Math.PI / 180;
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
            Assert.Throws<ArgumentOutOfRangeException>(() => ArenaFraming.OverviewSize(aspect));
            Assert.Throws<ArgumentOutOfRangeException>(() => ArenaFraming.PlaySize(aspect, 25, 57));
        }

        [TestCase(16f / 9)]
        [TestCase(20f / 9)]
        [TestCase(4f / 3)]
        public void DefaultViewShowsAboutAQuarterOfTheArena(float aspect)
        {
            float size = ArenaFraming.PlaySize(aspect, ArenaFraming.Zoom, ArenaFraming.Pitch);
            Assert.That(size * aspect / Arena.HalfWidth, Is.InRange(0.2f, 0.25f));
            Assert.That(ArenaFraming.Pitch, Is.InRange(55f, 60f));
        }

        [TestCase(16f / 9)]
        [TestCase(20f / 9)]
        [TestCase(4f / 3)]
        [TestCase(0.5f)]
        public void EvenAtZoomAndPitchLimitsTheFootprintStaysOnTheFloor(float aspect)
        {
            foreach (float zoom in new[] { ArenaFraming.MinZoom, ArenaFraming.MaxZoom })
            foreach (float pitch in new[] { ArenaFraming.MinPitch, ArenaFraming.MaxPitch })
            foreach (float side in new[] { -1f, 1f })
            {
                float size = ArenaFraming.PlaySize(aspect, zoom, pitch);
                var corner = ArenaFraming.ClampFocus(Vector2.one * side * 1000, aspect, size, pitch);
                float depth = size / Mathf.Sin(pitch * Mathf.Deg2Rad);
                Assert.That(side * corner.x + size * aspect, Is.EqualTo(Arena.HalfWidth).Within(0.001f));
                Assert.That(side * corner.y + depth, Is.EqualTo(Arena.HalfDepth).Within(0.001f));
            }
        }
    }
}
