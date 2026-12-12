using NUnit.Framework;
using static NntMoba.Simulation.MuayThaiFighterConfig;

namespace NntMoba.Simulation.Tests
{
    public class AttackMoveTests
    {
        private static CombatTarget Dummy(float x, float z = 0) => new CombatTarget(new ArenaPoint(x, z));

        [Test]
        public void GroundOrdersPreferTheCursorLocallyThenTheFighterForFarClicks()
        {
            var close = Dummy(-2.5f);
            var cursor = Dummy(3.9f);
            var far = Dummy(6);
            var fighter = new FighterState(new MarkerState(default), new[] { close, cursor, far });

            Assert.That(fighter.AttackMove(new ArenaPoint(5, 2)), Is.True);
            Assert.That(fighter.AttackTarget, Is.SameAs(cursor));
            Assert.That(cursor.Health, Is.EqualTo(DummyHealth - JabDamage));
            Assert.That(fighter.AttackMove(new ArenaPoint(10, 1)), Is.True);
            Assert.That(fighter.AttackTarget, Is.SameAs(close));
            Assert.That(fighter.Body.AtDestination, Is.True);
            Assert.That(fighter.Attack(far), Is.True);
            fighter.Step(.2f);
            Assert.That(fighter.AttackTarget, Is.SameAs(far));
            Assert.That(fighter.Position.X, Is.Positive);
        }

        [TestCase(.006944f)]
        [TestCase(.03333f)]
        [TestCase(2)]
        public void StopsAtTheFirstLiveTargetEvenOnALongFrame(float frame)
        {
            var down = Dummy(3);
            down.TakeDamage(DummyHealth);
            var first = Dummy(7);
            var next = Dummy(11);
            var fighter = new FighterState(new MarkerState(default), new[] { down, next, first });
            Assert.That(fighter.AttackMove(new ArenaPoint(15, 0)), Is.True);
            Assert.That(fighter.IsAttackMoving, Is.True);
            for (float elapsed = 0; elapsed < 1; elapsed += frame) fighter.Step(frame);

            Assert.That(fighter.AttackTarget, Is.SameAs(first));
            Assert.That(fighter.IsAttackMoving, Is.False);
            Assert.That(fighter.Body.AtDestination, Is.True);
            Assert.That(fighter.Position.X, Is.EqualTo(7 - BasicRange).Within(MoveSpeed * .011f));
            Assert.That(first.Health, Is.LessThan(DummyHealth));
            Assert.That(next.Health, Is.EqualTo(DummyHealth));
        }

        [Test]
        public void FinalStepAcquiresAnEnemyExactlyAtRangeAndEndsEmptySearches()
        {
            var dummy = Dummy(BasicRange + 2);
            var fighter = new FighterState(new MarkerState(default), new[] { dummy });
            fighter.AttackMove(new ArenaPoint(-1, 0));
            fighter.Step(.5f);
            Assert.That(fighter.IsAttackMoving, Is.False);
            Assert.That(fighter.AttackTarget, Is.Null);
            fighter.AttackMove(new ArenaPoint(2, 0));
            fighter.Step(1);
            Assert.That(fighter.AttackTarget, Is.SameAs(dummy));
            Assert.That(fighter.IsAttackMoving, Is.False);
        }

        [TestCase(true)]
        [TestCase(false)]
        public void MovingOrStoppingCancelsTheSearchAndThePendingStraight(bool stop)
        {
            var dummy = Dummy(6);
            var fighter = new FighterState(new MarkerState(default), new[] { dummy });
            var dest = new ArenaPoint(9, 0);
            fighter.AttackMove(dest);
            if (stop) fighter.Stop();
            else fighter.Move(dest);
            fighter.Step(2.5f);
            Assert.That(fighter.IsAttackMoving, Is.False);
            Assert.That(fighter.AttackTarget, Is.Null);
            Assert.That(dummy.Health, Is.EqualTo(DummyHealth));

            fighter.Attack(dummy);
            fighter.Step(stop ? .5f : .05f);
            Assert.That(dummy.Health, Is.EqualTo(DummyHealth - JabDamage));
            if (stop) fighter.Stop();
            else fighter.Move(new ArenaPoint(9, 1));
            fighter.Step(1);
            Assert.That(fighter.AttackTarget, Is.Null);
            Assert.That(dummy.Health, Is.EqualTo(DummyHealth - JabDamage));
            Assert.That(fighter.Lombra, Is.EqualTo(PairGain / 2));
        }

        [Test]
        public void ReissuingTheSameOrderDoesNotResetCadenceOrInterruptTheStraight()
        {
            var dummy = Dummy(3);
            var fighter = new FighterState(new MarkerState(default), new[] { dummy });
            fighter.Attack(dummy);
            fighter.Step(.05f);
            fighter.Attack(dummy);
            fighter.AttackMove(new ArenaPoint(4, 2));
            fighter.Step(AttackInterval - .05f);
            Assert.That(dummy.Health, Is.EqualTo(DummyHealth - JabDamage - StraightDamage - LowDamage));
        }

        [Test]
        public void StunClearsSearchAndInvalidOrdersDoNotReplaceIt()
        {
            var fighter = new FighterState(new MarkerState(default), new[] { Dummy(8) });
            fighter.AttackMove(new ArenaPoint(10, 0));
            Assert.That(fighter.AttackMove(new ArenaPoint(0, 12)), Is.False);
            Assert.That(fighter.IsAttackMoving, Is.True);
            fighter.TryStun(.1f);
            Assert.That(fighter.AttackMove(new ArenaPoint(10, 0)), Is.False);
            fighter.Step(2);
            Assert.That(fighter.IsAttackMoving, Is.False);
            Assert.That(fighter.AttackTarget, Is.Null);
            Assert.That(fighter.Position, Is.EqualTo(default(ArenaPoint)));
        }

        [Test]
        public void CastingBetweenPunchesKeepsTheCommittedPairButEndsTheOrder()
        {
            var dummy = Dummy(3);
            var fighter = new FighterState(new MarkerState(default), new[] { dummy });
            fighter.Attack(dummy);
            fighter.Cast(Skill.Q, dummy.Home);
            fighter.Step(AttackInterval);
            Assert.That(fighter.AttackTarget, Is.Null);
            Assert.That(dummy.Health, Is.EqualTo(DummyHealth - JabDamage - StraightDamage - TeepDamage));
        }

        [Test]
        public void ANewMoveCannotCancelTheSecondClinchKnee()
        {
            var dummy = Dummy(4);
            var fighter = new FighterState(new MarkerState(default), new[] { dummy });
            fighter.Cast(Skill.R, dummy.Home);
            fighter.Step(.12f);
            Assert.That(fighter.Cast(Skill.W, default), Is.True);
            fighter.Move(new ArenaPoint(-4, 0));
            fighter.Step(PressureGap);
            Assert.That(dummy.Health, Is.EqualTo(DummyHealth - TigerDamage - 2 * PressureDamage));
        }
    }
}
