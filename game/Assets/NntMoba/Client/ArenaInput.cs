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

        private void Awake()
        {
            view = GetComponent<Camera>();
        }

        public bool TryReadDestination(out ArenaPoint destination)
        {
            destination = default;
            if (!isActiveAndEnabled || !TryReadPress(out var position) || IsOverUI(position))
                return false;

            return TryProject(view.ScreenPointToRay(position), out destination);
        }

        public static bool TryProject(Ray ray, out ArenaPoint destination)
        {
            destination = default;
            var ground = new Plane(Vector3.up, Vector3.zero);
            if (!ground.Raycast(ray, out float distance))
                return false;

            Vector3 point = ray.GetPoint(distance);
            if (!Arena.Contains(point.x, point.z))
                return false;

            destination = ArenaProjection.FromWorld(point);
            return true;
        }

        private static bool TryReadPress(out Vector2 position)
        {
            var touch = Touchscreen.current?.primaryTouch;
            if (touch != null && touch.press.wasPressedThisFrame)
            {
                position = touch.startPosition.ReadValue();
                return true;
            }

            var mouse = Mouse.current;
            if (mouse != null && mouse.leftButton.wasPressedThisFrame)
            {
                position = mouse.position.ReadValue();
                return true;
            }

            position = default;
            return false;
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
