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
    public abstract class SceneInputTests
    {
        protected const string ScenePath = "Assets/Scenes/SampleScene.unity";

        [UnityTearDown]
        public IEnumerator UnloadArena()
        {
            if (SceneManager.GetSceneByPath(ScenePath).isLoaded)
                yield return SceneManager.UnloadSceneAsync(ScenePath);
        }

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
    }

    public class PointerTests : SceneInputTests
    {
        [UnityTest]
        public IEnumerator SceneMarkerFollowsMouseThenTouch()
        {
            yield return SceneManager.LoadSceneAsync(ScenePath, LoadSceneMode.Additive);
            var mouse = InputSystem.AddDevice<Mouse>();
            var touch = InputSystem.AddDevice<Touchscreen>();
            try
            {
                var marker = Object.FindFirstObjectByType<LocalMarker>();
                Assert.That(marker, Is.Not.Null);
                var camera = Camera.main;
                float start = -Arena.SpawnOffset;
                Vector2 click = camera.WorldToScreenPoint(new Vector3(start + 1, 0, 1));
                InputSystem.QueueStateEvent(mouse, new MouseState { position = click }.WithButton(MouseButton.Right));
                InputSystem.QueueStateEvent(mouse, new MouseState { position = click });
                yield return WaitForMarker(marker, start + 1, 1);
                yield return null;
                InputSystem.QueueStateEvent(touch, new TouchState
                {
                    touchId = 1,
                    phase = UnityEngine.InputSystem.TouchPhase.Began,
                    position = camera.WorldToScreenPoint(new Vector3(start + 2, 0, 0))
                });
                // Project the simulated press before the next LateUpdate moves the camera.
                InputSystem.Update();
                yield return WaitForMarker(marker, start + 2, 0);
            }
            finally
            {
                InputSystem.RemoveDevice(mouse);
                InputSystem.RemoveDevice(touch);
            }
        }

        private static IEnumerator WaitForMarker(LocalMarker marker, float x, float z)
        {
            var target = new Vector3(x, 0.35f, z);
            float deadline = Time.realtimeSinceStartup + 5;
            while (Vector3.Distance(marker.transform.position, target) > 0.001f && Time.realtimeSinceStartup < deadline)
                yield return null;
            Assert.That(Vector3.Distance(marker.transform.position, target), Is.LessThanOrEqualTo(0.001f),
                $"Expected {target:F4}, reached {marker.transform.position:F4}");
        }

        [UnityTest]
        public IEnumerator CameraTracksThePlayerAndKeepsClicksAlignedAcrossModes()
        {
            yield return SceneManager.LoadSceneAsync(ScenePath, LoadSceneMode.Additive);
            var mouse = InputSystem.AddDevice<Mouse>();
            var keyboard = InputSystem.AddDevice<Keyboard>();
            try
            {
                var marker = Object.FindFirstObjectByType<LocalMarker>();
                var camera = Camera.main;
                var center = camera.pixelRect.center;
                var initial = Ground(camera, center);
                Assert.That(camera.orthographic, Is.False);
                float bodyCenter = marker.GetComponent<MeshRenderer>().bounds.extents.y;
                float Zoom() => (camera.transform.position.y - bodyCenter) /
                    (-camera.transform.forward.y * Arena.Scale);
                Assert.That(Zoom(), Is.EqualTo(ArenaFraming.Zoom).Within(.001f));
                AssertGroundClicks(camera);
                Assert.That(initial.x, Is.LessThan(-Arena.HalfWidth / 2));
                Assert.That(camera.transform.eulerAngles.x, Is.EqualTo(ArenaFraming.Pitch).Within(0.01f));
                AssertInsideArena(camera);

                var bracket = keyboard.FindKeyOnCurrentKeyboardLayout("[") ?? keyboard.leftBracketKey;
                InputSystem.QueueStateEvent(mouse, new MouseState { position = center, scroll = Vector2.up * 120 });
                yield return Tap(keyboard, bracket.keyCode);
                Assert.That(camera.transform.eulerAngles.x, Is.EqualTo(ArenaFraming.MinPitch).Within(0.01f));
                float adjusted = Zoom();
                Assert.That(adjusted, Is.EqualTo(ArenaFraming.Zoom - 1).Within(.001f));
                AssertGroundClicks(camera);

                // Click through the inclined camera, then follow the actual moving marker.
                var goal = new Vector3(-Arena.SpawnOffset + 2, 0, 3);
                var pixel = (Vector2)camera.WorldToScreenPoint(goal);
                InputSystem.QueueStateEvent(mouse, new MouseState { position = pixel }.WithButton(MouseButton.Right));
                InputSystem.QueueStateEvent(mouse, new MouseState { position = pixel });
                InputSystem.Update();
                yield return WaitForMarker(marker, goal.x, goal.z);
                Assert.That(Ground(camera, center).z, Is.GreaterThan(initial.z + 1));
                InputSystem.QueueStateEvent(mouse, new MouseState { position = center });
                yield return Tap(keyboard, Key.Y);

                var before = Ground(camera, center);
                var delta = new Vector2(-80, 25);
                InputSystem.QueueStateEvent(mouse, new MouseState { position = center }.WithButton(MouseButton.Middle));
                yield return null;
                InputSystem.QueueStateEvent(mouse, new MouseState { position = center + delta, delta = delta }.WithButton(MouseButton.Middle));
                yield return null;
                InputSystem.QueueStateEvent(mouse, new MouseState { position = center });
                yield return null;
                var free = Ground(camera, center);
                Assert.That(Vector3.Distance(Ground(camera, center + delta), before), Is.LessThan(0.002f));
                Assert.That(free.x, Is.GreaterThan(before.x));
                AssertInsideArena(camera);

                yield return Tap(keyboard, Key.F2);
                Assert.That(camera.orthographic, Is.True);
                Assert.That(Mathf.Abs(Mathf.DeltaAngle(camera.transform.eulerAngles.y, 0)), Is.LessThan(.01f));
                Assert.That(camera.orthographicSize * camera.aspect, Is.GreaterThan(Arena.HalfWidth));
                yield return Tap(keyboard, Key.F2);
                Assert.That(camera.orthographic, Is.False);
                Assert.That(camera.transform.eulerAngles.y, Is.EqualTo(ArenaFraming.Yaw).Within(.01f));
                Assert.That(Zoom(), Is.EqualTo(adjusted).Within(.001f));
                Assert.That(Vector3.Distance(Ground(camera, center), free), Is.LessThan(0.002f));
                yield return Tap(keyboard, Key.Space);
                var torso = goal + Vector3.up * bodyCenter;
                Assert.That(camera.WorldToViewportPoint(torso).y, Is.EqualTo(.5f).Within(.001f));
                Assert.That(Ground(camera, center).x, Is.LessThan(free.x));
                AssertInsideArena(camera);
                yield return Tap(keyboard, Key.Y);
                var higher = keyboard.FindKeyOnCurrentKeyboardLayout("]") ?? keyboard.rightBracketKey;
                yield return Tap(keyboard, higher.keyCode);
                Assert.That(camera.transform.eulerAngles.x, Is.EqualTo(ArenaFraming.Pitch).Within(0.01f));
                for (float expected = ArenaFraming.Pitch + 1; expected <= ArenaFraming.MaxPitch; expected++)
                {
                    yield return Tap(keyboard, higher.keyCode);
                    Assert.That(camera.transform.eulerAngles.x, Is.EqualTo(expected).Within(.01f));
                    AssertGroundClicks(camera);
                }
            }
            finally
            {
                InputSystem.RemoveDevice(mouse);
                InputSystem.RemoveDevice(keyboard);
            }
        }

        private static void AssertGroundClicks(Camera camera)
        {
            // Sample both sides of the spawn, at different distances from the eye.
            foreach (float dx in new[] { -1f, 2f, 5f })
            foreach (float z in new[] { -7f, 0f, 8f })
            {
                var world = new Vector3(-Arena.SpawnOffset + dx * Arena.Scale, 0, z * Arena.Scale);
                var pixel = camera.WorldToScreenPoint(world);
                Assert.That(camera.pixelRect.Contains(pixel), Is.True);
                Assert.That(ArenaInput.TryProject(camera.ScreenPointToRay(pixel), out var hit), Is.True);
                Assert.That(Vector3.Distance(ArenaProjection.ToWorld(hit, 0), world), Is.LessThan(.001f));
            }
            var outside = new Vector3(-Arena.HalfWidth - Arena.BorderWidth, 0, 0);
            var offMap = camera.WorldToScreenPoint(outside);
            Assert.That(ArenaInput.TryProject(camera.ScreenPointToRay(offMap), out _), Is.False);
        }

        private static IEnumerator Tap(Keyboard keyboard, Key key)
        {
            InputSystem.QueueStateEvent(keyboard, new KeyboardState(key));
            yield return null;
            InputSystem.QueueStateEvent(keyboard, new KeyboardState());
            yield return null;
        }

        private static Vector3 Ground(Camera camera, Vector2 pixel)
        {
            var ray = camera.ScreenPointToRay(pixel);
            Assert.That(new Plane(Vector3.up, 0).Raycast(ray, out float distance), Is.True);
            return ray.GetPoint(distance);
        }

        private static void AssertInsideArena(Camera camera)
        {
            var p = Ground(camera, camera.pixelRect.center);
            Assert.That(Mathf.Abs(p.x), Is.LessThan(Arena.HalfWidth));
            Assert.That(Mathf.Abs(p.z), Is.LessThan(Arena.HalfDepth));
        }

        [UnityTest] public IEnumerator MouseReachesFloor() => CheckPress(false, false);
        [UnityTest] public IEnumerator TouchReachesFloor() => CheckPress(true, false);
        [UnityTest] public IEnumerator OverlayBlocksMouse() => CheckPress(false, true);
        [UnityTest] public IEnumerator OverlayBlocksTouch() => CheckPress(true, true);
        [UnityTest] public IEnumerator CameraReadoutBlocksMouse() => CheckPress(false, false, true);
        [UnityTest] public IEnumerator CameraReadoutBlocksTouch() => CheckPress(true, false, true);

        private static IEnumerator CheckPress(bool touch, bool overUI, bool overReadout = false)
        {
            var root = new GameObject("Pointer test");
            InputDevice device = touch ? InputSystem.AddDevice<Touchscreen>() : InputSystem.AddDevice<Mouse>();
            try
            {
                var camera = root.AddComponent<Camera>();
                var input = root.AddComponent<ArenaInput>();
                root.AddComponent<ArenaCamera>();
                if (overUI)
                    AddOverlay(root);
                // GraphicRaycaster ignores graphics until the canvas has been rendered.
                yield return null;

                Vector2 position = camera.WorldToScreenPoint(new Vector3(1, 0, -1));
                if (overReadout)
                {
                    position = new Vector2(Screen.width - 150, Screen.height - 29);
                    // Put open ground under the label to isolate UI blocking from wall rejection.
                    camera.transform.position -= Ground(camera, position);
                    Assert.That(ArenaInput.TryProject(camera.ScreenPointToRay(position), out _), Is.True);
                }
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
                    InputSystem.QueueStateEvent(device, state.WithButton(MouseButton.Right));
                    // The pointer moves to an uncovered pixel before the next Update.
                    state.position = camera.WorldToScreenPoint(new Vector3(-1, 0, -1));
                    InputSystem.QueueStateEvent(device, state.WithButton(MouseButton.Right));
                }

                InputSystem.Update();
                bool shouldMove = !overUI && !overReadout;
                Assert.That(input.TryReadDestination(out var point), Is.EqualTo(shouldMove));
                if (shouldMove)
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
