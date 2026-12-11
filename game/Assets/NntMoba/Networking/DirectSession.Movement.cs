using System;
using FishNet.Connection;
using FishNet.Transporting;
using NntMoba.Client;
using UnityEngine;

namespace NntMoba.Networking
{
    public sealed partial class DirectSession
    {
        private ArenaInput input;

        private void InitializeMovement(SessionRole role)
        {
            if (role == SessionRole.Server)
            {
                manager.ServerManager.RegisterBroadcast<MoveCommand>(OnMove, requireAuthentication: true);
                manager.TimeManager.OnTick += Simulate;
            }
            else
            {
                input = FindFirstObjectByType<ArenaInput>();
            }
        }

        private void Update()
        {
            if (input == null || !input.TryReadDestination(out var point) || !authenticated)
                return;

            manager.ClientManager.Broadcast(new MoveCommand { X = point.X, Z = point.Z });
        }

        private void OnMove(NetworkConnection sender, MoveCommand command, Channel channel)
        {
            if (sender.IsActive)
                match.TryMove(sender.ClientId, command.X, command.Z);
        }

        private void Simulate()
        {
            if (manager.ServerManager.Started && match.Step((float)manager.TimeManager.TickDelta))
                PublishSnapshot();
        }

        private static void LogPositions(MatchSnapshot snapshot)
        {
            var a = snapshot.Left;
            var b = snapshot.Right;
            if ((a.ConnectionId >= 0 && !a.AtDestination) || (b.ConnectionId >= 0 && !b.AtDestination))
                return;

            Debug.Log(FormattableString.Invariant(
                $"[NntMoba] Repouso: {a.ConnectionId}=({a.X:F3},{a.Z:F3}) {b.ConnectionId}=({b.X:F3},{b.Z:F3})"));
        }

        private void ReleaseMovement()
        {
            if (manager == null || match == null)
                return;
            if (manager.TimeManager != null)
                manager.TimeManager.OnTick -= Simulate;
            if (manager.ServerManager != null)
                manager.ServerManager.UnregisterBroadcast<MoveCommand>(OnMove);
        }
    }
}
