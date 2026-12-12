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
            Assert.Throws<ArgumentOutOfRangeException>(() => ArenaFraming.ClampFocus(Vector2.zero,
                aspect, ArenaFraming.Zoom, ArenaFraming.Pitch));
        }

        [TestCase(16f / 9)]
        [TestCase(20f / 9)]
        [TestCase(4f / 3)]
        [TestCase(.5f)]
        public void CameraStopsInsideTheArenaWhileKeepingThePlayerInView(float aspect)
        {
            foreach (float zoom in new[] { ArenaFraming.MinZoom, ArenaFraming.MaxZoom })
            foreach (float pitch in new[] { ArenaFraming.MinPitch, ArenaFraming.MaxPitch })
            foreach (float x in new[] { -1f, 1f })
            foreach (float z in new[] { -1f, 1f })
            {
                var corner = ArenaFraming.ClampFocus(new Vector2(x, z) * 1000, aspect, zoom, pitch);
                Assert.That(x * corner.x, Is.InRange(Arena.SpawnOffset, Arena.HalfWidth - Arena.MarkerRadius));
                Assert.That(z * corner.y, Is.InRange(Arena.HalfDepth - Arena.LaneWidth * 1.5f, Arena.HalfDepth - Arena.MarkerRadius));
                var rotation = Quaternion.Euler(pitch, ArenaFraming.Yaw, 0);
                var projection = Matrix4x4.Perspective(ArenaFraming.Fov, aspect, .3f, 200);
                // Allow a full marker diameter on either side of the mid-body pivot.
                foreach (float height in new[] { -2f, 2f })
                {
                    var offset = new Vector3(x * Arena.HalfWidth - corner.x,
                        height * Arena.MarkerRadius, z * Arena.HalfDepth - corner.y);
                    var local = Quaternion.Inverse(rotation) * offset + Vector3.forward * (zoom * Arena.Scale);
                    var ndc = projection.MultiplyPoint(new Vector3(local.x, local.y, -local.z));
                    Assert.That(Mathf.Abs(ndc.x), Is.LessThan(1));
                    Assert.That(Mathf.Abs(ndc.y), Is.LessThan(1));
                }
            }
        }
    }
}
