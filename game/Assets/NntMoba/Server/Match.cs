using NntMoba.Simulation;

namespace NntMoba.Server
{
    public sealed class Match
    {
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
