using System;
using static NntMoba.Simulation.CombatGeometry;
using static NntMoba.Simulation.CombatTarget;
using N = NntMoba.Simulation.NascimentoConfig;

namespace NntMoba.Simulation
{
    // Both forms use the existing order queue, A-Move acquisition, health and simulation clock.
    public sealed partial class FighterState
    {
        public bool IsWorgen { get; private set; }
        public int FlashCharges { get; private set; }
        public float FlashLeft { get; private set; }
        public ArenaPoint FlashStart { get; private set; }
        public float RoarLeft { get; private set; }
        public FighterMove? GroundDash { get; private set; }
        private float travelLeft, travelRange, travelSpeed;
        private bool rightSlash;

        private float NascimentoReach => !IsWorgen ? N.RangedReach :
            FlashCharges > 0 ? N.FlashReach : N.MeleeReach;

        private float NascimentoSpeed()
        {
            if (IsCharging) return N.Speed * (1 - N.AimPenalty);
            if (!IsWorgen) return N.Speed * (SpeedLeft > 0 ? 1 + N.RetreatBonus : 1);
            if (Body.AtDestination) return N.Speed;
            var heading = Direction(Position, Body.NextWaypoint, default);
            for (int i = 0; i < Targets.Count; i++)
            {
                var prey = Targets[i];
                if (!prey.Targetable || (prey.ExposedLeft <= 0 && prey.Health >= prey.MaxHealth * N.QuarryHealth))
                    continue;
                var direction = Direction(Position, prey.Position, default);
                if (direction.X * heading.X + direction.Z * heading.Z > .5f && Visible(Position, prey.Position))
                    return N.Speed * (1 + N.ChaseBonus);
            }
            return N.Speed;
        }

        private void StepNascimento(float dt)
        {
            FlashLeft = Tick(FlashLeft, dt);
            if (FlashLeft <= 0) FlashCharges = 0;
            if (IsCharging && !ChargeFrozen) chargeTime = Math.Min(N.ChargeTime, chargeTime + dt);
            StepPierce(dt);
            if (BreachLeft > 0)
            {
                BreachLeft = Tick(BreachLeft, dt);
                UpdateBreach();
            }
            if (StunLeft > 0) return;
            if (RoarLeft > 0)
            {
                RoarLeft = Tick(RoarLeft, dt);
                if (RoarLeft <= 0) BeginHunt();
            }
            else if (GroundDash.HasValue) StepTravel(dt);
            else StepBasic(dt);
        }

        private bool CastNascimento(Skill slot, ArenaPoint cursor)
        {
            if (Locked || Cooldown(slot) > 0) return false;
            if (slot == Skill.Q && !IsWorgen) return Fire(cursor);
            CancelCharge();
            if (slot == Skill.W)
            {
                if (IsWorgen) Frenzy();
                else LaunchBreach(cursor);
                return true;
            }
            Halt(cancelBasic: true);
            Facing = Direction(Position, cursor, Facing);
            switch (slot)
            {
                case Skill.Q:
                    cooldowns[4] = N.JugularCooldown;
                    Travel(FighterMove.Jugular, N.LungeRange, N.LungeSpeed);
                    break;
                case Skill.E:
                    cooldowns[2] = N.ShiftCooldown;
                    if (IsWorgen)
                    {
                        IsWorgen = false;
                        FlashCharges = 0;
                        FlashLeft = 0;
                        Travel(FighterMove.Retreat, N.RetreatRange, N.RetreatSpeed);
                    }
                    else
                    {
                        IsWorgen = true;
                        SpeedLeft = 0;
                        Travel(FighterMove.Advance, N.AdvanceRange, N.AdvanceSpeed);
                    }
                    break;
                case Skill.R:
                    cooldowns[3] = N.HuntCooldown;
                    if (IsWorgen) BeginHunt();
                    else
                    {
                        RoarLeft = N.RoarTime;
                        Perform(FighterMove.Roar, false);
                    }
                    break;
            }
            return true;
        }

        private void NascimentoBasic(CombatTarget target)
        {
            attackWait = IsWorgen ? N.MeleeInterval : N.RangedInterval;
            if (!IsWorgen)
            {
                Perform(FighterMove.RangedBasic, false);
                Hit(target, N.BasicDamage);
                return;
            }
            if (CanFlash(target, out var end))
            {
                // Approaching the same target again reverses this axis on the next strike.
                FlashStart = Position;
                Body.StopAt(end);
                Facing = Direction(end, target.Position, Facing);
                if (--FlashCharges == 0) FlashLeft = 0;
                cooldowns[5] = Math.Max(0, cooldowns[5] - N.FlashRefund);
                Perform(FighterMove.Flash, true);
                if (Hit(target, N.BasicDamage * N.FangMultiplier)) Heal(N.FlashHeal);
            }
            else
            {
                rightSlash = !rightSlash;
                Perform(rightSlash ? FighterMove.SlashRight : FighterMove.SlashLeft, false);
                Hit(target, N.BasicDamage * N.FangMultiplier);
            }
        }

        private bool CanFlash(CombatTarget target, out ArenaPoint landing)
        {
            landing = Position;
            if (FlashCharges == 0) return false;
            var axis = Direction(Position, target.Position, Facing);
            float gap = Distance(Position, target.Position);
            float limit = ClearRange(Position, axis, gap + N.FlashOffset, Arena.MarkerRadius);
            // If a wall would leave both feet inside the enemy, use the ordinary melee strike.
            if (limit < gap + 2 * Arena.MarkerRadius) return false;
            landing = Offset(Position, axis, limit);
            return true;
        }

        private void GrantCharges(int count)
        {
            FlashCharges = Math.Min(N.MaxCharges, FlashCharges + count);
            FlashLeft = N.ChargeLifetime;
        }

        private void Frenzy()
        {
            cooldowns[5] = N.FrenzyCooldown;
            Perform(FighterMove.Frenzy, false);
            for (int i = 0; i < Targets.Count; i++)
            {
                var target = Targets[i];
                if (target.Damageable && Distance(Position, target.Position) <= N.SpinRadius + Arena.MarkerRadius &&
                    Visible(Position, target.Position) && Hit(target, N.SpinDamage))
                    GrantCharges(target.IsChampion ? 2 : 1);
            }
        }

        private void ExecuteSlash()
        {
            double angle = N.SlashHalfAngle * Math.PI / 180;
            float cos = (float)Math.Cos(angle), sin = (float)Math.Sin(angle);
            for (int i = 0; i < Targets.Count; i++)
            {
                var target = Targets[i];
                if (!target.Damageable || Distance(Position, target.Position) > N.SlashReach + Arena.MarkerRadius ||
                    !Visible(Position, target.Position)) continue;
                float x = target.Position.X - Position.X, z = target.Position.Z - Position.Z;
                float along = x * Facing.X + z * Facing.Z;
                float across = Math.Abs(x * Facing.Z - z * Facing.X);
                if (along < 0) continue;
                // A target's body can graze the radial edge or the end of the arc.
                if (across * cos > along * sin)
                {
                    float d = Math.Min(N.SlashReach, along * cos + across * sin);
                    float u = along - d * cos, v = across - d * sin;
                    if (u * u + v * v > Arena.MarkerRadius * Arena.MarkerRadius) continue;
                }
                bool exposed = target.ExposedLeft > 0;
                float damage = N.JugularDamage + (target.MaxHealth - target.Health) * N.MissingHealth;
                Hit(target, damage + (exposed ? N.ExposedBonus : 0), HitKind.Burst);
                if (!exposed) continue;
                target.ExposedLeft = 0;
                target.WoundsLeft = N.WoundDuration;
            }
        }
    }
}
