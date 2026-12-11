using NntMoba.Client;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UI;

namespace NntMoba.PlayMode.Tests
{
    public class PointerTests
    {
        [TestCase(false, false)]
        [TestCase(true, false)]
        [TestCase(false, true)]
        [TestCase(true, true)]
        public void OnlyUnobstructedPressesReachTheFloor(bool touch, bool overUI)
        {
            var root = new GameObject("Pointer test");
            InputDevice device = touch ? InputSystem.AddDevice<Touchscreen>() : InputSystem.AddDevice<Mouse>();
            try
            {
                var camera = root.AddComponent<Camera>();
                root.AddComponent<ArenaCamera>();
                var input = root.AddComponent<ArenaInput>();
                if (overUI)
                    AddOverlay(root);

                Vector2 position = camera.WorldToScreenPoint(new Vector3(1, 0, -1));
                if (touch)
                {
                    InputSystem.QueueStateEvent(device, new TouchState
                    {
                        touchId = 1,
                        phase = UnityEngine.InputSystem.TouchPhase.Began,
                        position = position
                    });
                }
                else
                {
                    var state = new MouseState { position = position };
                    InputSystem.QueueStateEvent(device, state.WithButton(MouseButton.Left));
                    // The pointer moves to an uncovered pixel before the next Update.
                    state.position = camera.WorldToScreenPoint(new Vector3(-1, 0, -1));
                    InputSystem.QueueStateEvent(device, state.WithButton(MouseButton.Left));
                }

                InputSystem.Update();
                Assert.That(input.TryReadDestination(out var point), Is.EqualTo(!overUI));
                if (!overUI)
                {
                    Assert.That(point.X, Is.EqualTo(1f).Within(0.001f));
                    Assert.That(point.Z, Is.EqualTo(-1f).Within(0.001f));
                }
            }
            finally
            {
                InputSystem.RemoveDevice(device);
                UnityEngine.Object.DestroyImmediate(root);
            }
        }

        private static void AddOverlay(GameObject root)
        {
            if (EventSystem.current == null)
                root.AddComponent<EventSystem>();
            var panel = new GameObject("Overlay", typeof(Canvas), typeof(GraphicRaycaster));
            panel.transform.SetParent(root.transform, false);
            panel.GetComponent<Canvas>().renderMode = RenderMode.ScreenSpaceOverlay;
            var image = new GameObject("Blocker", typeof(Image)).GetComponent<Image>();
            image.transform.SetParent(panel.transform, false);
            image.rectTransform.anchorMin = new Vector2(0.5f, 0);
            image.rectTransform.anchorMax = Vector2.one;
            image.rectTransform.sizeDelta = Vector2.zero;
            image.rectTransform.anchoredPosition = Vector2.zero;
            Canvas.ForceUpdateCanvases();
        }
    }
}
