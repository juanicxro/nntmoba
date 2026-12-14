using System;
using NUnit.Framework;
using N = NntMoba.Simulation.NascimentoConfig;

namespace NntMoba.Simulation.Tests
{
    public sealed class NascimentoTests
    {
        private static ArenaPoint P(float x, float z = 0) => new ArenaPoint(x, z);
        private static CombatTarget Bag(float x, float z = 0, TargetKind kind = TargetKind.Dummy) =>
            new CombatTarget(P(x, z), kind);
        private static FighterState Fighter(params CombatTarget[] targets) =>
            new FighterState(new MarkerState(default), targets, kind: FighterKind.Nascimento);
        private static void Wolf(FighterState fighter)
        {
            Assert.That(fighter.Cast(Skill.E, P(12)), Is.True);
            fighter.Step(.4f);
            Assert.That(fighter.IsWorgen && !fighter.Locked, Is.True);
        }

        [Test]
        public void TapPiercesTroopsStopsAtFirstChampionAndCannotDetonateBehindIt()
        {
            var hero = Bag(7);
            var front = Bag(3, 0, TargetKind.Minion);
            var rear = Bag(10, 0, TargetKind.Minion);
            var last = Bag(14, 0, TargetKind.Champion);
            var f = Fighter(rear, last, hero, front);
            f.Cast(Skill.W, last.Position);
            f.Cast(Skill.Q, last.Position);
            f.Step(.04f);
            Assert.That(hero.Health, Is.EqualTo(hero.MaxHealth));
            f.Step(.4f);
            Assert.That(hero.Health, Is.EqualTo(hero.MaxHealth - N.TapDamage));
            Assert.That(front.Health, Is.EqualTo(front.MaxHealth - N.TapDamage * N.CreepMultiplier).Within(.01));
            Assert.That(front.ExposedLeft, Is.Zero);
            Assert.That(hero.ExposedLeft, Is.Positive);
            Assert.That(last.Health, Is.EqualTo(last.MaxHealth));
            Assert.That(rear.Health, Is.EqualTo(rear.MaxHealth));
            Assert.That(f.BreachLeft, Is.Positive);
            Assert.That(f.PierceActive, Is.False);
        }

        [TestCase(0f)]
        [TestCase(.37f)]
        [TestCase(1f)]
        [TestCase(1.5f)]
        public void DetonationUsesGroundRadiusAndScalesWithCharge(float hold)
        {
            var hero = Bag(12);
            var side = Bag(9, 3.9f);
            var f = Fighter(hero, side);
            f.Cast(Skill.W, P(9, 3));
            Assert.That(f.BeginCharge(hero.Position), Is.True);
            f.Step(hold);
            float power = Math.Min(hold, 1);
            Assert.That(f.Charge, Is.EqualTo(power).Within(.0001));
            Assert.That(f.AimRange, Is.EqualTo(N.TapRange + power * (N.ChargedRange - N.TapRange)).Within(.001));
            Assert.That(f.AimWidth, Is.EqualTo(N.TapWidth + power * (N.ChargedWidth - N.TapWidth)).Within(.001));
            f.Cast(Skill.Q, hero.Position);
            f.Step(.3f);
            float blast = N.BreachDamage + (N.FullBreachDamage - N.BreachDamage) * power;
            Assert.That(side.Health, Is.EqualTo(side.MaxHealth - blast).Within(.01));
            Assert.That(hero.Health, Is.EqualTo(hero.MaxHealth - blast - N.TapDamage -
                power * (N.ChargedDamage - N.TapDamage)).Within(.01));
            Assert.That(f.BreachLeft, Is.Zero);
            Assert.That(side.RootLeft, Is.InRange(.8f, 1.1f));
            Assert.That(side.CanAct, Is.True, "Root prevents movement but not attacks");
            Assert.That(side.MovementMultiplier, Is.Zero);
            Assert.That(side.ExposedLeft, Is.Positive);
            f.Step(1.11f);
            Assert.That(side.MovementMultiplier, Is.EqualTo(1));
            f.Step(3);
            Assert.That(side.ExposedLeft, Is.Zero);
        }

        [Test]
        public void ChargeKeepsWalkingCanFreezeAndCancelsOnStun()
        {
            var f = Fighter();
            f.Move(P(8));
            f.BeginCharge(P(0, 6));
            f.Step(.5f);
            Assert.That(f.Position.X, Is.EqualTo(N.Speed * .8f * .5f).Within(.01));
            Assert.That(f.Facing.Z, Is.EqualTo(1));
            f.FreezeCharge();
            f.Step(.4f);
            Assert.That(f.Charge, Is.EqualTo(.5f).Within(.001));
            f.TryStun(.25f);
            Assert.That(f.IsCharging, Is.False);
            Assert.That(f.Cooldown(Skill.Q), Is.Zero);
            Assert.That(f.BeginCharge(P(8)), Is.False);
        }

        [Test]
        public void HiddenTargetCanBeRevealedAndSlowedUntilExactExpiry()
        {
            var hidden = Bag(8);
            hidden.Concealed = true;
            var f = Fighter(hidden);
            Assert.That(f.Attack(hidden), Is.False);
            f.Cast(Skill.W, hidden.Position);
            Assert.That(hidden.Targetable && f.Reveals(P(9)), Is.True);
            Assert.That(hidden.MovementMultiplier, Is.EqualTo(.7f).Within(.001));
            f.Step(N.BreachDuration - .01f);
            Assert.That(hidden.Visible, Is.True);
            f.Step(.01f);
            Assert.That(hidden.Visible || hidden.InBreach, Is.False);
            Assert.That(hidden.Slow, Is.Zero);
        }

        [Test]
        public void ExposedArmorIsReducedForFourSeconds()
        {
            var target = new CombatTarget(P(6), armor: 100);
            var f = Fighter(target);
            f.Cast(Skill.Q, P(9));
            f.Step(.3f);
            Assert.That(target.Armor, Is.EqualTo(85));
            Assert.That(target.TakeDamage(185), Is.EqualTo(100).Within(.001));
            f.Step(4);
            Assert.That(target.TakeDamage(200), Is.EqualTo(100).Within(.001));
        }

        [Test]
        public void BreachAdvanceFrenzyThreeAlternatingStrikesAndSharedRetreat()
        {
            var victim = Bag(9);
            var f = Fighter(victim);
            f.ReceiveDamage(400);
            f.Cast(Skill.W, victim.Position);
            f.Cast(Skill.Q, victim.Position);
            f.Step(.25f);
            Wolf(f);
            Assert.That(f.FlashCharges, Is.EqualTo(1));
            Assert.That(f.Cooldown(Skill.Q), Is.Zero);
            Assert.That(f.Cooldown(Skill.W), Is.Zero);
            Assert.That(f.Cast(Skill.E, default), Is.False);
            Assert.That(f.Cast(Skill.W, victim.Position), Is.True);
            Assert.That(f.FlashCharges, Is.EqualTo(3));
            float before = victim.Health;
            f.Attack(victim);
            Assert.That(f.Position.X, Is.GreaterThan(victim.Position.X));
            Assert.That(f.Cooldown(Skill.W), Is.EqualTo(N.FrenzyCooldown - 1).Within(.001));
            f.Step(N.MeleeInterval);
            Assert.That(f.Position.X, Is.LessThan(victim.Position.X));
            f.Step(N.MeleeInterval);
            Assert.That(f.Position.X, Is.GreaterThan(victim.Position.X));
            Assert.That(f.FlashCharges, Is.Zero);
            Assert.That(f.Health, Is.EqualTo(N.Health - 400 + 3 * N.FlashHeal).Within(.01));
            Assert.That(before - victim.Health, Is.EqualTo(3 * N.BasicDamage * 1.3f).Within(.01));
            f.Stop();
            f.Step(N.ShiftCooldown - .4f - 2 * N.MeleeInterval);
            Assert.That(f.Cast(Skill.E, default), Is.True);
            Assert.That(f.IsWorgen || f.FlashCharges > 0, Is.False, "Revert on cast");
            f.Step(.5f);
            Assert.That(f.IsWorgen, Is.False);
            Assert.That(f.Cooldown(Skill.E), Is.EqualTo(4.5f).Within(.001));
            Assert.That(f.Speed, Is.EqualTo(N.Speed * 1.25f));
            Assert.That(f.Cooldown(Skill.W), Is.GreaterThan(2));
        }

        [TestCase(TargetKind.Monster, 1)]
        [TestCase(TargetKind.Minion, 1)]
        [TestCase(TargetKind.Champion, 2)]
        [TestCase(TargetKind.Dummy, 2)]
        public void FrenzyGrantDependsOnTargetAndExpires(TargetKind kind, int expected)
        {
            var f = Fighter(Bag(12, 0, kind));
            Wolf(f);
            f.Cast(Skill.W, default);
            Assert.That(f.FlashCharges, Is.EqualTo(expected));
            f.Step(4);
            Assert.That(f.FlashCharges, Is.Zero);
            Assert.That(f.AttackRange, Is.EqualTo(N.MeleeReach));
        }

        [Test]
        public void JugularConsumesExposeAmplifiesDamageAndCutsHealing()
        {
            var victim = Bag(9);
            var behind = Bag(1, 3);
            var f = Fighter(victim, behind);
            f.Cast(Skill.Q, victim.Position);
            f.Step(.25f);
            Wolf(f);
            float hp = victim.Health;
            Assert.That(f.Cast(Skill.Q, victim.Position), Is.True);
            f.Step(.04f);
            float expected = N.JugularDamage + N.ExposedBonus + (victim.MaxHealth - hp) * N.MissingHealth;
            Assert.That(hp - victim.Health, Is.EqualTo(expected).Within(.01));
            Assert.That(victim.ExposedLeft, Is.Zero);
            Assert.That(victim.WoundsLeft, Is.InRange(2.9f, 3));
            Assert.That(victim.Heal(100), Is.EqualTo(100 * (1 - N.HealingReduction)).Within(.01));
            f.Step(3);
            Assert.That(victim.Heal(100), Is.EqualTo(100));
            Assert.That(behind.Health, Is.EqualTo(behind.MaxHealth));
        }

        [Test]
        public void HumanRoarsBeforeDraggingAllAndInterruptReleasesTheGroup()
        {
            var a = Bag(4);
            var b = Bag(10, 1);
            var f = Fighter(a, b);
            f.Cast(Skill.R, P(18));
            f.Step(.44f);
            Assert.That(f.IsWorgen || f.Dashing, Is.False);
            Assert.That(f.Move(P(2)), Is.False);
            f.Step(.01f);
            Assert.That(f.Dashing && f.IsWorgen, Is.True);
            f.Step(.27f);
            Assert.That(a.Dragged && b.Dragged, Is.True);
            Assert.That(a.CanAct || b.CanAct, Is.False);
            Assert.That(a.Position.X, Is.GreaterThan(8));
            f.TryStun(.5f);
            Assert.That(a.Dragged || b.Dragged || f.Locked && f.Dashing, Is.False);
            Assert.That(a.Health, Is.EqualTo(a.MaxHealth));
        }

        [Test]
        public void WorgenHuntStartsImmediatelyCarriesAllAndStopsAtSolid()
        {
            var a = Bag(13);
            var b = Bag(17, 1);
            var other = Bag(16, 4);
            var f = Fighter(a, b, other);
            Wolf(f);
            a.TakeDamage(200);
            Assert.That(f.Cast(Skill.R, P(33)), Is.True);
            Assert.That(f.Dashing && f.RoarLeft == 0, Is.True);
            f.Step(.5f);
            Assert.That(f.Position.X, Is.InRange(18.27f, 18.29f));
            Assert.That(a.Position.X - f.Position.X, Is.GreaterThan(2 * Arena.MarkerRadius));
            Assert.That(b.Position.X - f.Position.X, Is.GreaterThan(2 * Arena.MarkerRadius));
            Assert.That(Math.Abs(a.Position.Z - b.Position.Z), Is.GreaterThan(2 * Arena.MarkerRadius));
            Assert.That(a.Position.X, Is.GreaterThan(19));
            Assert.That(b.Position.X, Is.GreaterThan(19));
            Assert.That(a.Health, Is.EqualTo(a.MaxHealth - 200 - N.SlamDamage - 200 * N.SlamMissingHealth).Within(.01));
            Assert.That(b.Health, Is.EqualTo(b.MaxHealth - N.SlamDamage).Within(.01));
            Assert.That(a.Dragged || b.Dragged || f.Locked, Is.False);
            Assert.That(other.Health, Is.EqualTo(other.MaxHealth));
            foreach (var t in f.Targets) Assert.That(Arena.IsWalkable(t.Position.X, t.Position.Z), Is.True);
        }

        [Test]
        public void PredatorBonusNeedsAPreyInTheDirectionOfTravel()
        {
            var victim = Bag(14);
            var f = Fighter(victim);
            Wolf(f);
            Assert.That(f.Move(P(17)));
            Assert.That(f.Speed, Is.EqualTo(N.Speed));
            victim.TakeDamage(.55f * victim.MaxHealth);
            Assert.That(f.Speed, Is.EqualTo(N.Speed), "Strictly below 45%");
            victim.TakeDamage(1);
            Assert.That(f.Speed, Is.EqualTo(N.Speed * (1 + N.ChaseBonus)).Within(.001));
            f.Move(P(0));
            Assert.That(f.Speed, Is.EqualTo(N.Speed));
            victim.Heal(victim.MaxHealth);
            var marked = Fighter(victim);
            marked.Cast(Skill.Q, P(15));
            marked.Step(.4f);
            Wolf(marked);
            marked.Move(P(17));
            Assert.That(marked.Speed, Is.GreaterThan(N.Speed));
            victim.Concealed = true;
            Assert.That(marked.Speed, Is.EqualTo(N.Speed), "Hidden marks do not disclose direction");
        }

        [Test]
        public void ABodyAtTheBackDoesNotBlockTheNextForwardLunge()
        {
            var target = Bag(9);
            var f = Fighter(target);
            Wolf(f);
            float before = target.Health;
            f.Cast(Skill.Q, P(-4));
            f.Step(.3f);
            Assert.That(target.Health, Is.EqualTo(before));
            Assert.That(f.Position.X, Is.EqualTo(9 - 2*Arena.MarkerRadius - N.LungeRange).Within(.001));
        }

        [Test]
        public void LandingLeavesOneSecondOfBonusSpeedAfterTheRoll()
        {
            var f = Fighter();
            Wolf(f);
            f.ResetCooldowns();
            f.Cast(Skill.E, default);
            Assert.That(f.IsWorgen, Is.False);
            Assert.That(f.GroundDash, Is.EqualTo(FighterMove.Retreat));
            f.Step(.37f);
            Assert.That(f.Speed, Is.EqualTo(1.25f*N.Speed).Within(.001));
            f.Step(.97f);
            Assert.That(f.Speed, Is.GreaterThan(N.Speed));
            f.Step(.04f);
            Assert.That(f.Speed, Is.EqualTo(N.Speed));
        }

        [Test]
        public void SweepStaysWalkableAtObliqueAndGrazingAngles()
        {
            var random = new Random(602);
            for (int test = 0; test < 100; test++)
            {
                ArenaPoint FreePoint()
                {
                    ArenaPoint p;
                    do p = P((float)random.NextDouble()*140-70, (float)random.NextDouble()*84-42);
                    while (!Arena.IsWalkable(p.X, p.Z));
                    return p;
                }
                var start = FreePoint();
                var destination = FreePoint();
                float angle = (float)(random.NextDouble()*2*Math.PI);
                var near = P(start.X+6*(float)Math.Cos(angle), start.Z+6*(float)Math.Sin(angle));
                var bag = new CombatTarget(Arena.IsWalkable(near.X, near.Z) ? near : destination);
                var f = new FighterState(new MarkerState(start), new[] { bag }, kind: FighterKind.Nascimento);
                foreach (var skill in new[] { Skill.E, Skill.Q, Skill.R, Skill.E })
                {
                    f.ResetCooldowns();
                    Assert.That(f.Cast(skill, skill == Skill.R ? bag.Position : destination));
                    for (int i = 0; i < 32 && f.Locked; ++i)
                    {
                        f.Step(1f/53);
                        Assert.That(Arena.IsWalkable(f.Position.X, f.Position.Z), Is.True);
                        Assert.That(Arena.IsWalkable(bag.Position.X, bag.Position.Z), Is.True);
                    }
                    Assert.That(f.Locked || bag.Dragged, Is.False);
                }
            }
        }

        [Test]
        public void WallsBlockShotsDashesAndFlashLandings()
        {
            var victim = Bag(0, 16);
            var f = Fighter(victim);
            f.BeginCharge(victim.Position);
            f.Step(1);
            f.Cast(Skill.Q, victim.Position);
            f.Step(.2f);
            Assert.That(victim.Health, Is.EqualTo(victim.MaxHealth));
            f.Cast(Skill.E, victim.Position);
            f.Step(.5f);
            Assert.That(f.Position.Z, Is.InRange(8.79f, 8.8f));
            f.Cast(Skill.Q, victim.Position);
            f.Step(.3f);
            Assert.That(victim.Health, Is.EqualTo(victim.MaxHealth));
            var near = Bag(0, 8);
            f = Fighter(near);
            f.Cast(Skill.E, near.Position);
            f.Step(.3f);
            f.Cast(Skill.W, default);
            f.Attack(near);
            Assert.That(f.Position.Z, Is.LessThan(8));
            Assert.That(f.FlashCharges, Is.EqualTo(2));
        }
    }
}
