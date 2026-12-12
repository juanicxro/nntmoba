using System;
using System.Collections.Generic;
using NntMoba.Simulation;
using UnityEngine;
using UnityEngine.Rendering;

namespace NntMoba.Client
{
    internal sealed class ArenaGreybox : IDisposable
    {
        // Visual dimensions only. ArenaBlock remains the source of every physics shape.
        public const float PlayerHeight = 4f * Arena.Scale;
        public const float TowerHeight = 1.92f * PlayerHeight;
        public const float WallHeight = .76f * PlayerHeight;

        private static readonly Color Blue = new Color32(44, 155, 255, 255);
        private static readonly Color Red = new Color32(255, 60, 65, 255);
        private static readonly Color Amber = new Color32(234, 159, 48, 255);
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

            // The terrain shader uses the paths from the simulation.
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

            foreach (var block in Arena.Blocks)
            {
                var solid = Group(block.Kind.ToString(), block.X, block.Z);
                solid.gameObject.layer = layer;
                var collider = solid.gameObject.AddComponent<BoxCollider>();
                collider.center = Vector3.up * (block.Height / 2);
                collider.size = new Vector3(block.Width, block.Height, block.Depth);
                if (material == null)
                    continue;

                float bankHeight = 0;
                if (block.Kind == BlockKind.Wall || block.Kind == BlockKind.Boundary)
                    bankHeight = ArenaRuins.Build(geometry, block);
                else
                {
                    var team = block.X < 0 ? Blue : Red;
                    ArenaMonuments.Structure(geometry, block, team);
                    bool core = block.Kind == BlockKind.Core;
                    Illuminate(solid, team, core ? block.Height * .71f : TowerHeight * .84f, core ? 2.65f : 1.68f);
                }
                Attach(solid, bankHeight);
            }

            if (material == null)
                return;
            Zone("Spawn A", Arena.UpperLane[0], Arena.BaseRadius, Blue, false);
            Zone("Spawn B", Arena.UpperLane[Arena.UpperLane.Count - 1], Arena.BaseRadius, Red, false);
            foreach (var point in Arena.Resources)
                Zone("Resource", point, Arena.ResourceRadius, Amber, true, true);
            Zone("Neutral", Arena.Neutral, Arena.NeutralRadius, Violet, true);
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

        private Transform Group(string name, float x, float z)
        {
            var group = new GameObject(name).transform;
            group.SetParent(root, false);
            group.localPosition = new Vector3(x, 0, z);
            return group;
        }

        private void Attach(Transform group, float bankHeight = 0)
        {
            var mesh = geometry.Bake(group.name);
            meshes.Add(mesh);
            group.gameObject.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = group.gameObject.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = ShadowCastingMode.On;
            renderer.receiveShadows = true;
            if (bankHeight > 0)
            {
                var properties = new MaterialPropertyBlock();
                properties.SetFloat("_BankHeight", bankHeight);
                properties.SetFloat("_WorldScale", Arena.Scale);
                renderer.SetPropertyBlock(properties);
            }
        }

        public void Dispose()
        {
            foreach (var mesh in meshes)
                UnityEngine.Object.Destroy(mesh);
        }
    }
}
