using System;
using FishNet.Managing;
using FishNet.Managing.Object;
using FishNet.Transporting;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace NntMoba.Networking
{
    public sealed partial class DirectSession : MonoBehaviour
    {
        private NetworkManager manager;
        private SinglePrefabObjects prefabs;
        private bool authenticated;
        private bool quitting;
        private string status;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Bootstrap()
        {
#if UNITY_SERVER && !UNITY_EDITOR
            const bool dedicated = true;
#else
            const bool dedicated = false;
#endif
            ConnectionOptions options;
            try
            {
                options = ConnectionOptions.Parse(Environment.GetCommandLineArgs(), dedicated);
            }
            catch (ArgumentException e)
            {
                Debug.LogError(e.Message);
                Application.Quit(2);
                return;
            }
            if (SceneManager.GetActiveScene().path != "Assets/Scenes/SampleScene.unity")
            {
                if (options.Role == SessionRole.Server)
                {
                    Debug.LogError("Servidor iniciado sem a cena da arena.");
                    Application.Quit(2);
                }
                return;
            }
            if (options.Role == SessionRole.Offline)
            {
                if (Application.isMobilePlatform || Array.IndexOf(Environment.GetCommandLineArgs(), "-mobaLobby") >= 0)
                    new GameObject("LAN").AddComponent<ConnectionPanel>();
                return;
            }
            StartNetwork(options);
        }

        internal static void StartNetwork(ConnectionOptions options)
        {
            var root = new GameObject("Direct session");
            root.SetActive(false);
            var session = root.AddComponent<DirectSession>();
            session.manager = root.AddComponent<NetworkManager>();
            // The initial protocol uses broadcasts, without spawning network prefabs.
            session.prefabs = ScriptableObject.CreateInstance<SinglePrefabObjects>();
            session.manager.SpawnablePrefabs = session.prefabs;
            root.SetActive(true);
            session.StartSession(options);
        }

        private void StartSession(ConnectionOptions options)
        {
            var server = manager.ServerManager;
            server.SetStartOnHeadless(false);
            InitializeRoster(options.Role);
            InitializeMovement(options.Role);
            SetStatus($"{options.Role} {options.Address}:{options.Port}");
            if (options.Role == SessionRole.Server)
            {
                server.OnServerConnectionState += OnServerState;
                var transport = manager.TransportManager.Transport;
                transport.SetServerBindAddress(options.Address, IPAddressType.IPv4);
                transport.SetServerBindAddress("::1", IPAddressType.IPv6);
                if (!server.StartConnection(options.Port))
                    ServerFailed();
            }
            else
            {
                manager.ClientManager.OnClientConnectionState += OnClientState;
                manager.ClientManager.OnAuthenticated += OnAuthenticated;
                if (!manager.ClientManager.StartConnection(options.Address, options.Port))
                    SetStatus("Falha ao iniciar conexão");
            }
        }

        private void OnServerState(ServerConnectionStateArgs args)
        {
            if (args.ConnectionState == LocalConnectionState.Stopped && !quitting)
                ServerFailed();
            else
                SetStatus($"Servidor: {args.ConnectionState}");
        }

        private void ServerFailed()
        {
            Debug.LogError("O servidor encerrou a conexão. Verifique o IP e a porta UDP.");
            Application.Quit(1);
        }

        private void OnClientState(ClientConnectionStateArgs args)
        {
            switch (args.ConnectionState)
            {
                case LocalConnectionState.Starting:
                    SetStatus("Conectando…");
                    break;
                case LocalConnectionState.Started:
                    SetStatus("Aguardando autenticação…");
                    break;
                case LocalConnectionState.Stopped:
                    ClearViews();
                    SetStatus(authenticated ? "Desconectado" : "Falha de conexão");
                    authenticated = false;
                    break;
            }
        }

        private void OnAuthenticated()
        {
            authenticated = true;
            SetStatus($"Conectado · jogador {manager.ClientManager.Connection.ClientId}");
        }

        private void SetStatus(string message)
        {
            status = message;
            Debug.Log($"[NntMoba] {message}");
        }

#if !UNITY_SERVER
        private void OnGUI()
        {
            var safe = Screen.safeArea;
            float scale = Mathf.Max(1, safe.height / 540f);
            var style = new GUIStyle(GUI.skin.label) { fontSize = Mathf.RoundToInt(14 * scale) };
            GUI.Label(new Rect(safe.x + 12, Screen.height - safe.yMax + 4, safe.width - 24, 32 * scale), status, style);
            if (!authenticated && manager.ClientManager != null &&
                manager.TransportManager.Transport.GetConnectionState(false) == LocalConnectionState.Stopped &&
                !manager.ServerManager.Started &&
                GUI.Button(new Rect(safe.center.x - 100 * scale, Screen.height - safe.center.y - 24 * scale,
                    200 * scale, 48 * scale), "Reconectar"))
                manager.ClientManager.StartConnection();
        }
#endif

        private void OnApplicationQuit() => quitting = true;

        private void OnDestroy()
        {
            ReleaseMovement();
            ReleaseRoster();
            if (manager != null)
            {
                if (manager.ServerManager != null)
                    manager.ServerManager.OnServerConnectionState -= OnServerState;
                if (manager.ClientManager != null)
                {
                    manager.ClientManager.OnClientConnectionState -= OnClientState;
                    manager.ClientManager.OnAuthenticated -= OnAuthenticated;
                }
            }
            if (prefabs != null)
                Destroy(prefabs);
        }
    }
}
