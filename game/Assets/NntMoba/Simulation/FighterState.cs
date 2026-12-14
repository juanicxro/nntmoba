using System;
using System.Collections.Generic;
using static NntMoba.Simulation.CombatGeometry;
using static NntMoba.Simulation.CombatTarget;
using static NntMoba.Simulation.MuayThaiFighterConfig;

namespace NntMoba.Simulation
{
    public enum Skill { Q, W, E, R }
    public enum FighterKind { Tigre, Nascimento }
    public enum FighterMove
    {
        Jab, Straight, LowKick, Knee, Teep, Drag, Elbow, Dash, Clinch, Throw, Pressure, Finish, Release,
        RangedBasic, Charge, Pierce, Breach, Detonate, Advance, SlashLeft, SlashRight, Flash,
        Jugular, Frenzy, Retreat, Roar, DragRush, Slam
    }
    public enum HitKind { Normal, Critical, Burst, Wall, Clash, Protected, Immune }

    // The offline fighter owns no scene objects. The view consumes the same
    // events for animations, impacts, damage numbers and audio.
    public sealed partial class FighterState
    {
        public FighterKind Kind { get; }
        public bool IsNascimento => Kind == FighterKind.Nascimento;
        public float HealthCap => IsNascimento ? NascimentoConfig.Health : MaxHealth;
        public float AttackRange => IsNascimento ? NascimentoReach : BasicRange;
        public MarkerState Body { get; }
        public IReadOnlyList<CombatTarget> Targets { get; }
        public ArenaPoint Position => Body.Position;
        public ArenaPoint Facing { get; private set; } = new ArenaPoint(0, -1);
        public float Health => (float)health;
        public float Lombra => (float)lombra;
        public bool Heated => Lombra >= Hot;
        public bool InCombat => combatTime > 0;
        public float RegenLeft => (float)regenTime;
        public float ShieldLeft { get; private set; }
        public float Shield { get; private set; }
        public float SpeedLeft { get; private set; }
        public float StunLeft { get; private set; }
        public float Speed => IsNascimento ? NascimentoSpeed() : MoveSpeed * (1 + SpeedBoost * SpeedLeft / SpeedDuration);
        public CombatTarget AttackTarget { get; private set; }
        public bool IsAttackMoving { get; private set; }
        public CombatTarget ClinchTarget { get; private set; }
        public float ClinchLeft { get; private set; }
        public bool Clinched => ClinchTarget != null;
        public bool Dashing => dashLeft > 0 || GroundDash.HasValue;
        public float DashProgress => GroundDash.HasValue ? 1 - travelLeft / travelRange : 1 - dashLeft / DashRange;
        // Prediction for presentation only. StepDash still resolves actual
        // collisions against the current targets on every simulation tick.
        public float RemainingDashTime => GroundDash.HasValue ? travelLeft / travelSpeed : Dashing
            ? Sweep(Position, Facing, dashLeft, Targets, null, out _, out _) / DashSpeed : 0;
        public bool Locked => Clinched || Dashing || RoarLeft > 0 || StunLeft > 0;
        public CombatTarget Shooter { get; private set; }
        public ArenaPoint? Shot { get; private set; }
        public float Cooldown(Skill skill) => cooldowns[IsWorgen && skill <= Skill.W ? (int)skill + 4 : (int)skill];
        public event Action<FighterMove, ArenaPoint, ArenaPoint, bool> Performed;
        // A null target denotes the local fighter.
        public event Action<CombatTarget, HitKind, float> Impact;

        private readonly float[] cooldowns = new float[6];
        private readonly Func<double> roll;
        private double health, lombra, combatTime, regenTime, regenRate, charging;
        private float nextShot, dashLeft;
        private float attackWait, comboLeft, followDelay;
        private CombatTarget followTarget;
        private bool pressure, dashHeated;

        public FighterState(MarkerState body, IReadOnlyList<CombatTarget> targets,
            Func<double> criticalRoll = null, FighterKind kind = FighterKind.Tigre)
        {
            Kind = kind;
            health = HealthCap;
            Body = body ?? throw new ArgumentNullException(nameof(body));
            Targets = targets ?? throw new ArgumentNullException(nameof(targets));
            roll = criticalRoll ?? new Random().NextDouble;
        }

        public bool Move(ArenaPoint goal)
        {
            if (Locked || !Body.TrySetDestination(goal.X, goal.Z)) return false;
            CancelOrders(cancelBasic: true);
            return true;
        }

        private void CancelOrders(bool cancelBasic)
        {
            AttackTarget = null;
            IsAttackMoving = false;
            // Cancel a pending straight when kiting. The clinch knees are a
            // single ability and aren't part of the basic attack order.
            if (cancelBasic && !pressure) followTarget = null;
        }

        public void Stop()
        {
            CancelCharge();
            Halt(cancelBasic: true);
        }

        private void Halt(bool cancelBasic)
        {
            CancelOrders(cancelBasic);
            Body.StopAt(Position);
        }

        public bool Attack(CombatTarget target)
        {
            if (Locked || IsCharging || target == null || !target.Targetable) return false;
            if (AttackTarget == target) return true;
            Stop();
            AttackTarget = target;
            if (InReach(target) && attackWait <= 0 && followTarget == null) Strike(target);
            return true;
        }

        public bool AttackMove(ArenaPoint goal)
        {
            if (Locked || IsCharging || !Arena.IsWalkable(goal.X, goal.Z)) return false;
            var target = FindInRange(goal);
            if (target != null) return Attack(target);
            if (!Move(goal)) return false;
            IsAttackMoving = !Body.AtDestination;
            return true;
        }

        private CombatTarget FindInRange(ArenaPoint cursor)
        {
            // Use one basic range around the order point as the cursor's
            // neighbourhood. Distant clicks favour the nearest threat instead.
            CombatTarget nearCursor = null, nearFighter = null;
            float bestCursor = AttackRange, bestFighter = float.PositiveInfinity;
            for (int i = 0; i < Targets.Count; i++)
            {
                var candidate = Targets[i];
                if (!candidate.Targetable || !InReach(candidate)) continue;
                float toCursor = Distance(cursor, candidate.Position);
                if (toCursor <= bestCursor)
                {
                    bestCursor = toCursor;
                    nearCursor = candidate;
                }
                float toFighter = Distance(Position, candidate.Position);
                if (toFighter < bestFighter)
                {
                    bestFighter = toFighter;
                    nearFighter = candidate;
                }
            }
            return nearCursor ?? nearFighter;
        }

        public void Step(float seconds)
        {
            if (!(seconds >= 0) || float.IsInfinity(seconds))
                throw new ArgumentOutOfRangeException(nameof(seconds));
            // Bound the integration error for decaying effects, multiple impacts
            // and short decision windows even when the renderer drops frames.
            double remaining = seconds;
            while (remaining > 0)
            {
                float dt = (float)Math.Min(.01, remaining);
                remaining -= dt;
                if (dt < .0000001f) break;
                for (int i = 0; i < cooldowns.Length; i++)
                    cooldowns[i] = Tick(cooldowns[i], dt);
                attackWait = Tick(attackWait, dt);
                comboLeft = Tick(comboLeft, dt);
                StunLeft = Tick(StunLeft, dt);
                StepResource(dt);
                // Age every status before adding new ones. Otherwise a clash
                // shortens the stun on whichever dummy has the higher index.
                for (int i = 0; i < Targets.Count; i++)
                    Targets[i].Step(dt);
                for (int i = 0; i < Targets.Count; i++)
                {
                    var target = Targets[i];
                    if (target.PushLeft > 0) StepPush(target, dt);
                }
                if (IsNascimento) StepNascimento(dt);
                else if (Clinched)
                {
                    ClinchLeft -= dt;
                    if (ClinchLeft <= .000005f) EndClinch(null, default);
                }
                else if (Dashing) StepDash(dt);
                else if (StunLeft <= 0) StepBasic(dt);
                SpeedLeft = Tick(SpeedLeft, dt);
                StepShot(dt);
            }
        }

        private void StepResource(float dt)
        {
            if (charging > 0)
                Gain(DragGain * Consume(ref charging, dt) / DragDuration);
            if (regenTime > 0)
                Heal(regenRate * Consume(ref regenTime, dt));
            ShieldLeft = Tick(ShieldLeft, dt);
            if (ShieldLeft <= 0) Shield = 0;
            double draining = dt - Consume(ref combatTime, dt);
            if (draining < .000001 || lombra <= 0) return;
            double amount = Math.Min(lombra, DrainRate * draining);
            lombra -= amount;
            Heal(amount * (HealPerPoint + MissingHealthHealPerPoint * (MaxHealth - health)));
        }

        // Integrate the full last fraction of an effect. Dropping a short tick
        // here could leave a 20 + 30 charge just below the enhanced threshold.
        private static double Consume(ref double left, double seconds)
        {
            double slice = left <= seconds + .000001 ? left : seconds;
            left -= slice;
            return slice;
        }

        private void Gain(double points) => lombra = Math.Min(MaxLombra, lombra + points);
        private void Heal(double points) => health = Math.Min(HealthCap, health + points);

        private bool Hit(CombatTarget target, float damage, HitKind kind = HitKind.Normal)
        {
            float applied = target.TakeDamage(damage);
            if (applied <= 0) return false;
            combatTime = OutOfCombat;
            Impact?.Invoke(target, kind, applied);
            return true;
        }

        public float ReceiveDamage(float damage)
        {
            if (!(damage > 0)) return 0;
            if (Clinched)
            {
                Impact?.Invoke(null, HitKind.Immune, 0);
                return 0;
            }
            combatTime = OutOfCombat;
            bool protectedHit = RegenLeft > 0 || Shield > 0;
            if (RegenLeft > 0) damage *= 1 - DamageReduction;
            float absorbed = Math.Min(Shield, damage);
            Shield -= absorbed;
            // Practice cannot leave the local player permanently dead.
            float applied = Math.Min(Health - 1, damage - absorbed);
            health -= applied;
            Impact?.Invoke(null, protectedHit ? HitKind.Protected : HitKind.Normal, applied);
            return applied;
        }

        public bool TryStun(float seconds)
        {
            if (Clinched || !(seconds > 0)) return false;
            StunLeft = Math.Max(StunLeft, seconds);
            dashLeft = 0;
            if (IsNascimento) InterruptTravel();
            followTarget = null;
            Stop();
            return true;
        }

        private void StepBasic(float dt)
        {
            if (followTarget != null)
            {
                followDelay = Tick(followDelay, dt);
                if (followDelay <= 0)
                {
                    var second = followTarget;
                    followTarget = null;
                    if (second.Targetable && (pressure || InReach(second)))
                    {
                        Facing = Direction(Position, second.Position, Facing);
                        Perform(pressure ? FighterMove.Pressure : FighterMove.Straight, false);
                        if (Hit(second, pressure ? PressureDamage : StraightDamage) && !pressure)
                            Gain(PairGain * .5f * second.Efficiency);
                    }
                }
            }
            var target = AttackTarget;
            if (target != null && !target.Targetable)
            {
                Stop();
                return;
            }

            if (target != null && InReach(target))
            {
                if (!Body.AtDestination) Body.StopAt(Position);
                if (attackWait <= 0 && followTarget == null) Strike(target);
                return;
            }
            if (target != null && (Body.Destination.X != target.Position.X || Body.Destination.Z != target.Position.Z))
                Body.TrySetDestination(target.Position.X, target.Position.Z);
            var before = Position;
            Body.Step(dt * Speed / MarkerState.MovementSpeed);
            if (!IsCharging) Facing = Direction(before, Position, Facing);
            if (IsAttackMoving)
            {
                // Scan at simulation frequency, including the final step, so a
                // long frame cannot carry us past the first enemy on the path.
                var acquired = FindInRange(Body.Destination);
                if (acquired != null) Attack(acquired);
                else if (Body.AtDestination) IsAttackMoving = false;
            }
        }

        private bool InReach(CombatTarget target)
        {
            float distance = Distance(Position, target.Position);
            if (distance > AttackRange || !Visible(Position, target.Position)) return false;
            return !IsWorgen || distance <= NascimentoConfig.MeleeReach || CanFlash(target, out _);
        }

        private void Strike(CombatTarget target)
        {
            Facing = Direction(Position, target.Position, Facing);
            if (IsNascimento)
            {
                NascimentoBasic(target);
                return;
            }
            attackWait = AttackInterval;
            if (comboLeft <= 0)
            {
                comboLeft = ComboReset;
                Perform(FighterMove.Jab, false);
                if (Hit(target, JabDamage))
                    Gain(PairGain * .5f * target.Efficiency);
                FollowUp(target, false);
                return;
            }
            comboLeft = 0;
            if (Heated && target.CanKnee)
            {
                Perform(FighterMove.Knee, true);
                lombra -= KneeCost;
                Hit(target, KneeDamage);
                target.Knee();
            }
            else
            {
                Perform(FighterMove.LowKick, false);
                if (Hit(target, LowDamage))
                    Gain(LowGain * target.Efficiency);
                target.ApplySlow(elbow: false);
            }
        }

        private void Perform(FighterMove move, bool enhanced) =>
            Performed?.Invoke(move, Position, Facing, enhanced);

        private void FollowUp(CombatTarget target, bool isPressure)
        {
            followTarget = target;
            pressure = isPressure;
            followDelay = isPressure ? PressureGap : JabGap;
        }

        public void CycleLombra()
        {
            if (IsNascimento) return;
            charging = 0;
            lombra = Lombra < Hot ? Hot : Lombra < MaxLombra ? MaxLombra : 0;
            combatTime = OutOfCombat;
        }

        public void ResetCooldowns() => Array.Clear(cooldowns, 0, cooldowns.Length);

        public void ToggleShooter()
        {
            if (Shooter != null)
            {
                Shooter.RecoveryLocked = false;
                Shooter = null;
                Shot = null;
                return;
            }
            float best = float.PositiveInfinity;
            foreach (var target in Targets)
            {
                if (target.Kind != TargetKind.Dummy || !target.Targetable) continue;
                float distance = Distance(Position, target.Position);
                if (distance >= best) continue;
                best = distance;
                Shooter = target;
            }
            if (Shooter != null) Shooter.RecoveryLocked = true;
            nextShot = 0;
        }

        private void StepShot(float dt)
        {
            if (Shooter == null) return;
            nextShot = Tick(nextShot, dt);
            if (Shot == null && nextShot <= 0 && Shooter.CanAct && !Clinched)
            {
                Shot = Shooter.Position;
                nextShot = ShotInterval;
            }
            if (Shot == null) return;
            var start = Shot.Value;
            if (Distance(start, Position) <= ShotSpeed * dt + Arena.MarkerRadius)
            {
                ReceiveDamage(ShotDamage);
                Shot = null;
            }
            else
                Shot = Offset(start, Direction(start, Position, Facing), ShotSpeed * dt);
        }
    }
}
