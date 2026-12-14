using System;
using static NntMoba.Simulation.CombatGeometry;
using static NntMoba.Simulation.MuayThaiFighterConfig;

namespace NntMoba.Simulation
{
    public sealed partial class FighterState
    {
        public bool Cast(Skill skill, ArenaPoint cursor)
        {
            if (IsNascimento) return CastNascimento(skill, cursor);
            if (Clinched)
            {
                if (skill == Skill.R) return false;
                EndClinch(skill, cursor);
                return true;
            }
            if (Locked || Cooldown(skill) > 0) return false;
            bool hot = Heated;
            if (skill == Skill.W)
            {
                Drag(hot);
                return true;
            }

            // A cast may weave between the two hits of a committed basic.
            Halt(cancelBasic: false);
            Facing = Direction(Position, cursor, Facing);
            if (hot) lombra -= EnhancedCost;
            switch (skill)
            {
                case Skill.Q:
                    cooldowns[0] = TeepCooldown;
                    Perform(FighterMove.Teep, hot);
                    Teep(hot);
                    break;
                case Skill.E:
                    cooldowns[2] = ElbowCooldown;
                    Perform(FighterMove.Elbow, hot);
                    Elbow(hot);
                    break;
                case Skill.R:
                    cooldowns[3] = TigerCooldown;
                    followTarget = null;
                    dashHeated = hot;
                    dashLeft = DashRange;
                    Perform(FighterMove.Dash, hot);
                    break;
            }
            return true;
        }

        private void Teep(bool hot)
        {
            CombatTarget first = null;
            float best = float.PositiveInfinity;
            foreach (var target in Targets)
            {
                if (!target.Targetable) continue;
                float entry = HitDistance(Position, Facing, target, TeepRange, TeepHalfWidth, false);
                if (entry >= best) continue;
                best = entry;
                first = target;
            }
            if (first == null || !Hit(first, TeepDamage)) return;
            if (!hot)
                Gain(TeepGain * first.Efficiency);
            else
                first.Push(Facing, TeepPush, PushSpeed, WallStun);
        }

        private void Drag(bool hot)
        {
            cooldowns[1] = DragCooldown;
            SpeedLeft = SpeedDuration;
            combatTime = OutOfCombat;
            Perform(FighterMove.Drag, hot);
            if (hot)
            {
                charging = 0;
                regenRate = RegenPerPoint * lombra / RegenDuration;
                regenTime = RegenDuration;
                lombra = 0;
            }
            else
                charging = DragDuration;
        }

        private void Elbow(bool hot)
        {
            float efficiency = 0;
            foreach (var target in Targets)
            {
                if (!target.Targetable || float.IsInfinity(HitDistance(Position, Facing, target,
                    ElbowRange, ElbowHalfWidth, true))) continue;
                bool crit = roll() < CritChance;
                float damage = hot ? HotElbowDamage : ElbowDamage;
                Hit(target, crit ? damage * CritMultiplier : damage, crit ? HitKind.Critical : HitKind.Normal);
                if (hot) target.ApplySlow(elbow: true);
                efficiency = Math.Max(efficiency, target.Efficiency);
            }
            // One action earns one grant, even when the triangle covers a group.
            if (!hot) Gain(ElbowGain * efficiency);
        }

        private void StepPush(CombatTarget target, float dt)
        {
            float travel = Math.Min(target.PushLeft, target.PushSpeed * dt);
            float moved = Sweep(target.Position, target.PushAxis, travel, Targets, target, out var other, out bool wall);
            target.Position = Offset(target.Position, target.PushAxis, moved);
            target.PushLeft = Math.Max(0, target.PushLeft - moved);
            if (!wall && other == null) return;
            target.PushLeft = 0;
            if (target.ImpactStun <= 0) return;
            float stun = wall ? target.ImpactStun : Math.Min(target.ImpactStun, ClashStun);
            target.TryStun(stun);
            other?.TryStun(stun);
            Impact?.Invoke(target, wall ? HitKind.Wall : HitKind.Clash, 0);
        }

        private void StepDash(float dt)
        {
            float travel = Math.Min(dashLeft, DashSpeed * dt);
            float moved = Sweep(Position, Facing, travel, Targets, null, out var target, out bool wall);
            Body.StopAt(Offset(Position, Facing, moved));
            dashLeft = wall || target != null ? 0 : Math.Max(0, dashLeft - moved);
            if (target == null) return;

            // A click on the ground can put the player inside a stationary dummy.
            // Back out along the approach line, without passing through a solid.
            float overlap = 2 * Arena.MarkerRadius - Distance(Position, target.Position);
            Facing = Direction(Position, target.Position, Facing);
            if (overlap > .001f * Arena.Scale)
            {
                var back = new ArenaPoint(-Facing.X, -Facing.Z);
                float available = Sweep(Position, back, overlap, Targets, target, out _, out _);
                Body.StopAt(Offset(Position, back, available));
            }
            target.PushLeft = 0;
            Hit(target, TigerDamage);
            if (dashHeated) Hit(target, MaxHealth * TigerMaxHealthRatio, HitKind.Burst);
            if (target.Health <= 0) return;
            ClinchTarget = target;
            target.Clinched = true;
            ClinchLeft = ClinchDuration;
            Perform(FighterMove.Clinch, dashHeated);
        }

        private void EndClinch(Skill? choice, ArenaPoint cursor)
        {
            var target = ClinchTarget;
            target.Clinched = false;
            ClinchTarget = null;
            ClinchLeft = 0;
            combatTime = OutOfCombat;
            switch (choice)
            {
                case Skill.Q:
                    Facing = Direction(target.Position, cursor, Facing);
                    Performed?.Invoke(FighterMove.Throw, target.Position, Facing, true);
                    target.Push(Facing, ThrowRange, ThrowSpeed, ThrowStun);
                    break;
                case Skill.W:
                    Perform(FighterMove.Pressure, true);
                    Hit(target, PressureDamage);
                    FollowUp(target, true);
                    Gain(PressureGain);
                    ShieldLeft = ShieldDuration;
                    Shield = ShieldValue;
                    break;
                case Skill.E:
                    Perform(FighterMove.Finish, true);
                    Hit(target, FinishDamage + (target.MaxHealth - target.Health) * FinishMissingRatio, HitKind.Burst);
                    break;
                default:
                    Perform(FighterMove.Release, false);
                    target.Push(Facing, NeutralPush, PushSpeed, 0);
                    break;
            }
        }
    }
}
