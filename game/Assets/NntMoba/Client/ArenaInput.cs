using System.Collections.Generic;
using NntMoba.Simulation;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace NntMoba.Client
{
    // Only the binding layer knows about physical mouse buttons and keys.
    internal enum Command
    {
        Q = (int)Skill.Q, W = (int)Skill.W, E = (int)Skill.E, R = (int)Skill.R,
        AttackMove, Order, Confirm, Stop, Menu
    }

    internal readonly struct CommandEvent
    {
        public readonly Command Button;
        public readonly bool Released;
        public readonly Vector2 Pixel;
        public readonly Ray? Ray;

        public CommandEvent(Command button, bool released, Vector2 pixel, Ray? ray)
        {
            Button = button;
            Released = released;
            Pixel = pixel;
            Ray = ray;
        }
    }

    [RequireComponent(typeof(Camera))]
    public sealed class ArenaInput : MonoBehaviour
    {
        private readonly List<RaycastResult> hits = new List<RaycastResult>();
        private Camera view;
        private InputActionMap commands;
        private Ray? pendingPress;
        internal System.Func<Vector2, bool> OverTrainingHud { get; set; }
        internal event System.Action<CommandEvent> CommandReceived;
        internal event System.Action InputReset;
        internal bool MenuOpen { get; set; }

        private void Awake()
        {
            view = GetComponent<Camera>();
            commands = new InputActionMap("Arena");
            Bind(Command.Order, "<Mouse>/rightButton").AddBinding("<Touchscreen>/primaryTouch/press");
            Bind(Command.Confirm, "<Mouse>/leftButton");
            Bind(Command.AttackMove, "<Keyboard>/a");
            Bind(Command.Stop, "<Keyboard>/s");
            Bind(Command.Menu, "<Keyboard>/escape");
            Bind(Command.Q, "<Keyboard>/q", true);
            Bind(Command.W, "<Keyboard>/w", true);
            Bind(Command.E, "<Keyboard>/e", true);
            Bind(Command.R, "<Keyboard>/r", true);
        }

        private InputAction Bind(Command button, string path, bool trackRelease = false)
        {
            var action = commands.AddAction(button.ToString(), InputActionType.Button, path);
            action.performed += context => Capture(button, context, false);
            if (trackRelease) action.canceled += context => Capture(button, context, true);
            return action;
        }

        private void OnEnable()
        {
            commands.Enable();
            InputSystem.onDeviceChange += DeviceChanged;
        }

        private void OnDisable()
        {
            InputSystem.onDeviceChange -= DeviceChanged;
            commands.Disable();
            ClearInput();
        }

        private void OnDestroy() => commands.Dispose();

        private void OnApplicationFocus(bool focused)
        {
            if (!focused) ClearInput();
        }

        private void DeviceChanged(InputDevice device, InputDeviceChange change)
        {
            if ((device is Keyboard || device is Mouse) &&
                (change == InputDeviceChange.Disconnected || change == InputDeviceChange.Removed ||
                 change == InputDeviceChange.SoftReset || change == InputDeviceChange.HardReset))
                ClearInput();
        }

        private void ClearInput()
        {
            pendingPress = null;
            InputReset?.Invoke();
        }

        private void Capture(Command button, InputAction.CallbackContext context, bool released)
        {
            if (CommandReceived == null && (button != Command.Order || released)) return;
            var device = context.control?.device;
            // Disable and device removal can synthesize cancellations. Never
            // read a disconnected pointer or treat its cancellation as a cast.
            if (device == null || !device.added)
            {
                ClearInput();
                return;
            }
            var mouse = device as Mouse ?? Mouse.current;
            Vector2 pixel = device is Touchscreen screen
                ? screen.primaryTouch.startPosition.ReadValue()
                : mouse != null && mouse.added ? mouse.position.ReadValue() : Vector2.negativeInfinity;
            // Freeze the ray before another pointer event or the next LateUpdate.
            // Even a click over UI can cancel a hold, but it cannot cast or walk.
            var ray = WorldRay(pixel);
            if (CommandReceived != null) CommandReceived(new CommandEvent(button, released, pixel, ray));
            else pendingPress = ray;
        }

        public bool TryReadDestination(out ArenaPoint destination)
        {
            destination = default;
            var ray = pendingPress;
            pendingPress = null;
            return isActiveAndEnabled && ray.HasValue && TryProject(ray.Value, out destination);
        }

        private Ray? WorldRay(Vector2 pixel)
        {
            if (!isActiveAndEnabled || MenuOpen || !view.pixelRect.Contains(pixel) || IsOverUI(pixel))
                return null;
            return view.ScreenPointToRay(pixel);
        }

        internal Vector2 Cursor => Mouse.current != null ? Mouse.current.position.ReadValue() : Vector2.negativeInfinity;
        internal Ray? CursorRay => WorldRay(Cursor);
        internal bool HoldingOrder => Mouse.current != null && Mouse.current.rightButton.isPressed;

        internal struct CameraControls
        {
            public bool ToggleOverview, ToggleFollow, Center;
            public float ZoomStep, PitchStep;
            public Vector2 Pointer, DragPixels, PanDirection;
        }

        internal CameraControls ReadCamera()
        {
            var controls = new CameraControls();
            if (MenuOpen) return controls;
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
