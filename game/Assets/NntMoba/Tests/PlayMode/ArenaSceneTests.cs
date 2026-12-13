using System.Collections;
using System.Linq;
using NntMoba.Client;
using NntMoba.Simulation;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace NntMoba.PlayMode.Tests
{
    public sealed class ArenaSceneTests : SceneInputTests
    {
        [UnityTest]
        public IEnumerator SceneryPreservesEverySolidAndCastsShadows()
        {
            yield return SceneManager.LoadSceneAsync(ScenePath, LoadSceneMode.Additive);
            var floor = Object.FindFirstObjectByType<ArenaFloor>();
            var marker = Object.FindFirstObjectByType<LocalMarker>();
            var sun = Object.FindObjectsByType<Light>(FindObjectsSortMode.None)
                .Single(l => l.gameObject.scene == floor.gameObject.scene && l.type == LightType.Directional);
            Assert.That(sun.shadows, Is.EqualTo(LightShadows.Soft));
            float sunAngle = Mathf.Asin(-sun.transform.forward.y) * Mathf.Rad2Deg;
            Assert.That(sunAngle, Is.InRange(65f, 72f));
            Assert.That(sun.transform.forward.x, Is.Positive);
            Assert.That(sun.transform.forward.z, Is.Negative);
            Assert.That(floor.GetComponent<MeshRenderer>().receiveShadows, Is.True);
            Assert.That(marker.GetComponent<MeshRenderer>().shadowCastingMode, Is.EqualTo(ShadowCastingMode.Off));
            var points = CharacterVertices(marker);
            var body = new Bounds(points[0], Vector3.zero);
            foreach (var point in points) body.Encapsulate(point);
            Assert.That(body.min.y, Is.EqualTo(0).Within(.001f));
            // The four-unit fighter bends both knees in guard.
            Assert.That(body.size.y / Arena.Scale, Is.InRange(3.74f, 3.83f));
            Assert.That(body.size.x / body.size.y, Is.InRange(.5f, .8f));

            Physics.SyncTransforms();
            var colliders = floor.GetComponentsInChildren<Collider>(true);
            Assert.That(colliders.Length, Is.EqualTo(Arena.Blocks.Count));
            for (int i = 0; i < colliders.Length; i++)
            {
                var block = Arena.Blocks[i];
                var solid = colliders[i];
                Assert.That(solid, Is.TypeOf<BoxCollider>());
                Assert.That(solid.isTrigger, Is.False);
                Assert.That(solid.gameObject.layer, Is.EqualTo(LayerMask.NameToLayer(ArenaFloor.ObstacleLayer)));
                Vector3 center = new Vector3(block.X, block.Height * .5f, block.Z);
                Vector3 size = new Vector3(block.Width, block.Height, block.Depth);
                Assert.That(Vector3.Distance(solid.bounds.center, center), Is.LessThan(.001f));
                Assert.That(Vector3.Distance(solid.bounds.size, size), Is.LessThan(.001f));
                var renderer = solid.GetComponent<MeshRenderer>();
                Assert.That(renderer.shadowCastingMode, Is.EqualTo(ShadowCastingMode.On));
                Assert.That(renderer.receiveShadows, Is.True);
                Assert.That(renderer.bounds.size.y, Is.GreaterThan(.85f * block.Height));
                Assert.That(renderer.bounds.min.y, Is.EqualTo(0).Within(.001f));
                if (block.Kind == BlockKind.Wall)
                    Assert.That(renderer.bounds.size.y / body.size.y, Is.InRange(.65f, .95f));
                if (block.Kind == BlockKind.InnerTower || block.Kind == BlockKind.OuterTower)
                {
                    var visual = renderer.bounds.size;
                    Assert.That(visual.y / body.size.y, Is.InRange(1.8f, 2.2f));
                    Assert.That(visual.x / visual.y, Is.InRange(.45f, .55f));
                    Assert.That(visual.z / visual.y, Is.InRange(.45f, .55f));
                }
            }
        }

        [UnityTest]
        public IEnumerator DefaultViewFramesBothTowersFromEachLane()
        {
            yield return SceneManager.LoadSceneAsync(ScenePath, LoadSceneMode.Additive);
            var camera = Camera.main;
            var controller = camera.GetComponent<ArenaCamera>();
            var player = Object.FindFirstObjectByType<LocalMarker>();
            player.enabled = false;
            var solids = Object.FindFirstObjectByType<ArenaFloor>().GetComponentsInChildren<BoxCollider>();

            foreach (var lane in new[] { Arena.UpperLane, Arena.LowerLane })
            foreach (var team in new[] { -1, 1 })
            {
                var towers = solids.Where(s => s.transform.position.x * team > 0 &&
                    s.transform.position.z * lane[2].Z > 0 &&
                    (s.name == nameof(BlockKind.InnerTower) || s.name == nameof(BlockKind.OuterTower))).ToArray();
                Assert.That(towers.Length, Is.EqualTo(2));
                float x = towers.Average(t => t.transform.position.x);
                controller.Follow(null);
                player.transform.position = new Vector3(x, .35f, lane[2].Z);
                controller.Follow(player.transform);

                foreach (float aspect in new[] { 4f / 3, 16f / 9, 20f / 9 })
                {
                    camera.aspect = aspect;
                    yield return null;
                    AssertBodyFraming(camera, player);
                    AssertGroundAccuracy(camera);
                    foreach (var tower in towers)
                    {
                        var bounds = tower.GetComponent<MeshRenderer>().bounds;
                        // The apex is over the shaft. The top corners of the bounding box are empty.
                        var tip = bounds.center + Vector3.up * bounds.extents.y;
                        foreach (var point in new[] { bounds.min, tip })
                        {
                            var uv = camera.WorldToViewportPoint(point);
                            Assert.That(uv.x, Is.InRange(0f, 1f));
                            Assert.That(uv.y, Is.InRange(0f, 1f));
                        }
                    }
                }
            }
        }

        private static Vector3[] CharacterVertices(LocalMarker player)
        {
            var skin = player.GetComponentsInChildren<SkinnedMeshRenderer>().Single(s => s.name == "Tigre_Body");
            Assert.That(skin.shadowCastingMode, Is.EqualTo(ShadowCastingMode.On));
            var pose = new Mesh();
            // TransformPoint below applies the parent scale once.
            skin.BakeMesh(pose, useScale: true);
            var points = pose.vertices;
            Object.Destroy(pose);
            for (int i = 0; i < points.Length; ++i)
                points[i] = skin.transform.TransformPoint(points[i]);
            return points;
        }

        private static void AssertBodyFraming(Camera camera, LocalMarker player)
        {
            float low = 1, high = 0;
            foreach (var world in CharacterVertices(player))
            {
                float y = camera.WorldToViewportPoint(world).y;
                low = Mathf.Min(low, y);
                high = Mathf.Max(high, y);
            }
            Assert.That(high - low, Is.InRange(.08f, .10f));
        }

        [UnityTest]
        public IEnumerator RenderedVerticalsStayOverTheirFeetAtBothScreenEdges()
        {
            if (SystemInfo.graphicsDeviceType == GraphicsDeviceType.Null)
                Assert.Ignore("Rendering this check requires a graphics device.");

            yield return SceneManager.LoadSceneAsync(ScenePath, LoadSceneMode.Additive);
            var camera = Camera.main;
            var floor = Object.FindFirstObjectByType<ArenaFloor>();
            // Isolate two thin columns drawn with the real arena shader. Checking
            // WorldToScreenPoint alone cannot detect a regression in the vertex pass.
            const int width = 960, height = 540, layer = 31;
            var target = RenderTexture.GetTemporary(width, height, 24);
            var image = new Texture2D(width, height, TextureFormat.RGB24, false);
            var previous = RenderTexture.active;
            try
            {
                camera.targetTexture = target;
                camera.aspect = (float)width / height;
                camera.cullingMask = 1 << layer;
                camera.clearFlags = CameraClearFlags.SolidColor;
                camera.backgroundColor = Color.black;
                foreach (float edge in new[] { .1f, .9f })
                {
                    var ray = camera.ViewportPointToRay(new Vector3(edge, .36f));
                    var foot = ray.GetPoint(-ray.origin.y / ray.direction.y);
                    var column = new GameObject("Vertical reference") { layer = layer };
                    SceneManager.MoveGameObjectToScene(column, camera.gameObject.scene);
                    column.transform.position = foot + Vector3.up * (4 * Arena.Scale);
                    column.transform.localScale = new Vector3(.25f, 8, .25f) * Arena.Scale;
                    column.AddComponent<MeshFilter>().sharedMesh = floor.GetComponent<MeshFilter>().sharedMesh;
                    column.AddComponent<MeshRenderer>().sharedMaterial = floor.GetComponent<MeshRenderer>().sharedMaterial;
                }
                yield return null;
                yield return null;
                RenderTexture.active = target;
                image.ReadPixels(new Rect(0, 0, width, height), 0, 0);
                var pixels = image.GetPixels32();
                foreach (int center in new[] { width / 10, width * 9 / 10 })
                {
                    int rows = 0;
                    for (int y = 0; y < height; ++y)
                    {
                        int left = width, right = -1;
                        for (int x = center - 90; x < center + 90; ++x)
                        {
                            if (pixels[y * width + x].r < 150)
                                continue;
                            left = Mathf.Min(left, x);
                            right = x;
                        }
                        if (right < left)
                            continue;
                        ++rows;
                        Assert.That((left + right + 1) * .5f, Is.EqualTo(center).Within(2));
                    }
                    Assert.That(rows, Is.GreaterThan(45), "Reference column missing or clipped");
                }
            }
            finally
            {
                RenderTexture.active = previous;
                camera.targetTexture = null;
                RenderTexture.ReleaseTemporary(target);
                Object.Destroy(image);
            }
        }

        private static void AssertGroundAccuracy(Camera camera)
        {
            int visible = 0;
            for (int x = 0; x < 16; ++x)
            for (int y = 0; y < 9; ++y)
            {
                var pixel = camera.ViewportToScreenPoint(new Vector3((x + .5f) / 16, (y + .5f) / 9));
                var ray = camera.ScreenPointToRay(pixel);
                var ground = ray.GetPoint(-ray.origin.y / ray.direction.y);
                bool valid = Arena.IsWalkable(ground.x, ground.z) &&
                    !Physics.Linecast(ray.origin, ground, ArenaFloor.ObstacleMask, QueryTriggerInteraction.Ignore);
                Assert.That(ArenaInput.TryProject(ray, out var hit), Is.EqualTo(valid));
                if (!valid)
                    continue;
                ++visible;
                var projected = camera.WorldToScreenPoint(ArenaProjection.ToWorld(hit, 0));
                Assert.That(Vector2.Distance(pixel, projected), Is.LessThan(.01f));
            }
            Assert.That(visible, Is.Positive);
        }

        [UnityTest]
        public IEnumerator MainSceneSupportsWallQueriesAndTraversal()
        {
            yield return SceneManager.LoadSceneAsync(ScenePath, LoadSceneMode.Additive);
            var keyboard = InputSystem.AddDevice<Keyboard>();
            try
            {
                var floor = Object.FindFirstObjectByType<ArenaFloor>();
                var camera = Camera.main;
                Assert.That(camera.orthographic, Is.False);
                Assert.That(camera.fieldOfView, Is.InRange(25f, 30f));
                Assert.That(camera.transform.eulerAngles.x, Is.InRange(55f, 58f));
                Assert.That(camera.transform.eulerAngles.y, Is.EqualTo(ArenaFraming.Yaw).Within(.01f));
                AssertBodyFraming(camera, Object.FindFirstObjectByType<LocalMarker>());
                InputSystem.QueueStateEvent(keyboard, new KeyboardState(Key.F2));
                yield return null;
                yield return null;
                var solids = floor.GetComponentsInChildren<BoxCollider>();
                Assert.That(solids.Length, Is.EqualTo(Arena.Blocks.Count));
                Assert.That(floor.transform.Find("Greybox").Cast<Transform>().Count(t => t.name == "Resource"), Is.EqualTo(4));
                Physics.SyncTransforms();
                foreach (var block in Arena.Blocks)
                {
                    var ray = new Ray(new Vector3(block.X, 100 * Arena.Scale, block.Z), Vector3.down);
                    Assert.That(Physics.Raycast(ray, out var hit, Mathf.Infinity,
                        ArenaFloor.ObstacleMask, QueryTriggerInteraction.Ignore), Is.True);
                    var bounds = hit.collider.bounds;
                    Assert.That(bounds.size.x, Is.EqualTo(block.Width).Within(0.001f));
                    Assert.That(bounds.size.z, Is.EqualTo(block.Depth).Within(0.001f));
                    Assert.That(ArenaInput.TryProject(ray, out _), Is.False);
                    foreach (var corner in new[] { bounds.min, bounds.max })
                    {
                        var screen = camera.WorldToViewportPoint(corner);
                        Assert.That(screen.x, Is.InRange(0f, 1f));
                        Assert.That(screen.y, Is.InRange(0f, 1f));
                        Assert.That(screen.z, Is.InRange(camera.nearClipPlane, camera.farClipPlane));
                    }
                }

                var marker = new MarkerState(Arena.UpperLane[0]);
                var tour = Arena.UpperLane.Concat(Arena.LowerLane.Reverse())
                    .Concat(Arena.Resources).Append(Arena.Neutral);
                foreach (var point in tour)
                {
                    // A walkable destination can still be hidden behind a tower at the camera pitch.
                    var pixel = camera.WorldToScreenPoint(ArenaProjection.ToWorld(point, 0));
                    Assert.That(ArenaInput.TryProject(camera.ScreenPointToRay(pixel), out var picked), Is.True,
                        $"Obstructed click at {point.X}, {point.Z}");
                    Assert.That(picked.X, Is.EqualTo(point.X).Within(0.001f));
                    Assert.That(picked.Z, Is.EqualTo(point.Z).Within(0.001f));
                    Assert.That(marker.TrySetDestination(point.X, point.Z), Is.True);
                    for (int tick = 0; !marker.AtDestination && tick < 1800 * Arena.Scale; tick++)
                    {
                        var from = ArenaProjection.ToWorld(marker.Position, 0.35f);
                        marker.Step(1f / 30);
                        var delta = ArenaProjection.ToWorld(marker.Position, 0.35f) - from;
                        if (Physics.SphereCast(from, Arena.MarkerRadius, delta.normalized, out var hit,
                            delta.magnitude, ArenaFloor.ObstacleMask, QueryTriggerInteraction.Ignore))
                            Assert.Fail($"Path intersects {hit.collider.name} near {from}");
                    }
                    Assert.That(marker.Position, Is.EqualTo(point));
                }
            }
            finally
            {
                InputSystem.RemoveDevice(keyboard);
            }
        }
    }
}
