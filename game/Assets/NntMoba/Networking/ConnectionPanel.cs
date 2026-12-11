using System;
using NntMoba.Client;
using UnityEngine;

namespace NntMoba.Networking
{
    public sealed class ConnectionPanel : MonoBehaviour
    {
        private ArenaInput input;
        private string address = "192.168.0.";
        private string port = ConnectionOptions.DefaultPort.ToString();
        private string error = string.Empty;

        private void Awake()
        {
            input = FindFirstObjectByType<ArenaInput>();
            input.enabled = false;
        }

        private void OnGUI()
        {
            Rect safe = Screen.safeArea;
            float scale = Mathf.Min(safe.width / 640f, safe.height / 380f);
            if (scale <= 0)
                return;

            var original = GUI.matrix;
            var center = new Vector3(safe.center.x, Screen.height - safe.center.y, 0);
            GUI.matrix = Matrix4x4.TRS(center, Quaternion.identity, new Vector3(scale, scale, 1));
            var title = new GUIStyle(GUI.skin.label) { fontSize = 25, alignment = TextAnchor.MiddleCenter };
            var label = new GUIStyle(GUI.skin.label) { fontSize = 17 };
            var field = new GUIStyle(GUI.skin.textField) { fontSize = 22, alignment = TextAnchor.MiddleCenter };
            var button = new GUIStyle(GUI.skin.button) { fontSize = 20 };
            GUI.Box(new Rect(-248, -160, 496, 320), string.Empty);
            GUI.Label(new Rect(-220, -148, 440, 44), "Partida em rede local", title);
            GUI.Label(new Rect(-220, -92, 290, 28), "IPv4 do servidor", label);
            GUI.Label(new Rect(96, -92, 120, 28), "Porta UDP", label);
            address = GUI.TextField(new Rect(-220, -60, 300, 48), address, 15, field);
            port = GUI.TextField(new Rect(96, -60, 124, 48), port, 5, field);
            GUI.Label(new Rect(-220, -10, 440, 32), error, label);
            bool connect = GUI.Button(new Rect(-220, 26, 440, 54), "Conectar", button);
            bool offline = GUI.Button(new Rect(-220, 92, 440, 48), "Treinar sem rede", button);
            GUI.matrix = original;

            if (!connect && !offline)
                return;
            ConnectionOptions options = null;
            if (connect)
            {
                try
                {
                    options = ConnectionOptions.Parse(new[] { "-mobaConnect", address, "-mobaPort", port }, false);
                }
                catch (ArgumentException e)
                {
                    error = e.Message;
                    return;
                }
            }

            enabled = false;
            input.enabled = true;
            if (options != null)
                DirectSession.StartNetwork(options);
            Destroy(gameObject);
        }
    }
}
