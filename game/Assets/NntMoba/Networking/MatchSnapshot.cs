using FishNet.Broadcast;
using NntMoba.Server;

namespace NntMoba.Networking
{
    public struct MarkerSnapshot
    {
        public int ConnectionId;
        public float X;
        public float Z;

        public static MarkerSnapshot From(Match.Player player)
        {
            if (player == null)
                return new MarkerSnapshot { ConnectionId = -1 };

            var point = player.Marker.Position;
            return new MarkerSnapshot { ConnectionId = player.ConnectionId, X = point.X, Z = point.Z };
        }
    }

    public struct MatchSnapshot : IBroadcast
    {
        public MarkerSnapshot Left;
        public MarkerSnapshot Right;
    }
}
