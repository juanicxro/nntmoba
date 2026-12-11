using System;
using NntMoba.Client;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;

namespace NntMoba.Networking
{
    [RequireComponent(typeof(Canvas))]
    public sealed class ConnectionPanel : MonoBehaviour
    {
        private ArenaInput input;
        private DirectSession session;
        private RectTransform panel;
        private InputField address;
        private InputField port;
        private Text error;
        private Text action;
        private Button connect;
        private Button offline;
        private Font font;

        private void Awake()
        {
            input = FindFirstObjectByType<ArenaInput>();
            input.enabled = false;
            if (EventSystem.current == null)
                new GameObject("Events", typeof(EventSystem), typeof(InputSystemUIInputModule));

            GetComponent<Canvas>().renderMode = RenderMode.ScreenSpaceOverlay;
            gameObject.AddComponent<GraphicRaycaster>();
            font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            panel = Box("Conexão", transform, 0, 0, 510, 338);
            panel.gameObject.AddComponent<Image>().color = new Color(0.04f, 0.09f, 0.15f, 0.98f);
            Label(panel, "Partida em rede local", 0, 124, 440, 27);
            Label(panel, "IPv4 do servidor", -70, 76, 300, 17);
            Label(panel, "Porta UDP", 158, 76, 130, 17);
            address = Field("192.168.0.", -70, 300, 15);
            port = Field(ConnectionOptions.DefaultPort.ToString(), 158, 124, 5);
            port.contentType = InputField.ContentType.IntegerNumber;
            error = Label(panel, "", 0, -16, 460, 16);
            error.color = new Color(1f, 0.67f, 0.52f);
            connect = MakeButton(-62, new Color(0.04f, 0.46f, 0.49f));
            action = Label(connect.transform, "Conectar", 0, 0, 420, 20);
            connect.onClick.AddListener(Join);
            offline = MakeButton(-124, new Color(0.13f, 0.2f, 0.28f));
            Label(offline.transform, "Treinar sem rede", 0, 0, 420, 19);
            offline.onClick.AddListener(() =>
            {
                input.enabled = true;
                Destroy(gameObject);
            });
            Update();
        }

        private void Update()
        {
            Rect safe = Screen.safeArea;
            panel.position = safe.center;
            panel.localScale = Vector3.one * Mathf.Min(safe.width / 640f, safe.height / 380f);
        }

        private void Join()
        {
            try
            {
                var options = ConnectionOptions.Parse(new[] { "-mobaConnect", address.text, "-mobaPort", port.text }, false);
                connect.interactable = address.interactable = port.interactable = false;
                action.text = "Conectando…";
                error.text = string.Empty;
                offline.gameObject.SetActive(false);
                if (session == null)
                    session = DirectSession.StartNetwork(options, this);
                else
                    session.Connect(options);
            }
            catch (ArgumentException e)
            {
                error.text = e.Message;
            }
        }

        internal void SetConnected(bool connected, string message)
        {
            input.enabled = connected;
            gameObject.SetActive(!connected);
            if (connected)
                return;
            connect.interactable = address.interactable = port.interactable = true;
            action.text = "Reconectar";
            error.text = message;
        }

        private static RectTransform Box(string name, Transform parent, float x, float y, float width, float height)
        {
            var rect = new GameObject(name, typeof(RectTransform)).GetComponent<RectTransform>();
            rect.SetParent(parent, false);
            rect.sizeDelta = new Vector2(width, height);
            rect.anchoredPosition = new Vector2(x, y);
            return rect;
        }

        private Text Label(Transform parent, string value, float x, float y, float width, int size)
        {
            var text = Box("Texto", parent, x, y, width, size + 14).gameObject.AddComponent<Text>();
            text.font = font;
            text.fontSize = size;
            text.alignment = TextAnchor.MiddleCenter;
            text.raycastTarget = false;
            text.text = value;
            return text;
        }

        private InputField Field(string value, float x, float width, int limit)
        {
            var rect = Box("Campo", panel, x, 29, width, 52);
            var background = rect.gameObject.AddComponent<Image>();
            background.color = new Color(0.12f, 0.18f, 0.24f);
            var field = rect.gameObject.AddComponent<InputField>();
            field.targetGraphic = background;
            field.textComponent = Label(rect, "", 0, 0, width - 12, 21);
            field.characterLimit = limit;
            field.text = value;
            return field;
        }

        private Button MakeButton(float y, Color color)
        {
            var rect = Box("Botão", panel, 0, y, 440, 50);
            var background = rect.gameObject.AddComponent<Image>();
            background.color = color;
            var button = rect.gameObject.AddComponent<Button>();
            button.targetGraphic = background;
            return button;
        }
    }
}
