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
        private Texture2D contact;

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
            contact = BakeContact();
            properties.SetTexture("_Contact", contact);
            renderer.SetPropertyBlock(properties);
#endif
            arena.Build();
        }

        // One bilinear sample per ground pixel instead of testing every block
        // in the shader. Only paint the small area around each fixed footprint.
        private static Texture2D BakeContact()
        {
            const float step = .25f * Arena.Scale;
            int width = Mathf.RoundToInt(2 * Arena.HalfWidth / step);
            int depth = Mathf.RoundToInt(2 * Arena.HalfDepth / step);
            var pixels = new byte[width * depth];
            void Paint(float x, float z, float a, float b, float radius)
            {
                const float margin = 4 * Arena.Scale;
                int left = Mathf.Max(0, Mathf.FloorToInt((x - a - margin + Arena.HalfWidth) / step));
                int right = Mathf.Min(width, Mathf.CeilToInt((x + a + margin + Arena.HalfWidth) / step));
                int bottom = Mathf.Max(0, Mathf.FloorToInt((z - b - margin + Arena.HalfDepth) / step));
                int top = Mathf.Min(depth, Mathf.CeilToInt((z + b + margin + Arena.HalfDepth) / step));
                for (int row = bottom; row < top; row++)
                for (int col = left; col < right; col++)
                {
                    float dx = Mathf.Abs((col + .5f) * step - Arena.HalfWidth - x);
                    float dz = Mathf.Abs((row + .5f) * step - Arena.HalfDepth - z);
                    var delta = new Vector2(Mathf.Max(0, dx - a + radius), Mathf.Max(0, dz - b + radius));
                    float d = Mathf.Max(0, delta.magnitude - radius) / Arena.Scale;
                    int index = row * width + col;
                    float falloff = .5f * (Mathf.Exp(-2.5f * d) + Mathf.Exp(-.68f * d));
                    pixels[index] = (byte)Mathf.Max(pixels[index], Mathf.RoundToInt(255 * falloff));
                }
            }
            foreach (var block in Arena.Blocks)
            {
                bool bank = block.Kind == BlockKind.Wall || block.Kind == BlockKind.Boundary;
                Paint(block.X, block.Z, block.Width / 2, block.Depth / 2, bank ? .7f * Arena.Scale : block.Width / 2);
            }
            foreach (var point in Arena.Resources)
                Paint(point.X, point.Z, Arena.ResourceRadius, Arena.ResourceRadius, Arena.ResourceRadius);
            Paint(Arena.Neutral.X, Arena.Neutral.Z, Arena.NeutralRadius, Arena.NeutralRadius, Arena.NeutralRadius);
            var result = new Texture2D(width, depth, TextureFormat.R8, false, true)
            {
                name = "Arena contact", wrapMode = TextureWrapMode.Clamp
            };
            result.SetPixelData(pixels, 0);
            result.Apply(false, true);
            return result;
        }

        private void OnDestroy()
        {
            arena?.Dispose();
            if (contact != null)
                Destroy(contact);
        }
    }
}
