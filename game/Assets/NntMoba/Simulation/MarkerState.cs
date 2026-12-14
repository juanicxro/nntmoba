using System;
using System.Collections.Generic;

namespace NntMoba.Simulation
{
    public sealed class MarkerState
    {
        public const float MovementSpeed = 4.8f;
        private readonly Stack<ArenaPoint> turns = new Stack<ArenaPoint>();

        public ArenaPoint Position { get; private set; }
        public ArenaPoint Destination { get; private set; }
        internal ArenaPoint NextWaypoint => turns.Count == 0 ? Destination : turns.Peek();
        public bool AtDestination => Position.X == Destination.X && Position.Z == Destination.Z;

        public MarkerState(ArenaPoint spawn)
        {
            if (!Arena.IsWalkable(spawn.X, spawn.Z))
                throw new ArgumentOutOfRangeException(nameof(spawn));

            Position = spawn;
            Destination = spawn;
        }

        public bool TrySetDestination(float x, float z)
        {
            if (!Arena.IsWalkable(x, z))
                return false;

            var goal = new ArenaPoint(x, z);
            if (!ArenaPath.TryPlan(Position, goal, turns))
                return false;
            Destination = goal;
            return true;
        }

        // A dash has already swept the entire segment. Discard any turns left
        // from the previous click so the next walk starts at the landing point.
        internal void StopAt(ArenaPoint point)
        {
            if (!Arena.IsWalkable(point.X, point.Z))
                throw new ArgumentOutOfRangeException(nameof(point));
            turns.Clear();
            Position = Destination = point;
        }

        public void Step(float seconds)
        {
            if (!(seconds >= 0f) || float.IsInfinity(seconds))
                throw new ArgumentOutOfRangeException(nameof(seconds));

            double travel = MovementSpeed * (double)seconds;
            while (travel > 0 && !AtDestination)
            {
                var next = NextWaypoint;
                double dx = next.X - (double)Position.X;
                double dz = next.Z - (double)Position.Z;
                double distance = Math.Sqrt(dx * dx + dz * dz);
                if (travel < distance)
                {
                    double fraction = travel / distance;
                    Position = new ArenaPoint(
                        (float)(Position.X + dx * fraction),
                        (float)(Position.Z + dz * fraction));
                    return;
                }

                Position = next;
                travel -= distance;
                if (turns.Count > 0)
                    turns.Pop();
            }
        }
    }
}
