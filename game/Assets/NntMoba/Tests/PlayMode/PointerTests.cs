using System.Collections;
using NntMoba.Client;
using NntMoba.Simulation;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
using UnityEngine.UI;

namespace NntMoba.PlayMode.Tests
{
    public class PointerTests
    {
#if UNITY_EDITOR
        private InputSettings original;
        private InputSettings settings;

        [SetUp]
        public void RouteEventsToUnfocusedBatchPlayer()
        {
            original = InputSystem.settings;
            settings = Object.Instantiate(original);
            settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            settings.editorInputBehaviorInPlayMode =
                InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
            InputSystem.settings = settings;
        }

        [TearDown]
        public void RestoreRouting()
        {
            InputSystem.settings = original;
            Object.DestroyImmediate(settings);
        }
#endif

        [UnityTest]
        public IEnumerator SceneMarkerFollowsMouseThenTouch()
        {
            const string scene = "Assets/Scenes/SampleScene.unity";
            yield return SceneManager.LoadSceneAsync(scene, LoadSceneMode.Additive);
            var mouse = InputSystem.AddDevice<Mouse>();
            var touch = InputSystem.AddDevice<Touchscreen>();
            try
            {
                var marker = Object.FindFirstObjectByType<LocalMarker>();
                Assert.That(marker, Is.Not.Null);
                var camera = Camera.main;
                float start = -Arena.SpawnOffset;
                Vector2 click = camera.WorldToScreenPoint(new Vector3(start + 1, 0, 1));
                InputSystem.QueueStateEvent(mouse, new MouseState { position = click }.WithButton(MouseButton.Left));
                yield return WaitForMarker(marker, start + 1, 1);
                InputSystem.QueueStateEvent(mouse, new MouseState { position = click });
                yield return null;
                InputSystem.QueueStateEvent(touch, new TouchState
                {
                    touchId = 1,
                    phase = UnityEngine.InputSystem.TouchPhase.Began,
                    position = camera.WorldToScreenPoint(new Vector3(start + 2, 0, 0))
                });
                yield return WaitForMarker(marker, start + 2, 0);
            }
            finally
            {
                InputSystem.RemoveDevice(mouse);
                InputSystem.RemoveDevice(touch);
                SceneManager.UnloadSceneAsync(scene);
            }
        }

        private static IEnumerator WaitForMarker(LocalMarker marker, float x, float z)
        {
            var target = new Vector3(x, 0.35f, z);
            float deadline = Time.realtimeSinceStartup + 5;
            while (Vector3.Distance(marker.transform.position, target) > 0.001f && Time.realtimeSinceStartup < deadline)
                yield return null;
            Assert.That(Vector3.Distance(marker.transform.position, target), Is.LessThanOrEqualTo(0.001f));
        }

        [UnityTest] public IEnumerator MouseReachesFloor() => CheckPress(false, false);
        [UnityTest] public IEnumerator TouchReachesFloor() => CheckPress(true, false);
        [UnityTest] public IEnumerator OverlayBlocksMouse() => CheckPress(false, true);
        [UnityTest] public IEnumerator OverlayBlocksTouch() => CheckPress(true, true);

        private static IEnumerator CheckPress(bool touch, bool overUI)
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
                // GraphicRaycaster ignores graphics until the canvas has been rendered.
                yield return null;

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
