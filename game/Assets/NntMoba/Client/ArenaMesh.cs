using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace NntMoba.Client
{
    // Bake one flat-shaded mesh per landmark so Unity can cull it as a unit.
    internal sealed class ArenaMesh
    {
        private readonly List<Vector3> vertices = new List<Vector3>();
        private readonly List<Vector3> normals = new List<Vector3>();
        private readonly List<Color> colors = new List<Color>();
        private readonly List<int> triangles = new List<int>();

        public void Tri(Vector3 a, Vector3 b, Vector3 c, Color color, float emission = 0)
        {
            int start = vertices.Count;
            var normal = Vector3.Cross(b - a, c - a).normalized;
            if (normal == Vector3.zero)
                return;

            // Vertex alpha encodes radiance. Negative values select the player's team tint.
            var tint = color.linear;
            tint.a = emission;
            Vertex(a, normal, tint);
            Vertex(b, normal, tint);
            Vertex(c, normal, tint);
            triangles.Add(start);
            triangles.Add(start + 1);
            triangles.Add(start + 2);
        }

        public void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Color color, float emission = 0)
        {
            Tri(a, b, c, color, emission);
            Tri(a, c, d, color, emission);
        }

        private void Vertex(Vector3 point, Vector3 normal, Color color)
        {
            vertices.Add(point);
            normals.Add(normal);
            colors.Add(color);
        }

        public Vector3[] PoseVertices() => vertices.ToArray();

        public Mesh Bake(string name, float yOffset = 0, bool readable = false)
        {
            if (yOffset != 0)
                for (int i = 0; i < vertices.Count; i++)
                    vertices[i] += Vector3.up * yOffset;

            var mesh = new Mesh { name = name };
            if (vertices.Count > ushort.MaxValue)
                mesh.indexFormat = IndexFormat.UInt32;
            mesh.SetVertices(vertices);
            mesh.SetNormals(normals);
            mesh.SetColors(colors);
            mesh.SetTriangles(triangles, 0);
            mesh.UploadMeshData(!readable);
            vertices.Clear();
            normals.Clear();
            colors.Clear();
            triangles.Clear();
            return mesh;
        }
    }
}
