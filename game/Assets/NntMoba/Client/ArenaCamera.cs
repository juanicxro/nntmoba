using NntMoba.Simulation;
using UnityEngine;

namespace NntMoba.Client
{
    [RequireComponent(typeof(Camera), typeof(ArenaInput))]
    public sealed class ArenaCamera : MonoBehaviour
    {
        private static readonly int PlayerContact = Shader.PropertyToID("_ArenaPlayerContact");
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
            view.fieldOfView = ArenaFraming.Fov;
            // The camera never approaches the ground. A longer near distance
            // improves ScreenPointToRay precision at telephoto distances.
            view.nearClipPlane = ArenaFraming.MinZoom * Arena.Scale * .25f;
            view.farClipPlane = 4 * Arena.HalfDepth;
            focus = TargetPoint;
            SetSilhouette(true);
            Frame(default, 0);
        }

        private void OnDisable()
        {
            SetSilhouette(false);
            Shader.SetGlobalVector(PlayerContact, Vector4.zero);
        }

        private void SetSilhouette(bool visible)
        {
            if (target != null && target.TryGetComponent<LocalMarker>(out var marker))
                marker.ShowSilhouette(visible);
        }

        public void Follow(Transform player)
        {
            if (target == player)
                return;
            SetSilhouette(false);
            target = player;
            SetSilhouette(true);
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
            var player = TargetPoint;
            Shader.SetGlobalVector(PlayerContact, target != null && target.gameObject.activeInHierarchy
                ? new Vector4(player.x, player.y, 1 / Arena.MarkerRadius, 1) : Vector4.zero);
            bool snap = controls.Center || controls.ToggleOverview || controls.ToggleFollow;
            if (controls.ToggleOverview)
                overview = !overview;
            if (controls.Center)
                overview = false;
            if (overview)
            {
                view.orthographicSize = ArenaFraming.OverviewSize(view.aspect);
                Place(Vector2.zero, ArenaFraming.OverviewPitch, 2 * Arena.HalfDepth);
                return;
            }

            if (controls.ToggleFollow)
                locked = !locked;
            zoom = Mathf.Clamp(zoom + controls.ZoomStep, ArenaFraming.MinZoom, ArenaFraming.MaxZoom);
            pitch = Mathf.Clamp(pitch + controls.PitchStep * ArenaFraming.PitchStep,
                ArenaFraming.MinPitch, ArenaFraming.MaxPitch);

            if (locked || controls.Center)
            {
                var goal = ArenaFraming.ClampFocus(player, view.aspect, zoom, pitch);
                focus = snap ? goal : Vector2.Lerp(focus, goal, 1 - Mathf.Exp(-dt / ArenaFraming.FollowSmoothness));
            }
            else if (!controls.ToggleOverview && !controls.ToggleFollow)
            {
                if (controls.DragPixels != Vector2.zero)
                {
                    // A screen pixel spans more ground at the far edge of the frustum.
                    var previous = view.ScreenPointToRay(controls.Pointer - controls.DragPixels);
                    var current = view.ScreenPointToRay(controls.Pointer);
                    if (ArenaInput.TryGround(previous, out var a, out _) &&
                        ArenaInput.TryGround(current, out var b, out _))
                        focus += new Vector2(a.x - b.x, a.z - b.z);
                }
                var pan = new Vector3(controls.PanDirection.x, 0, controls.PanDirection.y);
                pan = Quaternion.Euler(0, ArenaFraming.Yaw, 0) * pan;
                focus += new Vector2(pan.x, pan.z) * (ArenaFraming.PanSpeed * dt);
            }

            focus = ArenaFraming.ClampFocus(focus, view.aspect, zoom, pitch);
            Place(focus, pitch, zoom * Arena.Scale);
        }

        private void Place(Vector2 center, float angle, float distance)
        {
            view.orthographic = overview;
            var rotation = Quaternion.Euler(angle, overview ? 0 : ArenaFraming.Yaw, 0);
            var offset = rotation * Vector3.back * distance;
            float height = overview ? 0 : ArenaGreybox.PlayerHeight * .5f;
            transform.SetPositionAndRotation(new Vector3(center.x, height, center.y) + offset, rotation);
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
            float angle = Mathf.Asin(-transform.forward.y) * Mathf.Rad2Deg;
            string value = overview ? "total" : zoom.ToString("0");
            GUI.Label(rect, $"{mode}     |     Zoom {value}     |     Pitch {angle:0}°", readout);
        }
#endif
    }
}
