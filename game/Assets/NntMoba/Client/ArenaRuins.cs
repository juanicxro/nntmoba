using NntMoba.Simulation;
using UnityEngine;

namespace NntMoba.Client
{
    internal static class ArenaRuins
    {
        private static readonly Color Foot = new Color32(62, 82, 86, 255);
        private static readonly Color Face = new Color32(103, 124, 127, 255);
        private static readonly Color Lip = new Color32(133, 151, 130, 255);
        private static readonly Color Top = new Color32(116, 134, 122, 255);

        // Long runs change slope gently along the rim. Keep the foot on the
        // original footprint, with only a small chamfer at each solid corner.
        public static float Build(ArenaMesh mesh, ArenaBlock block)
        {
            bool boundary = block.Kind == BlockKind.Boundary;
            float h = boundary ? block.Height : ArenaGreybox.WallHeight;
            float x = block.Width / 2, z = block.Depth / 2;
            float half = Mathf.Min(x, z);
            float slope = Mathf.Min(1.65f * Arena.Scale, half * .56f);
            float cut = boundary ? 0 : Mathf.Min(.55f * Arena.Scale, half * .36f);
            var corners = new[]
            {
                new Vector3(-x, 0, -z), new Vector3(-x, 0, z),
                new Vector3(x, 0, z), new Vector3(x, 0, -z)
            };
            float phase = (x + 2 * z + Mathf.Abs(block.X) + Mathf.Abs(block.Z)) / Arena.Scale;
            var top = Vector3.up * h;
            (Vector3 foot, Vector3 baseEdge, Vector3 shoulder, Vector3 cap) first = default, last = default;
            int index = 0;

            void Join((Vector3 foot, Vector3 baseEdge, Vector3 shoulder, Vector3 cap) next)
            {
                mesh.Quad(last.foot, next.foot, next.baseEdge, last.baseEdge, Foot);
                mesh.Quad(last.baseEdge, next.baseEdge, next.shoulder, last.shoulder, Face);
                mesh.Quad(last.shoulder, next.shoulder, next.cap, last.cap, Lip);
                mesh.Tri(top, last.cap, next.cap, Top);
            }

            for (int edge = 0; edge < 4; edge++)
            {
                var from = corners[edge];
                var to = corners[(edge + 1) % 4];
                var along = (to - from).normalized;
                var inward = Vector3.Cross(Vector3.up, along);
                // Use one straight segment on the short ends. Extra samples there
                // would fold the cap into a notch as the sides taper inward.
                int segments = boundary ? 0 : Mathf.Max(1, Mathf.RoundToInt((to - from).magnitude / (4 * Arena.Scale)));
                for (int i = 0; i <= segments; ++i)
                {
                    float t = segments > 0 ? (float)i / segments : 0;
                    float wave = boundary ? 0 : Mathf.Sin(index * 1.38f + phase);
                    Vector3 Rim(float y, float inset)
                    {
                        bool corner = i == 0 || i == segments;
                        float offset = slope * inset * (corner ? .89f : .92f + .25f * wave);
                        float end = offset + cut;
                        var p = Vector3.Lerp(from + along * end, to - along * end, t);
                        p += inward * offset;
                        p.y = y * h * (1 + wave * .23f * (1 - inset));
                        return p;
                    }
                    var section = (Rim(0, 0), Rim(.17f, .24f), Rim(.69f, .65f), Rim(1, 1));
                    if (index++ == 0)
                        first = section;
                    else
                        Join(section);
                    last = section;
                }
            }
            Join(first);
            return h;
        }
    }
}
