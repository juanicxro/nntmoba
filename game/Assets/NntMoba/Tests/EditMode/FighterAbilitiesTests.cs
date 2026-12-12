using System;
using NUnit.Framework;
using static NntMoba.Simulation.MuayThaiFighterConfig;

namespace NntMoba.Simulation.Tests
{
    public class FighterAbilitiesTests
    {
        private static readonly ArenaPoint Spawn = Arena.UpperLane[0];
        private CombatTarget[] dummies;
        private FighterState fighter;

        [SetUp]
        public void Setup()
        {
            dummies = TrainingTargets();
            fighter = new FighterState(new MarkerState(Spawn), dummies, () => 1);
        }

        [Test]
        public void TeepOnlyRewardsTheFirstHitAndCannotStrikeThroughTerrain()
        {
            fighter.Cast(Skill.Q, dummies[1].Home);
            Assert.That(fighter.Lombra, Is.EqualTo(12));
            Assert.That(dummies[1].Health, Is.EqualTo(DummyHealth - TeepDamage));
            Assert.That(dummies[2].Health, Is.EqualTo(DummyHealth));
            fighter.ResetCooldowns();
            fighter.Cast(Skill.Q, new ArenaPoint(-40, 0));
            Assert.That(fighter.Lombra, Is.EqualTo(12));
            var behind = new CombatTarget(new ArenaPoint(0, 16));
            var state = new FighterState(new MarkerState(new ArenaPoint(0, 8)), new[] { behind });
            state.Cast(Skill.Q, behind.Position);
            Assert.That(behind.Health, Is.EqualTo(DummyHealth));
            state.Cast(Skill.R, behind.Position);
            state.Step(1);
            Assert.That(state.Clinched, Is.False);
            Assert.That(state.Position.Z, Is.EqualTo(10 - Arena.MarkerRadius).Within(.002f));
            Assert.That(Arena.IsWalkable(state.Position.X, state.Position.Z), Is.True);
        }

        [TestCase(false)]
        [TestCase(true)]
        public void RealJungleWallStopsTeepOrThrowAndDummyRecoversAtHome(bool clinch)
        {
            var one = dummies[0];
            if (clinch)
            {
                EnterClinch(one);
                Assert.That(fighter.Cast(Skill.Q, new ArenaPoint(-45, 18)), Is.True);
            }
            else
            {
                fighter.CycleLombra();
                Assert.That(fighter.Cast(Skill.Q, one.Position), Is.True);
                Assert.That(fighter.Lombra, Is.EqualTo(25));
            }
            bool impact = false;
            fighter.Impact += (t, type, amount) => impact |= t == one && type == HitKind.Wall;
            for (int i = 0; i < 100 && !impact; i++) fighter.Step(.01f);
            Assert.That(impact, Is.True);
            Assert.That(one.StunRemaining, Is.EqualTo(clinch ? .9f : 1.2f).Within(.001f));
            Assert.That(one.CanAct, Is.False);
            Assert.That(one.Position.X, Is.EqualTo(-48 - Arena.MarkerRadius).Within(.002f));
            Assert.That(Arena.IsWalkable(one.Position.X, one.Position.Z), Is.True);
            fighter.Step(DummyReset - .01f);
            Assert.That(one.Health, Is.LessThan(DummyHealth));
            fighter.Step(.01f);
            Assert.That(one.Health, Is.EqualTo(DummyHealth));
            Assert.That(one.Position, Is.EqualTo(one.Home));
            Assert.That(one.CanAct, Is.True);
        }

        [TestCase(false)]
        [TestCase(true)]
        public void EnemyImpactStopsAtDiameterAndStunsBoth(bool clinch)
        {
            if (clinch)
            {
                EnterClinch(dummies[1]);
                fighter.Cast(Skill.Q, dummies[2].Position);
            }
            else
            {
                fighter.CycleLombra();
                fighter.Cast(Skill.Q, dummies[2].Home);
            }
            fighter.Step(.1f);
            var a = dummies[1];
            var b = dummies[2];
            double dx = a.Position.X - b.Position.X, dz = a.Position.Z - b.Position.Z;
            Assert.That(Math.Sqrt(dx*dx + dz*dz), Is.EqualTo(Arena.MarkerRadius * 2).Within(.002f));
            Assert.That(b.Position, Is.EqualTo(b.Home));
            Assert.That(a.StunRemaining, Is.InRange(.79f, .91f));
            Assert.That(b.StunRemaining, Is.EqualTo(a.StunRemaining));
        }

        [TestCase(false)]
        [TestCase(true)]
        public void SideApproachHitsBothDummiesInTriangleAndRollsCritPerTarget(bool hot)
        {
            int rolls = 0;
            var state = new FighterState(new MarkerState(new ArenaPoint(-62, -10)), dummies,
                () => rolls++ == 0 ? .01 : .99);
            if (hot) state.CycleLombra();
            state.Cast(Skill.E, new ArenaPoint(-55, -10));
            float damage = hot ? HotElbowDamage : ElbowDamage;
            Assert.That(dummies[0].Health, Is.EqualTo(DummyHealth));
            Assert.That(dummies[1].Health, Is.EqualTo(DummyHealth - damage * CritMultiplier));
            Assert.That(dummies[2].Health, Is.EqualTo(DummyHealth - damage));
            Assert.That(state.Lombra, Is.EqualTo(hot ? 25 : 12));
            Assert.That(dummies[1].Slow, Is.EqualTo(hot ? .99f : 0));
            state.Step(.5f);
            Assert.That(dummies[2].Slow, Is.EqualTo(hot ? .495f : 0).Within(.001));
            state.Step(.5f);
            Assert.That(dummies[2].Slow, Is.Zero);
        }

        [Test]
        public void BothSkillsScaleGainAndDoNotHitBehindOrOutsideTheCone()
        {
            var minion = new CombatTarget(new ArenaPoint(5, 0), TargetKind.Minion);
            var side = new CombatTarget(new ArenaPoint(1, 4));
            var behind = new CombatTarget(new ArenaPoint(-3, 0));
            var state = new FighterState(new MarkerState(default), new[] { behind, side, minion });
            state.Cast(Skill.Q, minion.Position);
            Assert.That(state.Lombra, Is.EqualTo(6));
            state.Cast(Skill.E, minion.Position);
            Assert.That(state.Lombra, Is.EqualTo(12));
            Assert.That(side.Health, Is.EqualTo(DummyHealth));
            Assert.That(behind.Health, Is.EqualTo(DummyHealth));
        }

        private void EnterClinch(CombatTarget target)
        {
            Assert.That(fighter.Cast(Skill.R, target.Home), Is.True);
            Assert.That(fighter.Dashing, Is.True);
            Assert.That(fighter.Cast(Skill.E, target.Home), Is.False);
            for (int i = 0; i < 60 && fighter.Dashing; i++) fighter.Step(.01f);
            Assert.That(fighter.ClinchTarget, Is.SameAs(target));
            Assert.That(fighter.ClinchLeft, Is.EqualTo(1.5f).Within(.001));
        }

        [Test]
        public void DashFindsFirstChampionAndLocksBothActorsUntilNeutralRelease()
        {
            var one = dummies[1];
            fighter.CycleLombra();
            EnterClinch(one);
            Assert.That(fighter.Lombra, Is.EqualTo(25));
            Assert.That(one.Health, Is.EqualTo(DummyHealth - TigerDamage - .14f * MaxHealth));
            Assert.That(fighter.ReceiveDamage(300), Is.Zero);
            Assert.That(fighter.TryStun(2), Is.False);
            Assert.That(one.TakeDamage(300), Is.Zero);
            Assert.That(one.TryStun(2), Is.False);
            Assert.That(one.Targetable, Is.False);
            Assert.That(fighter.Attack(dummies[0]), Is.False);
            Assert.That(fighter.Move(Spawn), Is.False);
            Assert.That(fighter.Cast(Skill.R, one.Position), Is.False);
            var anchor = fighter.Position;
            fighter.Step(1.499f);
            Assert.That(fighter.Clinched, Is.True);
            Assert.That(fighter.Position, Is.EqualTo(anchor));
            fighter.Step(.001f);
            Assert.That(fighter.Clinched || one.Clinched, Is.False);
            Assert.That(fighter.ReceiveDamage(30), Is.EqualTo(30));
            fighter.Step(.25f);
            Assert.That(one.Position, Is.Not.EqualTo(one.Home));
            Assert.That(one.StunRemaining, Is.Zero);
            Assert.That(dummies[2].StunRemaining, Is.Zero);
        }

        [Test]
        public void ThirdPartyShotAlreadyInFlightIsIgnoredByClinch()
        {
            bool ignored = false;
            fighter.Impact += (t, kind, n) => ignored |= t == null && kind == HitKind.Immune;
            fighter.ToggleShooter();
            Assert.That(fighter.Shooter, Is.SameAs(dummies[1]));
            fighter.Step(.01f);
            Assert.That(fighter.Shot, Is.Not.Null);
            // A longer diagonal separation keeps this projectile in flight until the clinch.
            var near = new CombatTarget(new ArenaPoint(-60, 3), TargetKind.Champion);
            dummies[0] = near;
            EnterClinch(near);
            fighter.Step(.7f);
            Assert.That(ignored, Is.True);
            Assert.That(fighter.Health, Is.EqualTo(MaxHealth));
        }

        [Test]
        public void PressureBypassesNormalCooldownPaysOnceAndShieldsImmediately()
        {
            var one = dummies[0];
            fighter.Cast(Skill.W, default);
            fighter.Step(.5f);
            EnterClinch(one);
            Assert.That(fighter.Cast(Skill.W, default), Is.True);
            Assert.That(fighter.Clinched || one.Clinched, Is.False);
            Assert.That(fighter.Cast(Skill.W, default), Is.False);
            Assert.That(fighter.Lombra, Is.EqualTo(85).Within(.001));
            Assert.That(fighter.Shield, Is.EqualTo(ShieldValue));
            Assert.That(fighter.ReceiveDamage(80), Is.Zero);
            Assert.That(one.Health, Is.EqualTo(DummyHealth - TigerDamage - PressureDamage));
            fighter.Step(PressureGap);
            Assert.That(one.Health, Is.EqualTo(DummyHealth - TigerDamage - 2 * PressureDamage));
            fighter.Step(ShieldDuration - PressureGap);
            Assert.That(fighter.Shield, Is.Zero);
        }

        [Test]
        public void ExecutionUsesMissingHealthAfterEntryAndEndsProtectionImmediately()
        {
            var one = dummies[0];
            one.TakeDamage(500);
            EnterClinch(one);
            Assert.That(fighter.Cast(Skill.E, one.Position), Is.True);
            Assert.That(one.Health, Is.EqualTo(DummyHealth - 500 - TigerDamage -
                FinishDamage - (500 + TigerDamage) * FinishMissingRatio).Within(.01));
            Assert.That(one.Targetable, Is.True);
            Assert.That(one.TryStun(1), Is.True);
            Assert.That(fighter.Clinched, Is.False);
            Assert.That(fighter.ReceiveDamage(100), Is.EqualTo(100));
        }

        [Test]
        public void MissedDashEndsAtFullRangeAndDoesNotResumeOldPath()
        {
            fighter.Move(dummies[0].Home);
            fighter.CycleLombra();
            fighter.Cast(Skill.R, new ArenaPoint(-35, 0));
            fighter.Step(2);
            Assert.That(fighter.Locked, Is.False);
            Assert.That(fighter.Lombra, Is.EqualTo(25));
            Assert.That(fighter.Position.X, Is.EqualTo(Spawn.X + DashRange).Within(.002));
            Assert.That(fighter.Body.AtDestination, Is.True);
        }
    }
}
