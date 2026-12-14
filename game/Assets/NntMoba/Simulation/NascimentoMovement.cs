using System;
using System.Collections.Generic;
using static NntMoba.Simulation.CombatGeometry;
using N = NntMoba.Simulation.NascimentoConfig;

namespace NntMoba.Simulation
{
    public sealed partial class FighterState
    {
        private const float CarrySpacing = Arena.MarkerRadius * 2.1f;
        private readonly List<CombatTarget> carried = new List<CombatTarget>(4);

        private void Travel(FighterMove move, float range, float speed)
        {
            GroundDash = move;
            travelRange = range;
            travelLeft = ClearRange(Position, Facing, range, Arena.MarkerRadius);
            travelSpeed = speed;
            Perform(move, false);
        }

        private void BeginHunt()
        {
            IsWorgen = true;
            SpeedLeft = 0;
            Travel(FighterMove.DragRush, N.HuntRange, N.HuntSpeed);
        }

        private void InterruptTravel()
        {
            RoarLeft = travelLeft = 0;
            GroundDash = null;
            foreach (var t in carried) t.Dragged = false;
            carried.Clear();
        }

        private void StepTravel(float dt)
        {
            var move = GroundDash.Value;
            var start = Position;
            float step = Math.Min(travelLeft, travelSpeed * dt);
            CombatTarget contact = null;
            if (move == FighterMove.Advance || move == FighterMove.Jugular)
            {
                for (int i = 0; i < Targets.Count; i++)
                {
                    var t = Targets[i];
                    if (!t.Damageable || !Visible(start, t.Position)) continue;
                    if (move == FighterMove.Advance && !t.IsChampion && t.ExposedLeft <= 0) continue;
                    float x = t.Position.X - start.X, z = t.Position.Z - start.Z;
                    if (x * Facing.X + z * Facing.Z < 0) continue;
                    float distance = CircleEntry(start, Facing, t.Position, 2 * Arena.MarkerRadius);
                    if (distance > step) continue;
                    step = distance;
                    contact = t;
                }
            }
            bool blocked = false;
            if (move == FighterMove.DragRush)
            {
                Collect(start, step);
                // Leave room for the first row between the Worgen and a solid.
                // Otherwise Q after a slam could start inside a target.
                if (carried.Count > 0)
                {
                    float safe = ClearRange(start, Facing, step + CarrySpacing, Arena.MarkerRadius, out blocked);
                    if (blocked) step = Math.Max(0, safe - CarrySpacing);
                }
            }
            // Recheck the short segment too, since a long diagonal dash integrates in floats.
            float actual = ClearRange(start, Facing, step, Arena.MarkerRadius, out bool wall);
            Body.StopAt(Offset(start, Facing, actual));
            travelLeft = blocked || wall || contact != null ? 0 : Math.Max(0, travelLeft - actual);
            if (move == FighterMove.DragRush) Carry(dt);
            if (travelLeft > .0001f) return;
            travelLeft = 0;
            GroundDash = null;
            switch (move)
            {
                case FighterMove.Advance:
                    if (contact != null && contact.ExposedLeft > 0) GrantCharges(1);
                    break;
                case FighterMove.Retreat:
                    SpeedLeft = N.RetreatDuration;
                    break;
                case FighterMove.Jugular:
                    ExecuteSlash();
                    break;
                case FighterMove.DragRush:
                    Perform(FighterMove.Slam, false);
                    foreach (var t in carried)
                    {
                        t.Dragged = false;
                        Hit(t, N.SlamDamage + (t.MaxHealth - t.Health) * N.SlamMissingHealth, HitKind.Burst);
                    }
                    carried.Clear();
                    break;
            }
        }

        private void Collect(ArenaPoint from, float step)
        {
            for (int i = 0; i < Targets.Count; i++)
            {
                var target = Targets[i];
                if (!target.Damageable || target.Dragged) continue;
                if (CircleEntry(from, Facing, target.Position, N.HuntHalfWidth + Arena.MarkerRadius) > step ||
                    !Visible(from, target.Position)) continue;
                target.PushLeft = 0;
                target.Dragged = true;
                carried.Add(target);
            }
        }

        // Position the group in rows ahead of the shoulders. Sweep each victim
        // separately so a narrow opening cannot pull it through a wall.
        private void Carry(float dt)
        {
            var side = new ArenaPoint(-Facing.Z, Facing.X);
            for (int i = 0; i < carried.Count; i++)
            {
                var target = carried[i];
                int row = i / 3, count = Math.Min(3, carried.Count - 3 * row);
                var rowCenter = Offset(Position, Facing, (row + 1) * CarrySpacing);
                var goal = Offset(rowCenter, side, (i % 3 - (count - 1) * .5f) * CarrySpacing);
                var dir = Direction(target.Position, goal, Facing);
                float distance = Math.Min(Distance(target.Position, goal), 2 * N.HuntSpeed * dt);
                float safe = ClearRange(target.Position, dir, distance, Arena.MarkerRadius);
                target.Position = Offset(target.Position, dir, safe);
            }
        }
    }
}
