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
        private Vector2? pendingPress;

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
            pendingPress = IsOverUI(position) ? null : position;
        }

        public bool TryReadDestination(out ArenaPoint destination)
        {
            destination = default;
            if (!isActiveAndEnabled || !pendingPress.HasValue)
                return false;

            Vector2 position = pendingPress.Value;
            pendingPress = null;
            return TryProject(view.ScreenPointToRay(position), out destination);
        }

        public static bool TryProject(Ray ray, out ArenaPoint destination)
        {
            destination = default;
            var ground = new Plane(Vector3.up, Vector3.zero);
            if (!ground.Raycast(ray, out float distance))
                return false;

            Vector3 point = ray.GetPoint(distance);
            if (!Arena.IsWalkable(point.x, point.z) ||
                Physics.Raycast(ray, distance, ArenaFloor.ObstacleMask, QueryTriggerInteraction.Ignore))
                return false;

            destination = ArenaProjection.FromWorld(point);
            return true;
        }

        private bool IsOverUI(Vector2 position)
        {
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
