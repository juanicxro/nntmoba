using NntMoba.Simulation;

namespace NntMoba.Server
{
    public sealed class Match
    {
        private bool stopPending;

        public sealed class Player
        {
            public int ConnectionId { get; }
            public MarkerState Marker { get; }

            internal Player(int connectionId, float spawnX)
            {
                ConnectionId = connectionId;
                Marker = new MarkerState(new ArenaPoint(spawnX, 0));
            }
        }

        public Player Left { get; private set; }
        public Player Right { get; private set; }

        public bool TryJoin(int connectionId)
        {
            if (connectionId < 0 || Find(connectionId) != null)
                return false;

            if (Left == null)
                Left = new Player(connectionId, -Arena.SpawnOffset);
            else if (Right == null)
                Right = new Player(connectionId, Arena.SpawnOffset);
            else
                return false;

            return true;
        }

        public Player Find(int connectionId)
        {
            if (Left?.ConnectionId == connectionId)
                return Left;
            return Right?.ConnectionId == connectionId ? Right : null;
        }

        public bool TryMove(int senderId, float x, float z)
        {
            var marker = Find(senderId)?.Marker;
            if (marker == null)
                return false;

            bool wasMoving = !marker.AtDestination;
            if (!marker.TrySetDestination(x, z))
                return false;

            // A stop at the current position changes state without moving on the next tick.
            stopPending |= wasMoving && marker.AtDestination;
            return true;
        }

        public bool Step(float seconds)
        {
            bool leftMoved = Advance(Left, seconds);
            bool rightMoved = Advance(Right, seconds);
            bool changed = leftMoved || rightMoved || stopPending;
            stopPending = false;
            return changed;
        }

        private static bool Advance(Player player, float seconds)
        {
            if (player == null)
                return false;

            var marker = player.Marker;
            var before = marker.Position;
            if (marker.AtDestination)
                return false;

            marker.Step(seconds);
            return before.X != marker.Position.X || before.Z != marker.Position.Z;
        }

        public bool Leave(int connectionId)
        {
            if (Left?.ConnectionId == connectionId)
                Left = null;
            else if (Right?.ConnectionId == connectionId)
                Right = null;
            else
                return false;
            return true;
        }
    }
}
