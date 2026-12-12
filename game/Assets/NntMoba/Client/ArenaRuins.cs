using NntMoba.Simulation;
using UnityEngine;
using Random = System.Random;

namespace NntMoba.Client
{
    // All coordinates are local to an existing solid. Only the renderer uses this geometry.
    internal static class ArenaRuins
    {
        private const float S = Arena.Scale;
        private static readonly Color Mortar = new Color32(51, 64, 76, 255);
        private static readonly Color Granite = new Color32(95, 110, 127, 255);
        private static readonly Color Slate = new Color32(87, 116, 130, 255);
        private static readonly Color Limestone = new Color32(185, 175, 152, 255);
        private static readonly Color Moss = new Color32(44, 103, 59, 255);
        private static readonly Color Lichen = new Color32(158, 191, 66, 255);

        public static void Build(ArenaMesh mesh, ArenaBlock block, int seed)
        {
            var random = new Random(seed);
            bool rim = block.Kind == BlockKind.Boundary;
            float w = block.Width, d = block.Depth, h = block.Height;

            // Recess the dark backing behind the open joints of the staggered courses.
            Stone(mesh, random, Vector3.zero, w - .26f * S, d - .26f * S, h * .78f, Mortar, false);
            int courses = rim ? 2 : 3;
            for (int row = 0; row < courses; row++)
            {
                float bottom = h * row / courses;
                bool crown = row == courses - 1;
                float span = (rim ? 4.8f : crown ? 2.45f : 3.3f) * S;
                int rows = Mathf.Max(1, Mathf.RoundToInt(d / span * Range(random, .7f, 1.12f)));
                float z = -d / 2;
                for (int j = 0; j < rows; j++)
                {
                    float nextZ = Cut(random, j + 1, rows, d);
                    int columns = Mathf.Max(1, Mathf.RoundToInt(w / span * Range(random, .63f, 1.17f)));
                    float x = -w / 2;
                    for (int i = 0; i < columns; i++)
                    {
                        float nextX = Cut(random, i + 1, columns, w);
                        bool outside = i == 0 || i == columns - 1 || j == 0 || j == rows - 1;
                        if (crown || outside)
                        {
                            float joint = Range(random, .022f, .085f) * S;
                            float width = nextX - x - joint, depth = nextZ - z - joint;
                            var foot = new Vector3((x + nextX) * .5f, bottom, (z + nextZ) * .5f);
                            float height = h / courses;
                            bool overgrown = crown && !rim && random.Next(3) == 0;
                            bool front = crown && j == 0 && !rim && random.Next(3) != 0;
                            // Keep one intact capstone at collider height on every ruin.
                            if (crown && (i != 0 || j != rows - 1))
                                height *= overgrown ? .56f : Range(random, .65f, front ? .76f : 1f);
                            var tone = crown ? Color.Lerp(Slate, Limestone, Range(random, .07f, .93f))
                                : Color.Lerp(Granite, Slate, Range(random, .1f, .8f));
                            Stone(mesh, random, foot, width, depth, height, tone, crown, overgrown, front);
                        }
                        x = nextX;
                    }
                    z = nextZ;
                }
            }

            Fringe(mesh, random, Vector3.back, d / 2, w, rim);
            Fringe(mesh, random, Vector3.forward, d / 2, w, rim);
            Fringe(mesh, random, Vector3.left, w / 2, d, rim);
            Fringe(mesh, random, Vector3.right, w / 2, d, rim);
        }

        public static void Undergrowth(ArenaMesh mesh, Vector3 point, int seed, float size) =>
            ArenaFoliage.Rosette(mesh, new Random(seed), point, size);

        private static float Range(Random random, float a, float b) =>
            Mathf.Lerp(a, b, (float)random.NextDouble());

        private static float Cut(Random random, int index, int count, float length) =>
            index == count ? length / 2 : length * ((index + Range(random, -.29f, .29f)) / count - .5f);

        // Corner cuts are independent. The upper ring is inset again to catch the sun.
        private static void Stone(ArenaMesh mesh, Random random, Vector3 foot, float width,
            float depth, float height, Color tone, bool crown, bool overgrown = false, bool front = false)
        {
            float radius = Mathf.Min(width, depth) * .5f;
            float chip = Mathf.Min(radius * .72f, height * 1.17f);
            float bevel = Mathf.Min(chip * .39f, .19f * S);
            var rim = new Vector3[8];
            for (int i = 0; i < 4; i++)
            {
                float x = i < 2 ? -1 : 1, z = i == 0 || i == 3 ? -1 : 1;
                var corner = new Vector3(x * width / 2, 0, z * depth / 2);
                int n = 2 * i + (i & 1);
                rim[n] = corner - Vector3.right * (x * Range(random, .19f, 1) * chip);
                rim[n ^ 1] = corner - Vector3.forward * (z * Range(random, .19f, 1) * chip);
            }
            var top = foot + Vector3.up * height;
            var center = top + new Vector3(width * Range(random, -.13f, .13f), 0, depth * Range(random, -.13f, .13f));
            var cap = new Vector3[8];
            bool carved = crown && !overgrown && random.Next(11) == 0;
            int fracture = crown && !carved && random.Next(4) != 0 ? 1 + 2 * random.Next(4) : -1;
            for (int i = 0; i < 8; i++)
            {
                // The split side of an eroded block sinks and exposes a wider vein.
                float drop = crown && !carved ? Range(random, .02f, .21f) * height : 0;
                float inset = bevel;
                if (i == fracture)
                {
                    drop += .14f * height;
                    inset *= 1.18f;
                }
                var slope = new Vector3(1 - 2 * inset / width, 1, 1 - 2 * inset / depth);
                cap[i] = top + Vector3.Scale(rim[i], slope) - Vector3.up * drop;
            }
            for (int i = 0; i < 8; i++)
            {
                int next = (i + 1) % 8;
                Vector3 a = rim[i], b = rim[next];
                Vector3 r = cap[i], t = cap[next];
                Vector3 p = top + a, q = top + b;
                p.y = r.y - bevel;
                q.y = t.y - bevel;
                var face = Color.Lerp(Mortar, tone, Range(random, .48f, .81f));
                mesh.Quad(foot + a, foot + b, q, p, face);
                mesh.Quad(p, q, t, r, Color.Lerp(tone, Limestone, Range(random, .08f, .57f)));
                var mineral = i == fracture ? Granite : i % 3 == 0 ? Slate : Limestone;
                var paint = crown ? Color.Lerp(tone, mineral, Range(random, .03f, .23f)) : face;
                mesh.Tri(center, r, t, paint);
                if (i == fracture)
                    Crack(mesh, center, r, t);
            }
            if (!crown) return;
            if (carved)
                Carving(mesh, top, radius);
            if (overgrown)
            {
                int i = random.Next(8);
                var p = Vector3.Lerp(center, cap[i], .67f);
                float size = Mathf.Min(radius * .46f, .53f * S);
                MossPatch(mesh, random, p, size);
                MossPatch(mesh, random, Vector3.Lerp(center, cap[(i + 1) % 8], .87f), size * .71f);
                ArenaFoliage.Rosette(mesh, random, p, size * 1.28f);
            }
            if (front && !carved)
            {
                var lip = top + Vector3.back * (depth / 2);
                lip.y = (cap[0].y + cap[7].y) * .5f;
                Ivy(mesh, random, lip, width);
            }
        }

        private static void Crack(ArenaMesh mesh, Vector3 center, Vector3 left, Vector3 right)
        {
            // Construct the crack in the plane of this particular chipped face.
            Vector3 Point(float across, float length) =>
                Vector3.Lerp(center, Vector3.Lerp(left, right, across), length) + Vector3.up * (.008f * S);
            var a = Point(.45f, 1);
            var b = Point(.37f, .74f);
            var c = Point(.53f, .56f);
            var width = Vector3.ClampMagnitude((right - left) * .14f, .08f * S);
            mesh.Quad(b, a, a + width, b + width * .52f, Mortar);
            mesh.Quad(c, b, b + width * .52f, c + width * .35f, Mortar);
            mesh.Tri(Point(.24f, .19f), c, c + width * .35f, Mortar);
            mesh.Tri(b, Point(.02f, .48f), Point(.19f, .65f), Granite);
            mesh.Tri(b + width * .52f, a + width, a + width * 1.47f, Limestone);
        }

        private static void Carving(ArenaMesh mesh, Vector3 top, float radius)
        {
            var center = top + Vector3.up * (.009f * S);
            Vector3 v = Vector3.forward * (.59f * radius);
            for (int i = 0; i < 4; i++)
            {
                Vector3 next = Vector3.Cross(Vector3.up, v);
                mesh.Quad(center + v, center + next, center + next * .79f, center + v * .79f, Granite);
                mesh.Quad(center + v * .52f, center + next * .52f, center + next * .4f, center + v * .4f, Limestone);
                v = next;
            }
        }

        private static void MossPatch(ArenaMesh mesh, Random random, Vector3 p, float size)
        {
            // Dark undercut with a tufted, sunlit dome. Vary the thickness along the lip.
            var tint = Color.Lerp(Moss, Lichen, Range(random, .26f, .75f));
            var start = Vector3.right * size;
            var edge = start;
            var rise = Vector3.up * (.26f * size);
            var a = p + edge * .64f + rise;
            var low = p - Vector3.up * (.19f * size);
            for (int i = 1; i <= 8; i++)
            {
                float angle = i * Mathf.PI / 4;
                Vector3 next = i == 8 ? start : new Vector3(Mathf.Cos(angle), 0, -.88f * Mathf.Sin(angle))
                    * (size * Range(random, .73f, 1.26f));
                var b = p + next * .64f + rise * (i == 8 ? 1 : Range(random, .65f, 1.2f));
                mesh.Quad(low + edge, low + next, b, a, Color.Lerp(Moss, tint, Range(random, .02f, .49f)));
                mesh.Tri(p + rise * 1.54f, a, b, Color.Lerp(tint, Lichen, Range(random, .02f, .49f)));
                edge = next;
                a = b;
            }
        }

        private static void Ivy(ArenaMesh mesh, Random random, Vector3 lip, float width)
        {
            float size = Mathf.Min(width * .48f, 1.08f * S);
            int stems = random.Next(2, 5);
            lip += Vector3.right * (Range(random, -.19f, .19f) * width);
            for (int i = 0; i < stems; i++)
            {
                float x = i / (stems - 1f) - .5f;
                var origin = lip + Vector3.right * (x * size);
                float length = lip.y * Range(random, .23f, .89f);
                var root = origin + new Vector3(0, Range(random, -.13f, -.1f), .12f) * S;
                MossPatch(mesh, random, root, size * Range(random, .4f, .61f));
                if (i == 0 || random.Next(5) == 0)
                    ArenaFoliage.Rosette(mesh, random, root, size * .49f);
                ArenaFoliage.Vine(mesh, random, origin + Vector3.back * (.09f * S), length, size);
            }
        }

        private static void Fringe(ArenaMesh mesh, Random random, Vector3 outward, float depth, float length, bool rim)
        {
            Vector3 along = Vector3.Cross(Vector3.up, outward);
            float advance = rim ? 4.1f : 1.28f;
            for (float t = -length / 2 + .1f * S; t < length / 2; t += advance * S * Range(random, .47f, 1.58f))
            {
                var p = along * t + outward * (depth + .19f * S);
                float size = Range(random, .88f, 1.95f) * S;
                ArenaFoliage.Rosette(mesh, random, p, size);
                if (rim) continue;
                var pebble = p + outward * Range(random, .12f, .33f) * S;
                if (random.Next(3) == 0)
                    ArenaFoliage.Fern(mesh, random, p, size);
                int count = random.Next(1, 4);
                for (int i = 0; i < count; i++)
                {
                    float radius = Range(random, .1f, .36f) * S;
                    pebble += along * (radius * 1.1f);
                    Pebble(mesh, random, pebble, radius);
                }
            }
        }

        private static void Pebble(ArenaMesh mesh, Random random, Vector3 p, float radius)
        {
            var tone = Color.Lerp(Granite, Limestone, Range(random, .12f, .66f));
            var peak = p + new Vector3(.22f, Range(random, .58f, 1f), -.12f) * radius;
            var start = Vector3.right * radius;
            var edge = start;
            for (int i = 1; i <= 6; i++)
            {
                float a = i * Mathf.PI / 3;
                var next = i == 6 ? start : new Vector3(Mathf.Cos(a), 0, -Mathf.Sin(a))
                    * (radius * Range(random, .58f, 1.1f));
                var shoulder = Vector3.up * (radius * .32f);
                mesh.Quad(p + edge, p + next, p + next + shoulder, p + edge + shoulder,
                    Color.Lerp(tone, Mortar, .34f));
                mesh.Tri(peak, p + edge + shoulder, p + next + shoulder, tone);
                edge = next;
            }
        }
    }
}
