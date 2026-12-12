using NntMoba.Simulation;
using UnityEngine;

namespace NntMoba.Client
{
    public sealed class ArenaFloor : MonoBehaviour
    {
        public const string ObstacleLayer = "MapObstacle";
        public static int ObstacleMask => 1 << LayerMask.NameToLayer(ObstacleLayer);

        [SerializeField] private Mesh cylinder = null;

        private void Awake()
        {
            transform.localScale = new Vector3(2 * Arena.HalfWidth, 0.4f, 2 * Arena.HalfDepth);
            // Keep world units under the scaled floor so rotated lane segments stay rectangular.
            var root = new GameObject("Greybox").transform;
            root.SetParent(transform, true);
#if UNITY_SERVER && !UNITY_EDITOR
            new ArenaGreybox(root, null, null, null).Build();
#else
            var renderer = GetComponent<MeshRenderer>();
            var properties = new MaterialPropertyBlock();
            properties.SetFloat("_GridSize", 4 * Arena.Scale);
            renderer.SetPropertyBlock(properties);
            new ArenaGreybox(root, renderer.sharedMaterial, GetComponent<MeshFilter>().sharedMesh, cylinder).Build();
#endif
        }
    }
}
