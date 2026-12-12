using NntMoba.Simulation;
using UnityEngine;

namespace NntMoba.Client
{
    internal static class ArenaTraveller
    {
        private static readonly Color Coat = new Color32(38, 39, 62, 255);
        private static readonly Color Leather = new Color32(96, 49, 35, 255);
        private static readonly Color Hide = new Color32(182, 91, 38, 255);
        private static readonly Color Gold = new Color32(255, 197, 85, 255);
        private static readonly Color Bronze = new Color32(146, 81, 33, 255);
        private static readonly Color Skin = new Color32(221, 139, 87, 255);
        private static readonly Color Silver = new Color32(232, 240, 248, 255);
        private static readonly Color Ash = new Color32(102, 113, 141, 255);
        private const float TeamTint = -1f;

        // Build around the feet. Only the visual mesh is turned towards the near lane.
        private static readonly Quaternion Facing = Quaternion.Euler(0, -21, 0);
        public static Quaternion Forward => Facing * Quaternion.Euler(0, 180, 0);

        public static void Build(ArenaMesh mesh, FighterMove? pose = null)
        {
            // Short coat, belt and polished clasp.
            Carve(mesh, Coat, new Vector3(0, .32f, .11f), new Vector3(0, .66f, 0), .35f, .65f, .65f);
            Carve(mesh, Leather, new Vector3(0, .52f, 0), new Vector3(0, .99f, -.04f), .225f, .79f, 1.33f);
            Carve(mesh, Coat, new Vector3(0, .51f, 0), new Vector3(0, .63f, 0), .262f, .85f);
            Carve(mesh, Gold, new Vector3(0, .505f, -.22f), new Vector3(0, .639f, -.22f), .084f, .4f);
            Carve(mesh, Hide, new Vector3(-.21f, .6f, -.14f), new Vector3(.22f, .95f, -.24f), .052f);

            // A fan of pleats keeps the team colour visible at the gameplay angle.
            for (int i = -2; i <= 2; i++)
            {
                var hem = new Vector3(.25f * i - .16f, .39f + .067f * Mathf.Abs(i), .82f - .078f * i * i);
                var neck = new Vector3(.114f * i, .976f, .083f);
                Carve(mesh, Gold, hem, Vector3.Lerp(hem, neck, .1f), .151f, .39f);
                Carve(mesh, Color.white * (1f - Mathf.Abs(i) * .1f),
                    Vector3.Lerp(hem, neck, .055f), neck, .15f, .43f, .74f, TeamTint);
            }

            for (int side = -1; side <= 1; side += 2)
                Limbs(mesh, side, pose);

            Carve(mesh, Gold, new Vector3(0, .84f, 0), new Vector3(0, .93f, 0), .327f, .92f);
            Carve(mesh, Color.white, new Vector3(0, .87f, -.02f), new Vector3(0, 1.059f, .034f),
                .328f, .97f, 1.04f, TeamTint);
            Head(mesh);
        }

        private static void Limbs(ArenaMesh mesh, int side, FighterMove? pose)
        {
            var boot = new Vector3(.245f * side, 0, .136f * side);
            var knee = new Vector3(.185f * side, .316f, boot.z - .072f);
            var hip = new Vector3(.117f * side, .54f, 0);
            if (side == 1)
            {
                if (pose == FighterMove.LowKick || pose == FighterMove.Teep)
                {
                    float high = pose == FighterMove.Teep ? .33f : 0;
                    boot = new Vector3(.15f, .24f + high, -.98f);
                    knee = new Vector3(.21f, .44f + high * .55f, -.46f);
                }
                if (pose == FighterMove.Knee || pose == FighterMove.Pressure || pose == FighterMove.Dash)
                {
                    boot = new Vector3(.29f, .36f, -.28f);
                    knee = new Vector3(.17f, .74f, -.49f);
                }
            }
            Carve(mesh, Coat, knee, hip, .122f, 1, 1.18f);
            Carve(mesh, Leather, boot + Vector3.up * .048f, knee, .1f, 1, 1.28f);
            Carve(mesh, Bronze, Vector3.Lerp(boot, knee, .79f), knee, .141f);
            var sole = boot + new Vector3(.034f * side, 0, -.089f);
            Carve(mesh, Coat, sole, sole + Vector3.up * .064f, .124f, 1.72f);
            Carve(mesh, Hide, sole + Vector3.up * .042f, sole + Vector3.up * .152f, .123f, 1.71f, .79f);

            var shoulder = new Vector3(.365f * side, .92f, 0);
            var elbow = new Vector3(.52f * side, .69f, -.037f * side);
            var fist = new Vector3(.49f * side, .63f + .083f * side, -.337f - .123f * side);
            if (pose == FighterMove.Jab && side < 0 || pose == FighterMove.Straight && side > 0)
            {
                elbow = new Vector3(.38f * side, .89f, -.46f);
                fist = new Vector3(.22f * side, .9f, -.98f);
            }
            else if (pose == FighterMove.Drag && side == 1)
            {
                elbow = new Vector3(.53f, .83f, -.36f);
                fist = new Vector3(.28f, 1.02f, -.52f);
            }
            else if (pose == FighterMove.Elbow || pose == FighterMove.Finish)
            {
                elbow = new Vector3(.27f * side, .87f, side > 0 ? -.74f : -.33f);
                fist = new Vector3(-.1f * side, 1.01f, -.37f);
            }
            else if (pose == FighterMove.Clinch || pose == FighterMove.Throw || pose == FighterMove.Pressure)
            {
                elbow = new Vector3(.55f * side, .77f, -.47f);
                fist = new Vector3(.38f * side, 1.02f, -.83f);
            }
            else if (pose.HasValue)
            {
                elbow = new Vector3(.45f * side, .7f, -.23f);
                fist = new Vector3(.31f * side, .97f, -.44f);
            }
            Carve(mesh, Coat, elbow, shoulder, .123f, 1, 1.22f);
            Carve(mesh, Hide, elbow, fist, .115f, 1, .77f);
            Carve(mesh, Bronze, Vector3.Lerp(elbow, fist, .14f), Vector3.Lerp(elbow, fist, .83f), .131f, 1, .85f);
            Carve(mesh, Gold, Vector3.Lerp(elbow, fist, .66f), Vector3.Lerp(elbow, fist, .83f), .124f);
            Carve(mesh, Leather, fist - Vector3.up * .092f, fist + Vector3.up * .1f, .131f, 1.12f);

            // One broad brass pauldron and a lighter padded sleeve on the opposite side.
            var rise = new Vector3(-.033f * side, .093f, 0);
            Carve(mesh, Gold, shoulder - rise, shoulder, .211f, 1.18f);
            Carve(mesh, side < 0 ? Bronze : Color.white, shoulder - rise * .23f, shoulder + rise * 1.55f,
                .214f, 1.15f, .72f, side < 0 ? 0 : TeamTint);
            Carve(mesh, Gold, shoulder + rise * 1.38f, shoulder + rise * 1.72f, .107f, 1.25f, .8f);
            Carve(mesh, Coat, shoulder + rise * 1.68f, shoulder + rise * 1.96f, .052f, 1.42f);
        }

        private static void Head(ArenaMesh mesh)
        {
            // The face tilts up so the brow and beard remain distinct at the gameplay angle.
            var tilt = Quaternion.Euler(29, 0, 0);
            Vector3 Face(float x, float y, float z) =>
                new Vector3(0, 1.2f, -.097f) + tilt * new Vector3(x, y, z);

            Carve(mesh, Skin, Face(0, -.158f, 0), Face(0, .181f, 0), .218f, .94f, 1.06f);
            Carve(mesh, Ash, Face(0, -.267f, -.176f), Face(0, -.037f, -.074f), .072f, .9f, 2.72f);
            Carve(mesh, Silver, Face(0, -.29f, -.171f), Face(0, -.115f, -.187f), .023f, .65f, 4.67f);
            Carve(mesh, Skin, Face(0, -.049f, -.245f), Face(0, .055f, -.188f), .053f, .82f, .56f);
            for (int s = -1; s <= 1; s += 2)
            {
                Carve(mesh, Coat, Face(s * .046f, .028f, -.213f), Face(s * .139f, .04f, -.17f), .021f);
                Carve(mesh, Silver, Face(s * .026f, .054f, -.216f), Face(s * .179f, .112f, -.158f), .035f, 1, .49f);
                Carve(mesh, Silver, Face(s * .015f, -.064f, -.24f), Face(s * .17f, -.132f, -.217f), .046f, 1, .43f);
                Carve(mesh, Skin, Face(s * .213f, -.059f, .004f), Face(s * .239f, .054f, 0), .048f, 1.17f);
                Carve(mesh, Ash, Face(s * .201f, -.043f, -.105f), Face(s * .193f, .163f, .016f), .042f, 1.92f, 1.71f);
            }

            Carve(mesh, Ash, Face(0, .109f, .078f), Face(0, .225f, .072f), .258f, 1.11f, .89f);
            for (int i = -2; i <= 2; i++)
            {
                float rise = .192f - .018f * Mathf.Abs(i);
                var crest = Face(.091f * i, rise + .036f, .019f);
                var hair = i == 0 ? Color.white : Silver;
                var fringe = Face(.08f * i, rise - .053f, -.204f + .012f * Mathf.Abs(i));
                Carve(mesh, hair, fringe, crest, .061f, 1, 1.69f);
                Carve(mesh, hair, crest, Face(.091f * i - .066f, rise + .083f, .33f - .026f * i * i), .106f, 1, .065f);
            }

            var tip = Face(.313f, -.147f, -.426f);
            Carve(mesh, Silver, Face(.103f, -.103f, -.205f), tip, .018f);
            Carve(mesh, new Color32(255, 101, 23, 255), tip, Face(.335f, -.152f, -.449f),
                .019f, 1, .88f, 7);
        }

        // The source model is authored in small local units. Map its collar and
        // crown separately so the width of the stance is independent of height.
        private static Vector3 Proportion(Vector3 point)
        {
            // Source-space extrema of the beard and hair after the face tilt.
            const float collar = .993f, crown = 1.4904f;
            const float head = 1f / 5.2f;
            float fraction = point.y <= collar
                ? (1 - head) * point.y / collar
                : 1 - head + head * (point.y - collar) / (crown - collar);
            float width = 1.75f * Mathf.Lerp(1, 1.22f, Mathf.InverseLerp(collar, 1.16f, point.y));
            return new Vector3(point.x * width, fraction * (ArenaGreybox.PlayerHeight / Arena.Scale), point.z * width);
        }

        // Bevelled octagonal sections. The same winding is used for every limb and plate.
        private static void Carve(ArenaMesh mesh, Color colour, Vector3 start, Vector3 end, float radius,
            float depth = 1, float taper = 1, float glow = 0)
        {
            var rotation = Facing * Quaternion.FromToRotation(Vector3.up, end - start);
            start = Facing * start;
            end = Facing * end;
            var axis = end - start;
            var right = rotation * Vector3.right * radius;
            var forward = rotation * Vector3.forward * (radius * depth);
            Vector3 Rim(int i)
            {
                float angle = (i + .5f) * Mathf.PI / 4;
                return right * Mathf.Cos(angle) + forward * Mathf.Sin(angle);
            }
            var a = Rim(0);
            for (int i = 1; i <= 8; i++)
            {
                var b = Rim(i % 8);
                var loA = Proportion(start + .75f * a);
                var loB = Proportion(start + .75f * b);
                var midA = Proportion(start + axis * .19f + a);
                var midB = Proportion(start + axis * .19f + b);
                var hiA = Proportion(end - axis * .19f + a * taper);
                var hiB = Proportion(end - axis * .19f + b * taper);
                var capA = Proportion(end + a * (.68f * taper));
                var capB = Proportion(end + b * (.68f * taper));
                mesh.Tri(Proportion(start), loA, loB, colour, glow);
                mesh.Quad(loA, midA, midB, loB, colour, glow);
                mesh.Quad(midA, hiA, hiB, midB, colour, glow);
                mesh.Quad(hiA, capA, capB, hiB, colour, glow);
                mesh.Tri(Proportion(end), capB, capA, colour, glow);
                a = b;
            }
        }
    }
}
