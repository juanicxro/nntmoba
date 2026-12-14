using System;
using System.Collections.Generic;
using static NntMoba.Simulation.CombatGeometry;
using N = NntMoba.Simulation.NascimentoConfig;

namespace NntMoba.Simulation
{
    public sealed partial class FighterState
    {
        public bool IsCharging { get; private set; }
        public bool ChargeFrozen { get; private set; }
        public float Charge => (float)(chargeTime / N.ChargeTime);
        public float AimRange => Blend(N.TapRange, N.ChargedRange, Charge);
        public float AimWidth => Blend(N.TapWidth, N.ChargedWidth, Charge);
        public float LaserRange => ClearRange(Position, Facing, AimRange, 0);
        public ArenaPoint BreachCenter { get; private set; }
        public float BreachLeft { get; private set; }
        public ArenaPoint PierceOrigin { get; private set; }
        public ArenaPoint PiercePosition => Offset(PierceOrigin, pierceAxis, pierceDistance);
        public bool PierceActive => pierceDistance < pierceRange;
        public float PiercePower { get; private set; }
        private double chargeTime;
        private ArenaPoint pierceAxis;
        private float pierceDistance, pierceRange, pierceSpeed, pierceWidth;
        private readonly HashSet<CombatTarget> pierced = new HashSet<CombatTarget>();

        public bool BeginCharge(ArenaPoint cursor)
        {
            if (!IsNascimento || IsWorgen || IsCharging || Locked || Cooldown(Skill.Q) > 0 || PierceActive)
                return false;
            if (AttackTarget != null) Body.StopAt(Position);
            CancelOrders(cancelBasic: true);
            IsCharging = true;
            AimCharge(cursor);
            Perform(FighterMove.Charge, false);
            return true;
        }

        public void AimCharge(ArenaPoint cursor)
        {
            if (IsCharging) Facing = Direction(Position, cursor, Facing);
        }

        public void FreezeCharge() => ChargeFrozen = IsCharging;

        public void CancelCharge()
        {
            IsCharging = ChargeFrozen = false;
            chargeTime = 0;
        }

        private static float Blend(float tap, float full, float t) => tap + (full - tap) * t;

        private bool Fire(ArenaPoint cursor)
        {
            if (PierceActive) return false;
            CancelOrders(cancelBasic: true);
            Facing = Direction(Position, cursor, Facing);
            PiercePower = Charge;
            PierceOrigin = Position;
            pierceAxis = Facing;
            pierceDistance = 0;
            pierceRange = LaserRange;
            pierceSpeed = Blend(N.TapSpeed, N.ChargedSpeed, Charge);
            pierceWidth = AimWidth;
            pierced.Clear();
            CancelCharge();
            cooldowns[0] = N.PierceCooldown;
            Perform(FighterMove.Pierce, PiercePower >= .999f);
            return true;
        }

        private void StepPierce(float dt)
        {
            if (!PierceActive) return;
            float end = Math.Min(pierceRange, pierceDistance + pierceSpeed * dt);
            CombatTarget first = null;
            // Bound this tick by the first champion before resolving the cylinder
            // or any troop. A target behind the champion must never receive a hit.
            for (int i = 0; i < Targets.Count; i++)
            {
                var t = Targets[i];
                if (!t.Damageable || !t.IsChampion) continue;
                float entry = Entry(t);
                if (entry > end) continue;
                end = entry;
                first = t;
            }
            float zone = BreachLeft > 0 ? CircleEntry(PierceOrigin, pierceAxis, BreachCenter, N.BreachRadius)
                : float.PositiveInfinity;
            bool detonate = zone >= pierceDistance && zone <= end;
            if (detonate) HitTroops(zone);
            if (detonate) Detonate();
            HitTroops(end);
            pierceDistance = end;
            if (first == null) return;
            pierceRange = end;
            if (Hit(first, Blend(N.TapDamage, N.ChargedDamage, PiercePower)))
                first.ExposedLeft = N.ExposedDuration;

            float Entry(CombatTarget target)
            {
                float d = HitDistance(PierceOrigin, pierceAxis, target, end, pierceWidth, false);
                return d >= pierceDistance ? d : float.PositiveInfinity;
            }

            void HitTroops(float limit)
            {
                for (int i = 0; i < Targets.Count; i++)
                {
                    var t = Targets[i];
                    if (t.IsChampion || !t.Damageable || pierced.Contains(t) || Entry(t) > limit) continue;
                    pierced.Add(t);
                    Hit(t, Blend(N.TapDamage, N.ChargedDamage, PiercePower) * N.CreepMultiplier);
                }
            }
        }

        public ArenaPoint BreachPoint(ArenaPoint cursor)
        {
            float d = Distance(Position, cursor);
            var axis = Direction(Position, cursor, Facing);
            float safe = ClearRange(Position, axis, Math.Min(d, N.BreachRange), .5f * Arena.Scale);
            return safe >= d ? cursor : Offset(Position, axis, safe);
        }

        public bool Reveals(ArenaPoint point) => BreachLeft > 0 && Distance(BreachCenter, point) <= N.BreachRadius;

        private void LaunchBreach(ArenaPoint cursor)
        {
            BreachCenter = BreachPoint(cursor);
            BreachLeft = N.BreachDuration;
            cooldowns[1] = N.BreachCooldown;
            Facing = Direction(Position, BreachCenter, Facing);
            UpdateBreach();
            Perform(FighterMove.Breach, false);
        }

        private void UpdateBreach()
        {
            for (int i = 0; i < Targets.Count; i++)
            {
                var t = Targets[i];
                t.InBreach = t.Damageable && Reveals(t.Position);
            }
        }

        private void Detonate()
        {
            Performed?.Invoke(FighterMove.Detonate, BreachCenter, pierceAxis, PiercePower >= .999f);
            float damage = Blend(N.BreachDamage, N.FullBreachDamage, PiercePower);
            for (int i = 0; i < Targets.Count; i++)
            {
                var target = Targets[i];
                if (!Reveals(target.Position) || !Hit(target, damage, HitKind.Burst)) continue;
                target.RootLeft = N.RootDuration;
                target.ExposedLeft = N.ExposedDuration;
            }
            BreachLeft = 0;
            UpdateBreach();
        }
    }
}
