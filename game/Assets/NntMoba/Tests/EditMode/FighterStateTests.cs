using NUnit.Framework;
using static NntMoba.Simulation.MuayThaiFighterConfig;

namespace NntMoba.Simulation.Tests
{
    public class FighterStateTests
    {
        private static readonly ArenaPoint Aim = new ArenaPoint(3, 0);
        private CombatTarget target;
        private FighterState fighter;

        [SetUp]
        public void Setup()
        {
            target = new CombatTarget(Aim);
            fighter = new FighterState(new MarkerState(default), new[] { target });
        }

        [Test]
        public void ClickCommitsTwoHitsThenLowKickAndResetsAfterIdle()
        {
            fighter.Attack(target);
            Assert.That(target.Health, Is.EqualTo(DummyHealth - JabDamage));
            fighter.Step(JabGap - .01f);
            Assert.That(fighter.Lombra, Is.EqualTo(5));
            fighter.Step(.01f);
            Assert.That(fighter.Lombra, Is.EqualTo(10));
            Assert.That(target.Health, Is.EqualTo(DummyHealth - JabDamage - StraightDamage));
            fighter.Step(AttackInterval - JabGap);
            fighter.Stop();
            Assert.That(fighter.Lombra, Is.EqualTo(20));
            Assert.That(target.Slow, Is.EqualTo(.10f).Within(.001));
            fighter.Step(.5f);
            Assert.That(target.MovementMultiplier, Is.EqualTo(.95f).Within(.001));
            fighter.Step(.5f);
            Assert.That(target.Slow, Is.Zero);
            fighter.Attack(target);
            fighter.Stop();
            fighter.Step(ComboReset + .01f);
            float before = target.Health;
            fighter.Attack(target);
            Assert.That(before - target.Health, Is.EqualTo(JabDamage));
        }

        [TestCase(TargetKind.Minion, 60, false)]
        [TestCase(TargetKind.Monster, 70, false)]
        [TestCase(TargetKind.LargeMonster, 45, true)]
        [TestCase(TargetKind.Dummy, 45, true)]
        [TestCase(TargetKind.Champion, 45, true)]
        public void KneeEligibilityAndHalfGains(TargetKind kind, int expected, bool knee)
        {
            var victim = new CombatTarget(Aim, kind);
            var state = new FighterState(new MarkerState(default), new[] { victim });
            state.CycleLombra();
            state.Attack(victim);
            state.Step(AttackInterval);
            Assert.That(state.Lombra, Is.EqualTo(expected));
            Assert.That(victim.MiniRemaining, Is.EqualTo(knee ? .4f : 0).Within(.001));
            Assert.That(victim.Slow, Is.EqualTo(knee ? 0 : .1f).Within(.001));
        }

        [Test]
        public void MiniLockDeniesOnlyTheStunAndDoesNotTransferBetweenVictims()
        {
            var other = new CombatTarget(new ArenaPoint(0, 3));
            var state = new FighterState(new MarkerState(default), new[] { target, other });
            state.CycleLombra();
            state.CycleLombra();
            state.Attack(target);
            state.Step(AttackInterval);
            Assert.That(target.CanAct, Is.False);
            state.Step(MiniStun);
            Assert.That(target.CanAct, Is.True);
            state.Step(AttackInterval * 2 - MiniStun);
            Assert.That(target.MiniRemaining, Is.Zero);
            Assert.That(target.MiniImmunity, Is.EqualTo(1).Within(.001));
            Assert.That(state.Lombra, Is.EqualTo(80));
            Assert.That(target.Health, Is.EqualTo(DummyHealth - 2 * (KneeDamage + JabDamage + StraightDamage)));
            state.Attack(other);
            state.Step(AttackInterval * 2);
            Assert.That(other.MiniRemaining, Is.EqualTo(MiniStun).Within(.001));
            Assert.That(target.MiniImmunity, Is.Zero);
        }

        [Test]
        public void WalkingIntoRangeFollowsTheArenaPathAndMovingStopsAutoAttacks()
        {
            var state = new FighterState(new MarkerState(new ArenaPoint(-3, 0)), new[] { target });
            state.Attack(target);
            state.Step(.25f);
            Assert.That(target.Health, Is.EqualTo(DummyHealth));
            state.Step(.55f);
            Assert.That(target.Health, Is.EqualTo(DummyHealth - JabDamage - StraightDamage));
            state.Move(new ArenaPoint(-6, 0));
            state.Step(2);
            Assert.That(state.Position.X, Is.EqualTo(-6));
            Assert.That(target.Health, Is.EqualTo(DummyHealth - JabDamage - StraightDamage));
        }

        [Test]
        public void NoPassiveGainDamageRefreshesCombatAndLowerHealthConvertsMore()
        {
            fighter.Step(8);
            Assert.That(fighter.Lombra, Is.Zero);
            float Drain(float damage)
            {
                var state = new FighterState(new MarkerState(default), new[] { target });
                state.CycleLombra();
                state.Step(3);
                state.ReceiveDamage(damage);
                float before = state.Health;
                state.Step(OutOfCombat);
                Assert.That(state.Lombra, Is.EqualTo(50).Within(.001));
                Assert.That(state.Health, Is.EqualTo(before).Within(.001));
                state.Step(.5f);
                Assert.That(state.Lombra, Is.EqualTo(35).Within(.002));
                Assert.That(state.InCombat, Is.False);
                float amount = state.Health - before;
                state.Step(2);
                Assert.That(state.Lombra, Is.Zero);
                return amount;
            }
            Assert.That(Drain(900), Is.GreaterThan(Drain(300)));
        }

        [TestCase(0)]
        [TestCase(50)]
        [TestCase(100)]
        public void DragAlwaysBoostsSpeedAndSpendsTheActualAmount(int initial)
        {
            fighter.ReceiveDamage(800);
            for (int i = 0; i < initial / 50; i++) fighter.CycleLombra();
            fighter.Move(new ArenaPoint(10, 0));
            Assert.That(fighter.Cast(Skill.W, default), Is.True);
            Assert.That(fighter.Lombra, Is.Zero);
            Assert.That(fighter.Speed, Is.EqualTo(MoveSpeed * 1.35f).Within(.001));
            fighter.Step(.25f);
            Assert.That(fighter.Position.X, Is.GreaterThan(1.25f));
            Assert.That(fighter.Lombra, Is.EqualTo(initial == 0 ? 15 : 0).Within(.001));
            fighter.Step(.25f);
            Assert.That(fighter.Lombra, Is.EqualTo(initial == 0 ? 30 : 0).Within(.001));
            float damage = fighter.ReceiveDamage(100);
            Assert.That(damage, Is.EqualTo(initial == 0 ? 100 : 72).Within(.001));
            fighter.Step(2);
            Assert.That(fighter.Health, Is.EqualTo(400 + RegenPerPoint * initial - damage).Within(.02));
            Assert.That(fighter.Speed, Is.EqualTo(MoveSpeed));
            Assert.That(fighter.ReceiveDamage(100), Is.EqualTo(100));
        }

        [Test]
        public void TestShotIsPeriodicStoppedByStunAndReducedByDrag()
        {
            fighter.ToggleShooter();
            Assert.That(fighter.Shooter, Is.SameAs(target));
            target.TryStun(.5f);
            fighter.Step(.45f);
            Assert.That(fighter.Shot, Is.Null);
            fighter.Step(.25f);
            Assert.That(fighter.Health, Is.EqualTo(MaxHealth - ShotDamage));
            fighter.CycleLombra();
            fighter.Cast(Skill.W, default);
            float received = 0;
            fighter.Impact += (victim, kind, amount) => received += amount;
            fighter.Step(ShotInterval);
            Assert.That(received, Is.EqualTo(72).Within(.001));
            fighter.ToggleShooter();
            fighter.Step(5);
            Assert.That(received, Is.EqualTo(72).Within(.001));
        }

        [Test]
        public void LowKickOutlivesAStrongerElbowSlow()
        {
            fighter.CycleLombra();
            fighter.Cast(Skill.E, Aim);
            fighter.Step(.05f);
            fighter.Attack(target);
            fighter.Step(AttackInterval);
            fighter.Stop();
            Assert.That(target.Slow, Is.EqualTo(.198f).Within(.001));
            fighter.Step(.25f);
            Assert.That(target.Slow, Is.EqualTo(.075f).Within(.001));
        }

        [TestCase(.01666f)]
        [TestCase(.00694f)]
        [TestCase(.03333f)]
        public void FractionalFramesPreserveTheExactEnhancedThreshold(float frame)
        {
            fighter.Attack(target);
            fighter.Step(AttackInterval);
            fighter.Stop();
            fighter.Cast(Skill.W, default);
            for (float t = 0; t < DragDuration; t += frame) fighter.Step(frame);
            Assert.That(fighter.Lombra, Is.EqualTo(50));
            Assert.That(fighter.Heated, Is.True);
        }

        [Test]
        public void DrainDoesNotCrossThresholdOnLastCombatFrameAt120Hz()
        {
            fighter.CycleLombra();
            for (int i = 0; i < 420; i++) fighter.Step(1f / 120);
            Assert.That(fighter.Heated, Is.True);
            fighter.Step(1f / 120);
            Assert.That(fighter.Heated, Is.False);
        }

        [Test]
        public void DebugToolsCycleChargeResetCooldownsAndReleaseRecoveryLock()
        {
            fighter.CycleLombra();
            Assert.That(fighter.Heated, Is.True);
            fighter.CycleLombra();
            Assert.That(fighter.Lombra, Is.EqualTo(100));
            fighter.CycleLombra();
            Assert.That(fighter.Lombra, Is.Zero);
            fighter.Cast(Skill.Q, Aim);
            Assert.That(fighter.Cast(Skill.Q, Aim), Is.False);
            fighter.ResetCooldowns();
            Assert.That(fighter.Cast(Skill.Q, Aim), Is.True);
            fighter.ToggleShooter();
            fighter.Step(6);
            Assert.That(target.Health, Is.LessThan(DummyHealth));
            fighter.ToggleShooter();
            fighter.Step(DummyReset);
            Assert.That(target.Health, Is.EqualTo(DummyHealth));
        }
    }
}
