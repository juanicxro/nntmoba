using NntMoba.Server;
using NUnit.Framework;

namespace NntMoba.Simulation.Tests
{
    public class AuthoritativeMovementTests
    {
        private Match match;

        [SetUp]
        public void Join()
        {
            match = new Match();
            match.TryJoin(12);
            match.TryJoin(45);
        }

        [Test]
        public void CommandsOnlyAffectTheSender()
        {
            var otherSpawn = match.Right.Marker.Position;
            Assert.That(match.TryMove(12, otherSpawn.X, otherSpawn.Z), Is.True);
            Assert.That(match.Step(0.25f), Is.True);
            Assert.That(match.Left.Marker.Position.X, Is.GreaterThan(-Arena.SpawnOffset));
            Assert.That(match.Left.Marker.Position.Z, Is.Not.Zero, "The route must go around the jungle wall.");
            Assert.That(match.Right.Marker.Position, Is.EqualTo(otherSpawn));
            Assert.That(match.Right.Marker.Destination, Is.EqualTo(otherSpawn));
        }

        [Test]
        public void RejectedCommandPreservesCurrentDestinationAndPosition()
        {
            match.TryMove(12, 1, 1);
            match.Step(0.25f);
            var marker = match.Left.Marker;
            var before = marker.Position;
            Assert.That(match.TryMove(12, Arena.HalfWidth + 1, 0), Is.False);
            Assert.That(match.TryMove(12, 0, float.NaN), Is.False);
            Assert.That(marker.Position, Is.EqualTo(before));
            Assert.That(marker.Destination, Is.EqualTo(new ArenaPoint(1, 1)));
        }

        [Test]
        public void EveryStepAdvancesBothPlayersUntilTheyStop()
        {
            Assert.That(match.Step(0.5f), Is.False);
            match.TryMove(12, -Arena.SpawnOffset + 5, 0);
            match.TryMove(45, Arena.SpawnOffset - 3, 0);
            match.Step(0.5f);
            const float travel = MarkerState.MovementSpeed * .5f;
            Assert.That(match.Left.Marker.Position.X, Is.EqualTo(-Arena.SpawnOffset + travel));
            Assert.That(match.Right.Marker.Position.X, Is.EqualTo(Arena.SpawnOffset - travel));
            Assert.That(match.Step(1), Is.True);
            Assert.That(match.Left.Marker.Position.X, Is.EqualTo(-Arena.SpawnOffset + 5));
            Assert.That(match.Right.Marker.Position.X, Is.EqualTo(Arena.SpawnOffset - 3));
            Assert.That(match.Step(1), Is.False);
        }

        [Test]
        public void DisconnectedSenderCannotMoveAReplacement()
        {
            match.Leave(12);
            match.TryJoin(72);
            Assert.That(match.TryMove(12, 2, 2), Is.False);
            Assert.That(match.Step(1), Is.False);
        }
    }
}
