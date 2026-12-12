using NntMoba.Simulation;
using UnityEngine;

namespace NntMoba.Client
{
    internal static class ArenaMonuments
    {
        private const float Turn = 2 * Mathf.PI;
        private const float S = Arena.Scale;
        private static readonly Color Mortar = new Color32(38, 48, 57, 255);
        private static readonly Color Basalt = new Color32(62, 78, 88, 255);
        private static readonly Color Slate = new Color32(105, 124, 132, 255);
        private static readonly Color Limestone = new Color32(177, 179, 160, 255);
        private static readonly Color Bronze = new Color32(131, 79, 42, 255);
        private static readonly Color Brass = new Color32(227, 163, 71, 255);
        private static readonly Color Gilt = new Color32(255, 219, 139, 255);

        private static Vector3 Polar(float angle, float radius, float y) =>
            new Vector3(Mathf.Sin(angle) * radius, y, Mathf.Cos(angle) * radius);

        // Connect successive sections of the stonework. Equal heights make a horizontal ledge.
        private static void Band(ArenaMesh mesh, int sides, float r0, float y0, float r1, float y1,
            Color color, float glow = 0)
        {
            for (int i = 0; i < sides; ++i)
            {
                float a = (i - 0.5f) * Turn / sides, b = (i + 0.5f) * Turn / sides;
                var left = Polar(a, r0, y0);
                var right = Polar(b, r0, y0);
                if (r1 == 0)
                    mesh.Tri(left, right, Vector3.up * y1, color, glow);
                else
                    mesh.Quad(left, right, Polar(b, r1, y1), Polar(a, r1, y1), color, glow);
            }
        }

        public static void Structure(ArenaMesh mesh, ArenaBlock block, Color team)
        {
            bool core = block.Kind == BlockKind.Core;
            bool inner = block.Kind == BlockKind.InnerTower;
            float r = block.Width * 0.5f, h = core ? block.Height : ArenaGreybox.TowerHeight;
            var enamel = Color.Lerp(Basalt, team, 0.51f);

            // An octagonal stepped foot, a carved shaft and a flared metal cup.
            // The octagon is measured across its flats to match the square footprint.
            float foot = core ? 1 : 1 / Mathf.Cos(Mathf.PI / 8);
            float radius = r * foot, height = 0;
            void Course(float nextRadius, float nextHeight, Color color, float glow = 0)
            {
                Band(mesh, 8, radius, height, nextRadius * r, nextHeight * h, color, glow);
                radius = nextRadius * r;
                height = nextHeight * h;
            }

            Course(foot, 0.065f, Basalt);
            Course(0.96f, 0.102f, Limestone);
            Course(0.89f, 0.102f, Slate);
            Course(0.89f, 0.15f, Basalt);
            Course(0.78f, 0.17f, Brass);
            Course(0.74f, 0.17f, Gilt);
            Course(0.66f, 0.22f, Bronze);
            Course(0.66f, 0.25f, team, .95f);
            Course(core ? 0.62f : 0.7f, 0.27f, Mortar);
            Course(core ? 0.54f : 0.61f, core ? 0.34f : 0.45f, enamel);
            Course(core ? 0.58f : 0.72f, core ? 0.37f : 0.5f, Brass);
            Course(core ? 0.67f : 0.83f, core ? 0.42f : 0.58f, Basalt);
            Course(core ? 0.67f : 0.86f, core ? 0.45f : 0.63f, Bronze);
            Course(core ? 0.6f : 0.78f, core ? 0.47f : 0.68f, Gilt);
            Course(0.52f, height / h, Slate);
            Course(0.44f, height / h - 0.04f, Mortar);
            Course(0, height / h, team, 2.6f);

            int fins = core ? 4 : inner ? 6 : 3;
            for (int i = 0; i < fins; i++)
                Buttress(mesh, (i + (core || inner ? 0.5f : 0)) * Turn / fins, r, h, core, team);

            if (!core)
            {
                // Recessed, faceted crest on the front of the stone shaft.
                var crest = new Vector3(0, .38f * h, -.76f * r);
                void Shield(float scale, float relief, Color left, Color right, float glow)
                {
                    var p = crest + Vector3.back * (relief * r);
                    var a = p + Vector3.up * (scale * .105f * h);
                    var b = p + Vector3.right * (scale * .29f * r);
                    var c = p - Vector3.up * (scale * .128f * h);
                    var d = p - Vector3.right * (scale * .29f * r);
                    var peak = p + Vector3.back * (.07f * scale * r);
                    mesh.Tri(a, b, peak, right, glow);
                    mesh.Tri(b, c, peak, right, glow);
                    mesh.Tri(c, d, peak, left, glow);
                    mesh.Tri(d, a, peak, left, glow);
                }
                Shield(1, 0, Gilt, Brass, 0);
                Shield(.72f, .025f, Basalt, Mortar, 0);
                Shield(.44f, .05f, team, enamel, 1.1f);
            }

            // Only the guardian carries an inclined astrolabe around its crystal.
            if (core)
                Orbit(mesh, r, h);
            Crystal(mesh, core ? 0.42f * r : 0.44f * r, height, (core ? 0.71f : 0.84f) * h, h, team);
        }

        private static void Buttress(ArenaMesh mesh, float angle, float r, float h, bool core, Color team)
        {
            var radial = Polar(angle, r, 0);
            var tangent = Polar(angle + Turn / 4, r, 0);
            Vector3 Point(float reach, float width, float elevation) =>
                radial * reach + tangent * width + Vector3.up * (elevation * h);

            // Each support narrows at the waist, then curves up like a leaf around the gem.
            Vector3[] previous = null;
            void Section(float inside, float outside, float width, float y, Color side, Color face)
            {
                var next = new[]
                {
                    Point(outside, -width, y), Point(outside, width, y),
                    Point(inside, width, y), Point(inside, -width, y)
                };
                if (previous != null)
                    for (int i = 0; i < 4; i++)
                    {
                        int j = (i + 1) % 4;
                        mesh.Quad(previous[i], previous[j], next[j], next[i], i == 0 ? face : side);
                    }
                previous = next;
            }

            Section(0.53f, 0.92f, 0.24f, 0.075f, Basalt, Slate);
            Section(0.53f, 0.92f, 0.24f, 0.16f, Basalt, Slate);
            Section(0.48f, 0.79f, 0.17f, 0.23f, Slate, Limestone);
            Section(0.49f, core ? 0.73f : 0.79f, 0.17f, 0.37f, Basalt, Slate);
            Section(0.56f, 0.84f, 0.22f, 0.49f, Slate, Limestone);
            Section(0.56f, 0.87f, 0.23f, 0.53f, Bronze, Brass);
            Section(0.59f, 0.85f, 0.21f, 0.56f, Brass, Gilt);
            Section(0.64f, 0.9f, 0.22f, 0.62f, Bronze, Basalt);
            if (!core)
            {
                Section(0.53f, 0.88f, 0.26f, 0.69f, Slate, Limestone);
                Section(0.52f, 0.79f, 0.24f, 0.73f, Bronze, Brass);
            }

            float end = core ? 0.79f : 0.81f;
            var tip = Point(core ? 0.91f : 0.62f, 0, end);
            var ridge = Point(0.85f, 0, core ? 0.69f : 0.76f);
            mesh.Tri(previous[0], previous[1], ridge, Brass);
            mesh.Tri(previous[0], ridge, tip, Gilt);
            mesh.Tri(ridge, previous[1], tip, Brass);
            mesh.Tri(previous[1], previous[2], tip, Bronze);
            mesh.Tri(previous[2], previous[3], tip, Brass);
            mesh.Tri(previous[3], previous[0], tip, Bronze);
            // Inlaid keystone on the slanted face of the support.
            var jewel = Point(0.81f, 0, 0.45f);
            mesh.Quad(Point(0.76f, 0, 0.40f), jewel + tangent * 0.09f,
                Point(0.84f, 0, 0.48f), jewel - tangent * 0.09f, team, 2);
        }

        private static void Orbit(ArenaMesh mesh, float r, float h)
        {
            var tilt = Quaternion.Euler(22, 24, 0);
            Vector3 Point(float a, float radius, float offset) =>
                tilt * Polar(a, radius * r, offset * r) + Vector3.up * (h * 0.73f);
            for (int i = 0; i < 48; ++i)
            {
                float a = Turn * i / 48, b = Turn * (i + 1) / 48;
                var p = Point(a, 0.65f, 0.022f);
                var q = Point(b, 0.65f, 0.022f);
                mesh.Quad(p, q, Point(b, 0.59f, 0.022f), Point(a, 0.59f, 0.022f), Gilt);
                mesh.Quad(Point(a, 0.65f, -0.022f), Point(b, 0.65f, -0.022f), q, p, Brass);
            }
        }

        private static void Crystal(ArenaMesh mesh, float radius, float foot, float middle, float tip, Color color)
        {
            var pale = Color.Lerp(color, Color.white, 0.57f);
            var dark = Color.Lerp(color, Mortar, 0.46f);
            for (int i = 0; i < 6; i++)
            {
                float a = (i - 0.5f) * Turn / 6, b = (i + 0.5f) * Turn / 6;
                var p = Polar(a, radius, middle);
                var q = Polar(b, radius, middle);
                var bevel = Polar((a + b) / 2, radius * 0.71f, Mathf.Lerp(middle, tip, 0.43f));
                var apex = Vector3.up * tip;
                mesh.Tri(Vector3.up * foot, q, p, i % 2 == 0 ? color : dark, 1.1f);
                mesh.Tri(p, q, bevel, i % 3 == 1 ? pale : color, 2.1f);
                mesh.Tri(p, bevel, apex, i % 2 == 0 ? color : pale, 2.6f);
                mesh.Tri(bevel, q, apex, i == 4 ? Color.white : color, i == 4 ? 4 : 1.25f);
            }
        }

        public static void Zone(ArenaMesh mesh, float radius, Color color, bool objective, bool resource = false)
        {
            float r = radius;
            Color tint = resource ? Color.Lerp(Basalt, Slate, .19f) : Color.Lerp(Basalt, color, .15f);
            var inlay = Color.Lerp(Slate, color, .65f);
            Band(mesh, 96, r, 0, r * 0.99f, 0.034f * S, Basalt);
            Band(mesh, 96, r * 0.99f, 0.034f * S, 0, 0.034f * S, Mortar);
            Pavers(mesh, 12, 0.195f * r, 0.486f * r, 0, tint);
            Pavers(mesh, 24, 0.49f * r, 0.81f * r, Turn / 48, Color.Lerp(tint, Slate, 0.28f));
            Pavers(mesh, 32, 0.818f * r, 0.985f * r, Turn / 64, Slate);

            void Inlay(float outer, float inner, Color tone, float glow = 0) =>
                Band(mesh, 96, outer * r, 0.065f * S, inner * r, 0.065f * S, tone, glow);

            Inlay(0.967f, 0.946f, inlay, .54f);
            Inlay(0.85f, 0.84f, Brass);
            Inlay(0.808f, 0.792f, Bronze);
            Inlay(0.205f, 0.175f, Gilt);
            Inlay(0.175f, 0, tint);

            if (resource)
            {
                Inlay(0.454f, 0.38f, Mortar);
                Inlay(0.449f, 0.435f, Brass);
                Inlay(0.418f, 0.404f, color, 0.42f);
            }
            else
                Inlay(0.505f, 0.485f, Brass);

            for (int i = 0; i < 8; i++)
            {
                float angle = Turn * i / 8;
                if (resource)
                {
                    if (i % 2 == 0)
                        Conduit(mesh, r, angle, inlay);
                    else
                        Glyph(mesh, r, angle, Brass, false, 0.61f, 1.7f);
                }
                else
                    CompassPoint(mesh, r, angle, i % 2 == 0 ? 0.775f : 0.618f, color);
                Glyph(mesh, r, angle, inlay, i % 2 == 0);
                if (!resource)
                    Glyph(mesh, r, angle + Turn / 16, Gilt, false);
            }

            if (!objective)
                return;

            Band(mesh, 8, 1.20f * S, 0.025f * S, 1.20f * S, 0.081f * S, Basalt);
            Band(mesh, 8, 1.20f * S, 0.081f * S, 1.08f * S, 0.14f * S, Slate);
            Band(mesh, 8, 1.08f * S, 0.14f * S, 0.86f * S, 0.14f * S, Brass);
            Band(mesh, 8, 0.86f * S, 0.14f * S, 0.71f * S, 0.22f * S, Bronze);
            Band(mesh, 8, 0.71f * S, 0.22f * S, 0.55f * S, 0.22f * S, Gilt);
            Band(mesh, 8, 0.55f * S, 0.22f * S, 0, 0.22f * S, Mortar);
            if (resource)
                Crystal(mesh, 0.55f * S, 0.22f * S, 0.76f * S, 1.2f * S, color);
            else
                Crystal(mesh, 0.46f * S, 0.22f * S, 0.68f * S, 1.04f * S, color);
        }

        private static void CompassPoint(ArenaMesh mesh, float r, float angle, float length, Color color)
        {
            // Compass inlays bridge the stone courses. Long and short points alternate.
            Vector3 Point(float radial, float width, float y) =>
                Polar(angle, radial * r, y * S) + Polar(angle + Turn / 4, width * r, 0);
            void Kite(float start, float outer, float width, float y, Color left, Color right, float glow)
            {
                var a = Point(start, 0, y);
                var b = Point(outer, 0, y);
                mesh.Tri(a, Point(0.37f, -width, y), b, left, glow);
                mesh.Tri(a, b, Point(0.37f, width, y), right, glow);
            }
            Kite(0.19f, length, 0.084f, 0.069f, Gilt, Brass, 0);
            Kite(0.22f, length - 0.044f, 0.067f, 0.074f, Basalt, Mortar, 0);
            Kite(0.29f, length - 0.135f, 0.036f, 0.079f, color, Color.Lerp(color, Gilt, 0.3f), 0.6f);
        }

        // Four gilded channels connect the pedestal to raised sockets in the pavement.
        private static void Conduit(ArenaMesh mesh, float r, float angle, Color color)
        {
            Vector3 Point(float x, float z, float height) =>
                Polar(angle, z * r, height * S) + Polar(angle + Turn / 4, x * r, 0);
            void Channel(float width, float y, Color tone, float glow)
            {
                mesh.Quad(Point(-width, 0.2f, y), Point(-width, 0.56f, y),
                    Point(width, 0.56f, y), Point(width, 0.2f, y), tone, glow);
            }
            Channel(0.052f, 0.069f, Brass, 0);
            Channel(0.039f, 0.075f, Mortar, 0);
            Channel(0.012f, 0.079f, color, 1.45f);

            void Socket(float size, float y, Color tone, float glow = 0)
            {
                mesh.Quad(Point(0, 0.60f - size, y), Point(-size, 0.60f, y),
                    Point(0, 0.60f + size, y), Point(size, 0.60f, y), tone, glow);
            }
            Socket(0.154f, 0.082f, Bronze);
            Socket(0.142f, 0.087f, Gilt);
            Socket(0.122f, 0.091f, Mortar);
            Socket(0.075f, 0.097f, color, 1.2f);
            Socket(0.043f, 0.102f, Gilt, 0.75f);
        }

        private static void Pavers(ArenaMesh mesh, int count, float inner, float outer, float offset, Color tone)
        {
            int steps = 96 / count;
            float y = 0.055f * S;
            for (int i = 0; i < count; i++)
            {
                float start = i * Turn / count + offset;
                var stone = Color.Lerp(tone, Limestone, 0.18f + 0.1f * Mathf.Sin(i * 23.7f));
                for (int j = 0; j < steps; j++)
                {
                    float a = start + j * Turn / 96 + (j == 0 ? 0.017f * S / outer : 0);
                    float b = start + (j + 1) * Turn / 96 - (j == steps - 1 ? 0.017f * S / outer : 0);
                    var p = Polar(a, outer, y);
                    var q = Polar(b, outer, y);
                    mesh.Quad(p, q, Polar(b, inner, y), Polar(a, inner, y), stone);
                    if (j == 0)
                    {
                        mesh.Quad(Polar(start, outer, 0.034f * S), p, Polar(a, inner, y),
                            Polar(start, inner, 0.034f * S), Slate);
                    }
                    if (j == steps - 1)
                    {
                        float end = start + Turn / count;
                        mesh.Quad(q, Polar(end, outer, 0.034f * S), Polar(end, inner, 0.034f * S),
                            Polar(b, inner, y), Basalt);
                    }
                }
            }
        }

        private static void Glyph(ArenaMesh mesh, float radius, float angle, Color color, bool diamond,
            float distance = 0.89f, float size = 1)
        {
            // Recessed bronze borders under the lit strokes.
            Vector3 Point(float x, float y, float height) => Polar(angle, (distance + y * size) * radius, height * S)
                + Polar(angle + Turn / 4, x * radius * size, 0);
            void Stroke(float x, float y, float u, float v, float width, float height, Color tone, float glow)
            {
                var delta = new Vector2(y - v, u - x).normalized * width;
                var left = Point(x, y, height);
                var right = Point(u, v, height);
                var across = Point(delta.x, delta.y, 0) - Point(0, 0, 0);
                mesh.Quad(left - across, left + across, right + across, right - across, tone, glow);
            }
            void Cut(float x, float y, float u, float v)
            {
                Stroke(x, y, u, v, 0.012f, 0.079f, Basalt, 0);
                Stroke(x, y, u, v, 0.006f, 0.088f, color, .25f);
            }
            Cut(-0.042f, 0, 0, 0.036f);
            Cut(0, 0.036f, 0.042f, 0);
            if (diamond)
            {
                Cut(-0.042f, 0, 0, -0.036f);
                Cut(0, -0.036f, 0.042f, 0);
            }
            else
                Cut(0, 0.03f, 0, -0.035f);
        }
    }
}
