using NntMoba.Server;
using NntMoba.Simulation;
using NUnit.Framework;

namespace NntMoba.Networking.Tests
{
    public class MarkerSnapshotTests
    {
        [Test]
        public void CommandCarriesOnlyDestinationCoordinates()
        {
            var fields = typeof(MoveCommand).GetFields();
            Assert.That(fields, Has.Length.EqualTo(2));
            Assert.That(typeof(MoveCommand).GetField(nameof(MoveCommand.X))?.FieldType, Is.EqualTo(typeof(float)));
            Assert.That(typeof(MoveCommand).GetField(nameof(MoveCommand.Z))?.FieldType, Is.EqualTo(typeof(float)));
        }

        [Test]
        public void StoppingAtTheCurrentPositionPublishesOneFinalSnapshot()
        {
            var match = new Match();
            match.TryJoin(1);
            match.TryMove(1, 0, 0);
            match.Step(0.5f);
            var previous = MarkerSnapshot.From(match.Left);
            Assert.That(previous.AtDestination, Is.False);
            Assert.That(match.TryMove(1, previous.X, previous.Z), Is.True);
            Assert.That(match.Step(0.5f), Is.True);
            var final = MarkerSnapshot.From(match.Left);
            Assert.That(final.AtDestination, Is.True);
            Assert.That(final.X, Is.EqualTo(previous.X));
            Assert.That(final.Z, Is.EqualTo(previous.Z));
            Assert.That(match.Step(0.5f), Is.False);
        }

        [Test]
        public void SnapshotsReportAuthoritativePositionUntilArrival()
        {
            var match = new Match();
            match.TryJoin(1);
            float target = -Arena.SpawnOffset + 4;
            match.TryMove(1, target, 0);
            match.Step(0.5f);
            var moving = MarkerSnapshot.From(match.Left);
            Assert.That(moving.X, Is.EqualTo(-Arena.SpawnOffset + MarkerState.MovementSpeed * .5f));
            Assert.That(moving.AtDestination, Is.False);
            match.Step(1f);
            var stopped = MarkerSnapshot.From(match.Left);
            Assert.That(stopped.X, Is.EqualTo(target));
            Assert.That(stopped.AtDestination, Is.True);
        }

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
