using System.Collections.Generic;
using NntMoba.Simulation;

namespace NntMoba.Server
{
    public sealed class Match
    {
        private readonly Dictionary<int, MarkerState> markers = new Dictionary<int, MarkerState>();

        public bool TryJoin(int connectionId, ArenaPoint spawn)
        {
            return Arena.Contains(spawn.X, spawn.Z) &&
                markers.TryAdd(connectionId, new MarkerState(spawn));
        }

        public bool TryGetMarker(int connectionId, out MarkerState marker)
        {
            return markers.TryGetValue(connectionId, out marker);
        }

        public bool Leave(int connectionId)
        {
            return markers.Remove(connectionId);
        }
    }
}
