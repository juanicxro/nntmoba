using NntMoba.Simulation;
using UnityEngine;

namespace NntMoba.Client
{
    public sealed class ArenaFloor : MonoBehaviour
    {
        public const string ObstacleLayer = "MapObstacle";
        public static int ObstacleMask => 1 << LayerMask.NameToLayer(ObstacleLayer);

        [SerializeField] private Material glow;
        private ArenaGreybox arena;

        private void Awake()
        {
            transform.localScale = new Vector3(2 * Arena.HalfWidth, 0.4f, 2 * Arena.HalfDepth);
            // Keep world units under the scaled floor, including the original collider footprints.
            var root = new GameObject("Greybox").transform;
            root.SetParent(transform, true);
#if UNITY_SERVER && !UNITY_EDITOR
            arena = new ArenaGreybox(root, null, null, null);
#else
            var renderer = GetComponent<MeshRenderer>();
            arena = new ArenaGreybox(root, renderer.sharedMaterial, glow, GetComponent<MeshFilter>().sharedMesh);
            var properties = new MaterialPropertyBlock();
            properties.SetFloat("_Ground", 1);
            properties.SetVector("_MapExtents", new Vector4(Arena.HalfWidth, Arena.HalfDepth, 0, 0));
            properties.SetFloat("_LaneRadius", Arena.LaneWidth * 0.5f);
            properties.SetFloat("_WorldScale", Arena.Scale);
            properties.SetInt("_SegmentCount", arena.LaneSegments.Length);
            properties.SetVectorArray("_Segments", arena.LaneSegments);
            renderer.SetPropertyBlock(properties);
#endif
            arena.Build();
        }

        private void OnDestroy() => arena?.Dispose();
    }
}
