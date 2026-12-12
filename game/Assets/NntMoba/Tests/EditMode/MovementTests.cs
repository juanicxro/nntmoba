using System;
using NUnit.Framework;

namespace NntMoba.Simulation.Tests
{
    public class MovementTests
    {
        [Test]
        public void MovesAtTheSameSpeedAlongADiagonal()
        {
            var marker = new MarkerState(default);
            marker.TrySetDestination(3f, 4f);
            marker.Step(0.5f);
            Assert.That(marker.Position.X, Is.EqualTo(1.2f).Within(0.0001f));
            Assert.That(marker.Position.Z, Is.EqualTo(1.6f).Within(0.0001f));
        }

        [Test]
        public void StopsExactlyAtTheDestinationEvenWithTimeRemaining()
        {
            var marker = new MarkerState(default);
            Assert.That(marker.TrySetDestination(-3f, 4f), Is.True);
            marker.Step(10f);
            Assert.That(marker.Position, Is.EqualTo(marker.Destination));
            marker.Step(1f);
            Assert.That(marker.Position, Is.EqualTo(marker.Destination));
        }

        [TestCase(Arena.HalfWidth + 0.01f, 0f)]
        [TestCase(-Arena.HalfWidth - 0.01f, 0f)]
        [TestCase(0f, Arena.HalfDepth + 0.01f)]
        [TestCase(0f, -Arena.HalfDepth - 0.01f)]
        [TestCase(0f, Arena.HalfDepth - Arena.MarkerRadius / 2)]
        [TestCase(0f, 12 * Arena.Scale)]
        [TestCase(float.NaN, 0f)]
        [TestCase(0f, float.PositiveInfinity)]
        [TestCase(float.NegativeInfinity, 0f)]
        public void RejectedInputDoesNotChangeAnOngoingMovement(float x, float z)
        {
            var marker = new MarkerState(default);
            marker.TrySetDestination(4f, 0f);
            marker.Step(0.25f);
            Assert.That(marker.TrySetDestination(x, z), Is.False);
            Assert.That(marker.Position.X, Is.EqualTo(1f));
            Assert.That(marker.Destination, Is.EqualTo(new ArenaPoint(4f, 0f)));
            marker.Step(0.25f);
            Assert.That(marker.Position.X, Is.EqualTo(2f));
        }

        [Test]
        public void NewDestinationReplacesThePreviousOneAtTheCurrentPosition()
        {
            var marker = new MarkerState(default);
            marker.TrySetDestination(8f, 0f);
            marker.Step(0.5f);
            marker.TrySetDestination(2f, -4f);
            marker.Step(0f);
            Assert.That(marker.Position, Is.EqualTo(new ArenaPoint(2f, 0f)));
            marker.Step(0.25f);
            Assert.That(marker.Position, Is.EqualTo(new ArenaPoint(2f, -1f)));
        }

        [TestCase(-1f)]
        [TestCase(float.PositiveInfinity)]
        [TestCase(float.NaN)]
        public void InvalidStepIsRejected(float seconds)
        {
            var marker = new MarkerState(default);
            Assert.Throws<ArgumentOutOfRangeException>(() => marker.Step(seconds));
        }

        [Test]
        public void CannotStartOutsideTheArena()
        {
            Assert.Throws<ArgumentOutOfRangeException>(() => new MarkerState(new ArenaPoint(0f, Arena.HalfDepth + 1)));
        }
    }
}
