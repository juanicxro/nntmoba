using System;
using System.Collections.Generic;
using NntMoba.Simulation;
using UnityEngine;
using UnityEngine.Rendering;

namespace NntMoba.Client
{
    internal sealed class ArenaGreybox
    {
        private const float S = Arena.Scale;
        private static readonly Color Blue = new Color32(44, 143, 255, 255);
        private static readonly Color Red = new Color32(255, 66, 78, 255);
        private static readonly Color Amber = new Color32(255, 182, 33, 255);
        private static readonly Color Violet = new Color32(175, 107, 255, 255);
        private static readonly Color Graphite = new Color32(39, 42, 49, 255);
        private static readonly Color Sand = new Color32(209, 199, 177, 255);

        private readonly Transform root;
        private readonly Material material;
        private readonly Mesh cube, cylinder;
        private readonly MaterialPropertyBlock tint = new MaterialPropertyBlock();

        public ArenaGreybox(Transform root, Material material, Mesh cube, Mesh cylinder)
        {
            this.root = root;
            this.material = material;
            this.cube = cube;
            this.cylinder = cylinder;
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
                if (material != null)
                    DrawBlock(solid, block);
            }

            if (material == null)
                return;

            DrawLane("Upper lane", Arena.UpperLane);
            DrawLane("Lower lane", Arena.LowerLane);
            DrawZone("Spawn A", Arena.UpperLane[0], Arena.BaseRadius, Blue, false);
            DrawZone("Spawn B", Arena.UpperLane[Arena.UpperLane.Count - 1], Arena.BaseRadius, Red, false);
            foreach (var point in Arena.Resources)
                DrawZone("Resource", point, Arena.ResourceRadius, Amber, true);
            DrawZone("Neutral", Arena.Neutral, Arena.NeutralRadius, Violet, true);
        }

        private void DrawLane(string name, IReadOnlyList<ArenaPoint> points)
        {
            var lane = Group(name, 0, 0);
            for (int i = 0; i < points.Count; i++)
            {
                var p = ArenaProjection.ToWorld(points[i], 0);
                Disc(lane, p, Arena.LaneWidth, 0.04f, Sand);
                if (i == 0)
                    continue;

                var from = ArenaProjection.ToWorld(points[i - 1], 0);
                var delta = p - from;
                var center = (from + p) * 0.5f;
                var segment = Piece(lane, cube, center, new Vector3(Arena.LaneWidth, 0.04f, delta.magnitude), Sand);
                segment.localRotation = Quaternion.LookRotation(delta);
            }
        }

        private void DrawZone(string name, ArenaPoint point, float radius, Color color, bool objective)
        {
            var zone = Group(name, point.X, point.Z);
            float diameter = radius * 2;
            Disc(zone, Vector3.zero, diameter, 0.07f, color);
            Disc(zone, Vector3.zero, diameter - 0.9f * S, 0.09f, Color.Lerp(Graphite, color, 0.23f));
            if (!objective)
                return;

            Disc(zone, Vector3.zero, radius * 0.93f, 0.11f, Graphite);
            Piece(zone, cube, Vector3.zero, new Vector3(radius * 0.45f, 0.16f, radius * 0.45f), color)
                .localRotation = Quaternion.Euler(0, 45, 0);
        }

        private void DrawBlock(Transform parent, ArenaBlock block)
        {
            float w = block.Width, h = block.Height, d = block.Depth;
            if (block.Kind == BlockKind.Wall || block.Kind == BlockKind.Boundary)
            {
                var edge = block.Kind == BlockKind.Boundary ? new Color32(124, 130, 142, 255) :
                    new Color32(89, 95, 107, 255);
                Piece(parent, cube, Vector3.zero, new Vector3(w, h - 0.12f, d), edge);
                Piece(parent, cube, Vector3.zero, new Vector3(w - 0.32f * S, h, d - 0.32f * S), Graphite);
                return;
            }

            var team = block.X < 0 ? Blue : Red;
            Piece(parent, cube, Vector3.zero, new Vector3(w, h * 0.23f, d), Graphite);
            if (block.Kind == BlockKind.Core)
            {
                Piece(parent, cube, Vector3.zero, new Vector3(w * 0.91f, h * 0.64f, d * 0.91f), team);
                Piece(parent, cube, Vector3.zero, new Vector3(w * 0.48f, h, d * 0.48f), Color.white)
                    .localRotation = Quaternion.Euler(0, 45, 0);
                return;
            }

            Disc(parent, Vector3.zero, w * 0.84f, h, team);
            Disc(parent, Vector3.zero, w * 0.53f, h + 0.02f, Graphite);
            if (block.Kind == BlockKind.InnerTower)
                Disc(parent, Vector3.zero, w * 0.25f, h + 0.04f, team);
        }

        private Transform Group(string name, float x, float z)
        {
            var group = new GameObject(name).transform;
            group.SetParent(root, false);
            group.localPosition = new Vector3(x, 0, z);
            return group;
        }

        private void Disc(Transform parent, Vector3 position, float diameter, float height, Color color) =>
            Piece(parent, cylinder, position, new Vector3(diameter, height, diameter), color);

        private Transform Piece(Transform parent, Mesh mesh, Vector3 position, Vector3 size, Color color)
        {
            var piece = new GameObject(mesh.name);
            piece.transform.SetParent(parent, false);
            piece.transform.localPosition = position + Vector3.up * (size.y / 2);
            // Unity's built-in cylinder is two units tall. The cube is one unit tall.
            piece.transform.localScale = mesh == cylinder ? new Vector3(size.x, size.y / 2, size.z) : size;
            piece.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = piece.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            renderer.receiveShadows = false;
            tint.SetColor("_BaseColor", color);
            tint.SetFloat("_GridSize", 0);
            renderer.SetPropertyBlock(tint);
            return piece.transform;
        }
    }
}
