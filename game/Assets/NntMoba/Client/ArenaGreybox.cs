using System;
using System.Collections.Generic;
using NntMoba.Simulation;
using UnityEngine;
using UnityEngine.Rendering;

namespace NntMoba.Client
{
    internal sealed class ArenaGreybox : IDisposable
    {
        private static readonly Color Blue = new Color32(44, 155, 255, 255);
        private static readonly Color Red = new Color32(255, 60, 65, 255);
        private static readonly Color Amber = new Color32(255, 174, 32, 255);
        private static readonly Color Violet = new Color32(180, 95, 255, 255);
        private readonly Transform root;
        private readonly Material material, glow;
        private readonly Mesh cube;
        private readonly ArenaMesh geometry = new ArenaMesh();
        private readonly List<Mesh> meshes = new List<Mesh>();

        public Vector4[] LaneSegments { get; }

        public ArenaGreybox(Transform root, Material material, Material glow, Mesh cube)
        {
            this.root = root;
            this.material = material;
            this.glow = glow;
            this.cube = cube;
            if (material == null)
                return;

            // Both the terrain shader and vegetation use the paths from the simulation.
            var segments = new List<Vector4>();
            foreach (var lane in new[] { Arena.UpperLane, Arena.LowerLane })
                for (int i = 1; i < lane.Count; i++)
                {
                    var a = lane[i - 1];
                    var b = lane[i];
                    segments.Add(new Vector4(a.X, a.Z, b.X - a.X, b.Z - a.Z));
                }
            if (segments.Count > 32)
                throw new InvalidOperationException("Increase the segment array in ArenaTerrain.hlsl.");
            LaneSegments = segments.ToArray();
        }

        public void Build()
        {
            int layer = LayerMask.NameToLayer(ArenaFloor.ObstacleLayer);
            if (layer < 0)
                throw new InvalidOperationException("Missing MapObstacle layer.");

            int seed = 1801;
            foreach (var block in Arena.Blocks)
            {
                var solid = Group(block.Kind.ToString(), block.X, block.Z);
                solid.gameObject.layer = layer;
                var collider = solid.gameObject.AddComponent<BoxCollider>();
                collider.center = Vector3.up * (block.Height / 2);
                collider.size = new Vector3(block.Width, block.Height, block.Depth);
                if (material == null)
                    continue;

                if (block.Kind == BlockKind.Wall || block.Kind == BlockKind.Boundary)
                    ArenaRuins.Build(geometry, block, ++seed);
                else
                {
                    var team = block.X < 0 ? Blue : Red;
                    ArenaMonuments.Structure(geometry, block, team);
                    bool core = block.Kind == BlockKind.Core;
                    if (!core)
                    {
                        var random = new System.Random(++seed);
                        for (int i = 0; i < 9; i++)
                        {
                            float a = 2.4f * i;
                            var foot = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a)) * block.Width * .52f;
                            ArenaFoliage.Rosette(geometry, random, foot, (.42f + .6f * (float)random.NextDouble()) * Arena.Scale);
                        }
                    }
                    Illuminate(solid, team, block.Height * (core ? 0.71f : 0.81f), core ? 2.65f : 1.95f);
                }
                Attach(solid);
            }

            if (material == null)
                return;
            Zone("Spawn A", Arena.UpperLane[0], Arena.BaseRadius, Blue, false);
            Zone("Spawn B", Arena.UpperLane[Arena.UpperLane.Count - 1], Arena.BaseRadius, Red, false);
            foreach (var point in Arena.Resources)
                Zone("Resource", point, Arena.ResourceRadius, Amber, true, true);
            Zone("Neutral", Arena.Neutral, Arena.NeutralRadius, Violet, true);
            PlantVerges();
        }

        private void Zone(string name, ArenaPoint point, float radius, Color color, bool objective, bool resource = false)
        {
            var zone = Group(name, point.X, point.Z);
            ArenaMonuments.Zone(geometry, radius, color, objective, resource);
            Attach(zone);
            if (objective)
                Illuminate(zone, color, (resource ? .76f : .68f) * Arena.Scale, resource ? 1.65f : 1.32f);
        }

        private void Illuminate(Transform parent, Color color, float height, float radius)
        {
            radius *= Arena.Scale;
            var halo = new GameObject("Crystal light");
            halo.transform.SetParent(parent, false);
            halo.transform.localPosition = Vector3.up * height;
            halo.transform.localScale = Vector3.one * (2 * radius);
            var light = halo.AddComponent<Light>();
            light.type = LightType.Point;
            light.color = color;
            light.range = 2.5f * radius;
            light.intensity = 0.85f * radius * radius;
            halo.AddComponent<MeshFilter>().sharedMesh = cube;
            var renderer = halo.AddComponent<MeshRenderer>();
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            renderer.receiveShadows = false;
            renderer.sharedMaterial = glow;
            var properties = new MaterialPropertyBlock();
            properties.SetColor("_BaseColor", color);
            properties.SetFloat("_Radius", radius);
            renderer.SetPropertyBlock(properties);
        }

        private void PlantVerges()
        {
            var random = new System.Random(711);
            foreach (var segment in LaneSegments)
            {
                var from = new Vector3(segment.x, 0, segment.y);
                var delta = new Vector3(segment.z, 0, segment.w);
                var side = Vector3.Cross(Vector3.up, delta.normalized);
                for (float t = 0; t < delta.magnitude; t += Arena.Scale * (0.6f + (float)random.NextDouble()))
                {
                    float offset = Arena.LaneWidth * 0.5f + Arena.Scale * ((float)random.NextDouble() * 1.8f - 0.35f);
                    var p = from + delta.normalized * t + side * (random.Next(2) == 0 ? offset : -offset);
                    if (!Arena.IsWalkable(p.x, p.z) || new Vector2(Mathf.Abs(p.x) - Arena.SpawnOffset, p.z).magnitude < Arena.BaseRadius)
                        continue;
                    ArenaRuins.Undergrowth(geometry, p, random.Next(), Arena.Scale * (0.45f + 0.75f * (float)random.NextDouble()));
                }
            }
            // Low, scattered plants in the spaces between the landmarks. Leave paths and
            // capture platforms open so the selection ring and the paving remain readable.
            for (int i = 0; i < 1350; i++)
            {
                float x = (2 * (float)random.NextDouble() - 1) * Arena.HalfWidth;
                float z = (2 * (float)random.NextDouble() - 1) * Arena.HalfDepth;
                var p = new Vector2(x, z);
                if (!Arena.IsWalkable(x, z) || !InJungle(p))
                    continue;
                float size = (.32f + .52f * (float)random.NextDouble()) * Arena.Scale;
                var center = new Vector3(x, 0, z);
                if (i % 4 == 0)
                    ArenaFoliage.Rosette(geometry, random, center, size);
                Color tips = Color.Lerp(new Color32(91, 136, 54, 255), new Color32(172, 182, 72, 255),
                    (float)random.NextDouble());
                for (int blade = 0; blade < 15; blade++)
                {
                    float angle = 2.4f * blade;
                    var axis = new Vector3(Mathf.Cos(angle), 0, Mathf.Sin(angle));
                    var basePoint = center + axis * (size * (float)random.NextDouble());
                    var width = Vector3.Cross(Vector3.up, axis) * (.044f * size);
                    var tip = basePoint + (Vector3.up * .23f + axis * .18f) * (size * (float)random.NextDouble());
                    geometry.Tri(basePoint - width, basePoint + width, tip, tips);
                    geometry.Tri(basePoint + width, basePoint - width, tip, tips);
                }
            }
            Attach(Group("Wayside plants", 0, 0));
        }

        private bool InJungle(Vector2 p)
        {
            if (p.magnitude < Arena.NeutralRadius + Arena.Scale ||
                new Vector2(Mathf.Abs(p.x) - Arena.SpawnOffset, p.y).magnitude < Arena.BaseRadius + Arena.Scale)
                return false;
            foreach (var resource in Arena.Resources)
                if (Vector2.Distance(p, new Vector2(resource.X, resource.Z)) < Arena.ResourceRadius + Arena.Scale)
                    return false;
            foreach (var segment in LaneSegments)
            {
                var delta = new Vector2(segment.z, segment.w);
                var offset = p - new Vector2(segment.x, segment.y);
                var projection = Vector2.Dot(offset, delta) / Mathf.Max(.001f, delta.sqrMagnitude);
                if ((offset - delta * Mathf.Clamp01(projection)).magnitude < Arena.LaneWidth * .46f)
                    return false;
            }
            return true;
        }

        private Transform Group(string name, float x, float z)
        {
            var group = new GameObject(name).transform;
            group.SetParent(root, false);
            group.localPosition = new Vector3(x, 0, z);
            return group;
        }

        private void Attach(Transform group)
        {
            var mesh = geometry.Bake(group.name);
            meshes.Add(mesh);
            group.gameObject.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = group.gameObject.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = ShadowCastingMode.On;
            renderer.receiveShadows = true;
        }

        public void Dispose()
        {
            foreach (var mesh in meshes)
                UnityEngine.Object.Destroy(mesh);
        }
    }
}
