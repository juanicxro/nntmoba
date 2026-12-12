using NntMoba.Simulation;
using UnityEngine;

namespace NntMoba.Client
{
    [RequireComponent(typeof(Camera), typeof(ArenaInput))]
    public sealed class ArenaCamera : MonoBehaviour
    {
        [SerializeField] private Transform target;
        private Camera view;
        private ArenaInput input;
        private Vector2 focus;
        private float zoom = ArenaFraming.Zoom;
        private float pitch = ArenaFraming.Pitch;
        private bool locked = true;
        private bool overview;
        private GUIStyle readout;
        private static Rect ReadoutRect => new Rect(Screen.width - 286, 14, 272, 30);

        internal bool OverReadout(Vector2 pixel) =>
            isActiveAndEnabled && ReadoutRect.Contains(new Vector2(pixel.x, Screen.height - pixel.y));

        private Vector2 TargetPoint => target != null ? new Vector2(target.position.x, target.position.z) : focus;

        private void OnEnable()
        {
            view = GetComponent<Camera>();
            input = GetComponent<ArenaInput>();
            view.orthographic = true;
            view.farClipPlane = 4 * Arena.HalfDepth;
            focus = TargetPoint;
            Frame(default, 0);
        }

        public void Follow(Transform player)
        {
            if (target == player)
                return;
            target = player;
            if (locked)
                focus = TargetPoint;
        }

        private void LateUpdate()
        {
            if (view.aspect > 0 && view.pixelHeight > 0)
                Frame(input.isActiveAndEnabled ? input.ReadCamera() : default, Time.unscaledDeltaTime);
        }

        private void Frame(ArenaInput.CameraControls controls, float dt)
        {
            bool snap = controls.Center || controls.ToggleOverview || controls.ToggleFollow;
            if (controls.ToggleOverview)
                overview = !overview;
            if (controls.Center)
                overview = false;
            if (overview)
            {
                Place(Vector2.zero, ArenaFraming.OverviewPitch, ArenaFraming.OverviewSize(view.aspect));
                return;
            }

            if (controls.ToggleFollow)
                locked = !locked;
            zoom = Mathf.Clamp(zoom + controls.ZoomStep, ArenaFraming.MinZoom, ArenaFraming.MaxZoom);
            pitch = Mathf.Clamp(pitch + controls.PitchStep * ArenaFraming.PitchStep,
                ArenaFraming.MinPitch, ArenaFraming.MaxPitch);

            float size = ArenaFraming.PlaySize(view.aspect, zoom, pitch);
            if (locked || controls.Center)
            {
                var goal = ArenaFraming.ClampFocus(TargetPoint, view.aspect, size, pitch);
                focus = snap ? goal : Vector2.Lerp(focus, goal, 1 - Mathf.Exp(-dt / ArenaFraming.FollowSmoothness));
            }
            else if (!controls.ToggleOverview && !controls.ToggleFollow)
            {
                // Drag the ground with the mouse. The inclined view foreshortens the Z axis.
                Vector2 drag = controls.DragPixels * (2 * size / view.pixelHeight);
                drag.y /= Mathf.Sin(pitch * Mathf.Deg2Rad);
                focus += controls.PanDirection * (ArenaFraming.PanSpeed * dt) - drag;
            }

            focus = ArenaFraming.ClampFocus(focus, view.aspect, size, pitch);
            Place(focus, pitch, size);
        }

        private void Place(Vector2 center, float angle, float size)
        {
            view.orthographicSize = size;
            var rotation = Quaternion.Euler(angle, 0, 0);
            var offset = rotation * Vector3.back * (2 * Arena.HalfDepth);
            transform.SetPositionAndRotation(new Vector3(center.x, 0, center.y) + offset, rotation);
        }

#if !UNITY_SERVER
        private void OnGUI()
        {
            if (Event.current.type != EventType.Repaint)
                return;

            readout ??= new GUIStyle(GUI.skin.label)
            {
                alignment = TextAnchor.MiddleCenter,
                fontSize = 14,
                normal = { textColor = Color.white }
            };
            var rect = ReadoutRect;
            GUI.DrawTexture(rect, Texture2D.whiteTexture, ScaleMode.StretchToFill, true, 0,
                new Color(0.04f, 0.06f, 0.1f, 0.86f), 0, 5);
            string mode = overview ? "Panorama" : locked ? "Travada" : "Livre";
            float angle = overview ? ArenaFraming.OverviewPitch : pitch;
            string value = overview ? "total" : zoom.ToString("0");
            GUI.Label(rect, $"{mode}     |     Zoom {value}     |     Pitch {angle:0}°", readout);
        }
#endif
    }
}
