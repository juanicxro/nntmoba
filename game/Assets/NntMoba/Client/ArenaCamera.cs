using NntMoba.Simulation;
using UnityEngine;

namespace NntMoba.Client
{
    [RequireComponent(typeof(Camera))]
    public sealed class ArenaCamera : MonoBehaviour
    {
        private Camera view;
        private float lastAspect;

        private void OnEnable()
        {
            view = GetComponent<Camera>();
            view.orthographic = true;
            transform.rotation = Quaternion.Euler(ArenaFraming.Pitch, 0, 0);
            float distance = 2 * Arena.HalfDepth;
            transform.position = -transform.forward * distance;
            view.farClipPlane = 2 * distance;
            lastAspect = 0;
            LateUpdate();
        }

        private void LateUpdate()
        {
            float aspect = view.aspect;
            if (aspect <= 0f || aspect == lastAspect)
                return;

            view.orthographicSize = ArenaFraming.SizeFor(aspect);
            lastAspect = aspect;
        }
    }
}
