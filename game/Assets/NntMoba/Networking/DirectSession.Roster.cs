using FishNet.Connection;
using FishNet.Transporting;
using NntMoba.Client;
using NntMoba.Server;
using UnityEngine;

namespace NntMoba.Networking
{
    public sealed partial class DirectSession
    {
        private Match match;
        private LocalMarker leftView;
        private LocalMarker rightView;
        private ArenaCamera arenaCamera;

        private void InitializeRoster(SessionRole role)
        {
            var template = FindFirstObjectByType<LocalMarker>();
            if (template != null)
            {
                template.enabled = false;
                template.gameObject.SetActive(false);
            }
            if (role == SessionRole.Server)
            {
                match = new Match();
                manager.ServerManager.OnAuthenticationResult += OnJoin;
                manager.ServerManager.OnRemoteConnectionState += OnRemoteState;
                return;
            }

            if (template == null)
                throw new System.InvalidOperationException("A cena do cliente precisa de um marcador local.");
            leftView = template;
            rightView = Instantiate(leftView);
            arenaCamera = FindFirstObjectByType<ArenaCamera>();
            var colors = new MaterialPropertyBlock();
            colors.SetColor("_BaseColor", new Color(1f, 0.45f, 0.2f));
            rightView.GetComponent<Renderer>().SetPropertyBlock(colors);
            manager.ClientManager.RegisterBroadcast<MatchSnapshot>(ReceiveSnapshot);
        }

        private void OnJoin(NetworkConnection connection, bool accepted)
        {
            if (!accepted || match.Find(connection.ClientId) != null)
                return;

            if (!match.TryJoin(connection.ClientId))
            {
                Debug.Log($"[NntMoba] Arena cheia. Conexão recusada: {connection.ClientId}");
                connection.Disconnect(true);
                return;
            }
            Debug.Log($"[NntMoba] Entrou: {connection.ClientId}");
            PublishSnapshot();
        }

        private void OnRemoteState(NetworkConnection connection, RemoteConnectionStateArgs args)
        {
            if (args.ConnectionState != RemoteConnectionState.Stopped || !match.Leave(args.ConnectionId))
                return;

            Debug.Log($"[NntMoba] Saiu: {args.ConnectionId}");
            if (manager.ServerManager.Started)
                PublishSnapshot();
        }

        private void PublishSnapshot()
        {
            var snapshot = new MatchSnapshot
            {
                Left = MarkerSnapshot.From(match.Left),
                Right = MarkerSnapshot.From(match.Right)
            };
            LogPositions(snapshot);
            foreach (var connection in manager.ServerManager.Clients.Values)
                if (connection.IsActive && match.Find(connection.ClientId) != null)
                    manager.ServerManager.Broadcast(connection, snapshot);
        }

        private void ReceiveSnapshot(MatchSnapshot snapshot, Channel channel)
        {
            LogPositions(snapshot);
            Apply(leftView, snapshot.Left);
            Apply(rightView, snapshot.Right);

            int local = manager.ClientManager.Connection.ClientId;
            if (local < 0 || arenaCamera == null)
                return;
            if (snapshot.Left.ConnectionId == local)
                arenaCamera.Follow(leftView.transform);
            else if (snapshot.Right.ConnectionId == local)
                arenaCamera.Follow(rightView.transform);
        }

        private static void Apply(LocalMarker view, MarkerSnapshot marker)
        {
            var player = view.gameObject;
            if (marker.ConnectionId < 0)
            {
                player.SetActive(false);
                return;
            }
            var position = new Vector3(marker.X, 0.35f, marker.Z);
            var delta = player.activeSelf ? position - view.transform.position : Vector3.zero;
            view.transform.position = position;
            if (!player.activeSelf)
            {
                player.name = $"Player {marker.ConnectionId}";
                player.SetActive(true);
            }
            view.PresentSnapshot(delta, marker.AtDestination);
        }

        private void ClearViews()
        {
            if (leftView != null)
                leftView.gameObject.SetActive(false);
            if (rightView != null)
                rightView.gameObject.SetActive(false);
        }

        private void ReleaseRoster()
        {
            if (manager == null)
                return;
            if (match != null && manager.ServerManager != null)
            {
                manager.ServerManager.OnAuthenticationResult -= OnJoin;
                manager.ServerManager.OnRemoteConnectionState -= OnRemoteState;
            }
            if (match == null && manager.ClientManager != null)
                manager.ClientManager.UnregisterBroadcast<MatchSnapshot>(ReceiveSnapshot);
        }
    }
}
