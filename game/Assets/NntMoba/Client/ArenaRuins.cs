using NntMoba.Simulation;
using UnityEngine;

namespace NntMoba.Client
{
    internal static class ArenaRuins
    {
        private static readonly Color Foot = new Color32(47, 56, 61, 255);
        private static readonly Color Face = new Color32(72, 83, 86, 255);
        private static readonly Color Edge = new Color32(108, 121, 120, 255);
        private static readonly Color Top = new Color32(91, 104, 104, 255);

        // One continuous solid with a sloped plinth and a bevel along the rim.
        public static void Build(ArenaMesh mesh, ArenaBlock block)
        {
            float h = block.Kind == BlockKind.Boundary ? block.Height : ArenaGreybox.WallHeight;
            float x = block.Width / 2, z = block.Depth / 2;
            float bevel = Mathf.Min(.48f * Arena.Scale, Mathf.Min(x, z) * .42f);
            Vector3 Corner(int i, float y, float inset) => new Vector3(
                (i < 2 ? -1 : 1) * (x - inset), y, (i == 0 || i == 3 ? -1 : 1) * (z - inset));

            for (int i = 0; i < 4; ++i)
            {
                int j = (i + 1) % 4;
                var a = Corner(i, h * .17f, bevel * .28f);
                var b = Corner(j, h * .17f, bevel * .28f);
                var c = Corner(i, h - bevel, bevel);
                var d = Corner(j, h - bevel, bevel);
                var e = Corner(i, h, bevel * 1.8f);
                var f = Corner(j, h, bevel * 1.8f);
                mesh.Quad(Corner(i, 0, 0), Corner(j, 0, 0), b, a, Foot);
                mesh.Quad(a, b, d, c, Face);
                mesh.Quad(c, d, f, e, Edge);
                mesh.Tri(Vector3.up * h, e, f, Top);
            }
        }
    }
}
