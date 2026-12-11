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
            Assert.That(match.TryJoin(0), Is.True);
            var original = match.Find(0);
            Assert.That(match.TryJoin(0), Is.False);
            Assert.That(match.Find(0), Is.SameAs(original));
            Assert.That(match.Right, Is.Null);
        }

        [Test]
        public void OnlyTwoDistinctValidConnectionsHaveSlots()
        {
            var match = new Match();
            Assert.That(match.TryJoin(-1), Is.False);
            Assert.That(match.TryJoin(3), Is.True);
            Assert.That(match.TryJoin(10), Is.True);
            Assert.That(match.Left.Marker.Position.X, Is.EqualTo(-Arena.SpawnOffset));
            Assert.That(match.Right.Marker.Position.X, Is.EqualTo(Arena.SpawnOffset));
            Assert.That(match.TryJoin(12), Is.False);
            Assert.That(match.Find(12), Is.Null);
        }

        [TestCase(1, 1)]
        [TestCase(1, 42)]
        [TestCase(2, 42)]
        public void RejoiningReusesOnlyTheVacantSlot(int leavingId, int returningId)
        {
            var match = new Match();
            match.TryJoin(1);
            match.TryJoin(2);
            var original = match.Find(leavingId);
            int remainingId = 3 - leavingId;
            var other = match.Find(remainingId);
            Assert.That(match.Leave(leavingId), Is.True);
            Assert.That(match.Leave(leavingId), Is.False);
            Assert.That(match.Find(leavingId), Is.Null);
            Assert.That(match.TryJoin(returningId), Is.True);
            var replacement = match.Find(returningId);
            Assert.That(replacement, Is.Not.SameAs(original));
            Assert.That(replacement.Marker.Position, Is.EqualTo(original.Marker.Position));
            Assert.That(match.Find(remainingId), Is.SameAs(other));
        }
    }
}
