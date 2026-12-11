using System;

namespace NntMoba.Simulation
{
    public sealed class MarkerState
    {
        public const float MovementSpeed = 4f;

        public ArenaPoint Position { get; private set; }
        public ArenaPoint Destination { get; private set; }
        public bool AtDestination => Position.X == Destination.X && Position.Z == Destination.Z;

        public MarkerState(ArenaPoint spawn)
        {
            if (!Arena.Contains(spawn.X, spawn.Z))
                throw new ArgumentOutOfRangeException(nameof(spawn));

            Position = spawn;
            Destination = spawn;
        }

        public bool TrySetDestination(float x, float z)
        {
            if (!Arena.Contains(x, z))
                return false;

            Destination = new ArenaPoint(x, z);
            return true;
        }

        public void Step(float seconds)
        {
            if (!(seconds >= 0f) || float.IsInfinity(seconds))
                throw new ArgumentOutOfRangeException(nameof(seconds));

            double dx = Destination.X - (double)Position.X;
            double dz = Destination.Z - (double)Position.Z;
            double distance = Math.Sqrt(dx * dx + dz * dz);
            double travel = MovementSpeed * (double)seconds;
            if (travel >= distance)
            {
                Position = Destination;
                return;
            }

            double fraction = travel / distance;
            Position = new ArenaPoint(
                (float)(Position.X + dx * fraction),
                (float)(Position.Z + dz * fraction));
        }
    }
}
