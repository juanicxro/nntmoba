using System.Collections.Generic;
using NntMoba.Simulation;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace NntMoba.Client
{
    [RequireComponent(typeof(Camera))]
    public sealed class ArenaInput : MonoBehaviour
    {
        private readonly List<RaycastResult> hits = new List<RaycastResult>();
        private Camera view;
        private InputAction press;
        private Ray? pendingPress;
        internal System.Func<Vector2, bool> OverTrainingHud { get; set; }

        private void Awake()
        {
            view = GetComponent<Camera>();
            press = new InputAction("Destination", InputActionType.Button);
            press.AddBinding("<Mouse>/leftButton");
            press.AddBinding("<Touchscreen>/primaryTouch/press");
            press.performed += CapturePress;
        }

        private void OnEnable() => press.Enable();

        private void OnDisable()
        {
            press.Disable();
            pendingPress = null;
        }

        private void OnDestroy() => press.Dispose();

        private void CapturePress(InputAction.CallbackContext context)
        {
            Vector2 position = context.control.device is Touchscreen screen
                ? screen.primaryTouch.startPosition.ReadValue()
                : ((Mouse)context.control.device).position.ReadValue();
            // Use the camera that displayed the clicked frame, before LateUpdate pans or zooms.
            pendingPress = IsOverUI(position) ? null : view.ScreenPointToRay(position);
        }

        public bool TryReadDestination(out ArenaPoint destination)
        {
            destination = default;
            return TryReadPress(out var ray) && TryProject(ray, out destination);
        }

        internal bool TryReadPress(out Ray ray)
        {
            ray = default;
            if (!isActiveAndEnabled || !pendingPress.HasValue)
                return false;

            ray = pendingPress.Value;
            pendingPress = null;
            return true;
        }

        // A cast may point at a wall, even when walking to that pixel is invalid.
        internal bool TryAim(out ArenaPoint point, out Vector2 pixel)
        {
            point = default;
            pixel = default;
            if (!isActiveAndEnabled || Mouse.current == null) return false;
            pixel = Mouse.current.position.ReadValue();
            if (!view.pixelRect.Contains(pixel) || IsOverUI(pixel) ||
                !TryGround(view.ScreenPointToRay(pixel), out var world, out _)) return false;
            point = ArenaProjection.FromWorld(world);
            return true;
        }

        internal struct CameraControls
        {
            public bool ToggleOverview, ToggleFollow, Center;
            public float ZoomStep, PitchStep;
            public Vector2 Pointer, DragPixels, PanDirection;
        }

        internal CameraControls ReadCamera()
        {
            var controls = new CameraControls();
            var keyboard = Keyboard.current;
            if (keyboard != null)
            {
                controls.ToggleOverview = keyboard.f2Key.wasPressedThisFrame;
                controls.ToggleFollow = keyboard.yKey.wasPressedThisFrame;
                controls.Center = keyboard.spaceKey.isPressed || keyboard.spaceKey.wasPressedThisFrame;
                if (keyboard.wasUpdatedThisFrame)
                {
                    // The bracket keys occupy different physical positions on US and ABNT2 keyboards.
                    var lower = keyboard.FindKeyOnCurrentKeyboardLayout("[") ?? keyboard.leftBracketKey;
                    var higher = keyboard.FindKeyOnCurrentKeyboardLayout("]") ?? keyboard.rightBracketKey;
                    if (lower.wasPressedThisFrame) controls.PitchStep--;
                    if (higher.wasPressedThisFrame) controls.PitchStep++;
                }
            }

            var mouse = Mouse.current;
            if (mouse == null)
                return controls;

            var pixel = mouse.position.ReadValue();
            var rect = view.pixelRect;
            if (!rect.Contains(pixel))
                return controls;

            controls.Pointer = pixel;
            float wheel = mouse.scroll.ReadValue().y;
            if (wheel != 0)
                controls.ZoomStep = -Mathf.Sign(wheel);

            if (mouse.middleButton.isPressed)
            {
                if (!mouse.middleButton.wasPressedThisFrame)
                    controls.DragPixels = mouse.delta.ReadValue();
            }
            else if (Application.isFocused)
            {
                const float edge = ArenaFraming.EdgePixels;
                controls.PanDirection = new Vector2(
                    pixel.x < rect.xMin + edge ? -1 : pixel.x >= rect.xMax - edge ? 1 : 0,
                    pixel.y < rect.yMin + edge ? -1 : pixel.y >= rect.yMax - edge ? 1 : 0).normalized;
            }
            return controls;
        }

        internal static bool TryGround(Ray ray, out Vector3 point, out float distance)
        {
            bool hit = new Plane(Vector3.up, 0).Raycast(ray, out distance);
            point = ray.GetPoint(distance);
            return hit;
        }

        public static bool TryProject(Ray ray, out ArenaPoint destination)
        {
            destination = default;
            if (!TryGround(ray, out var point, out var distance))
                return false;

            if (!Arena.IsWalkable(point.x, point.z) ||
                Physics.Raycast(ray, distance, ArenaFloor.ObstacleMask, QueryTriggerInteraction.Ignore))
                return false;

            destination = ArenaProjection.FromWorld(point);
            return true;
        }

        private bool IsOverUI(Vector2 position)
        {
            if (OverTrainingHud?.Invoke(position) == true) return true;
            if (TryGetComponent<ArenaCamera>(out var camera) && camera.OverReadout(position))
                return true;

            var events = EventSystem.current;
            if (events == null)
                return false;

            // Query this press directly, independent of the EventSystem update order.
            events.RaycastAll(new PointerEventData(events) { position = position }, hits);
            foreach (var hit in hits)
                if (hit.module is GraphicRaycaster)
                    return true;
            return false;
        }
    }
}
