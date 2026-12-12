using NntMoba.Server;
using NntMoba.Simulation;
using NUnit.Framework;

namespace NntMoba.Networking.Tests
{
    public class MarkerSnapshotTests
    {
        [Test]
        public void EmptySlotAndConnectionZeroAreDistinctOnTheWire()
        {
            var match = new Match();
            match.TryJoin(0);
            var left = MarkerSnapshot.From(match.Left);
            Assert.That(left.ConnectionId, Is.Zero);
            Assert.That(left.X, Is.EqualTo(-Arena.SpawnOffset));
            Assert.That(left.Z, Is.Zero);
            Assert.That(MarkerSnapshot.From(match.Right).ConnectionId, Is.EqualTo(-1));
            match.Leave(0);
            Assert.That(MarkerSnapshot.From(match.Left).ConnectionId, Is.EqualTo(-1));
        }
    }
}
