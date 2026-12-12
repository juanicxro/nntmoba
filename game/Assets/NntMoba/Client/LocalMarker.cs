using NntMoba.Simulation;
using UnityEngine;

namespace NntMoba.Client
{
    public sealed class LocalMarker : MonoBehaviour
    {
        [SerializeField] private ArenaInput input = null;
        private readonly MarkerState marker = new MarkerState(new ArenaPoint(-Arena.SpawnOffset, 0));

        private void Awake()
        {
            float diameter = 2 * Arena.MarkerRadius;
            transform.localScale = new Vector3(diameter, 0.7f, diameter);
        }

        private void Update()
        {
            if (input.TryReadDestination(out var point))
                marker.TrySetDestination(point.X, point.Z);

            marker.Step(Time.deltaTime);
            transform.position = ArenaProjection.ToWorld(marker.Position, 0.35f);
        }
    }
}
