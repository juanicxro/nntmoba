using NntMoba.Server;
using NUnit.Framework;

namespace NntMoba.Simulation.Tests
{
    public class MatchTests
    {
        [Test]
        public void DuplicateJoinDoesNotReplaceAnExistingMarker()
        {
            var match = new Match();
            var spawn = new ArenaPoint(2, 1);
            Assert.That(match.TryJoin(1, spawn), Is.True);
            Assert.That(match.TryJoin(1, new ArenaPoint(-3, 0)), Is.False);
            Assert.That(match.TryGetMarker(1, out var marker), Is.True);
            Assert.That(marker.Position, Is.EqualTo(spawn));
        }

        [Test]
        public void RejoiningCreatesANewMarkerWithoutReplacingTheOtherPlayer()
        {
            var match = new Match();
            match.TryJoin(1, default);
            match.TryJoin(2, default);
            match.TryGetMarker(2, out var other);
            Assert.That(match.Leave(1), Is.True);
            Assert.That(match.TryGetMarker(1, out _), Is.False);

            var spawn = new ArenaPoint(4, -1);
            Assert.That(match.TryJoin(1, spawn), Is.True);
            match.TryGetMarker(1, out var player);
            Assert.That(player.Position, Is.EqualTo(spawn));
            match.TryGetMarker(2, out var remaining);
            Assert.That(remaining, Is.SameAs(other));
        }
    }
}
