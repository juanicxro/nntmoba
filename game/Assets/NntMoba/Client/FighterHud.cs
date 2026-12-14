using System;
using System.Collections.Generic;
using System.Globalization;
using NntMoba.Simulation;
using UnityEngine;
using static NntMoba.Simulation.MuayThaiFighterConfig;
using Mark = NntMoba.Client.FighterGlyphs.Mark;

namespace NntMoba.Client
{
    internal sealed partial class FighterHud : IDisposable
    {
        private struct Number
        {
            public ArenaPoint Point;
            public CombatTarget Target;
            public string Text, Caption;
            public Color Color;
            public float Age, Side, Offset;
            public int Size;
        }

        private readonly FighterState fighter;
        private readonly Camera camera;
        private readonly FighterView presentation;
        private readonly FighterGlyphs glyphs = new FighterGlyphs();
        private readonly List<Number> numbers = new List<Number>(16);
        private readonly Rect[] bodies;
        private readonly List<Rect> occupied = new List<Rect>(24);
        private readonly string[] dummyTitles;
        private GUIStyle text;
        private int sequence;
        public bool Help { get; set; }
        public ControlSettings Settings { get; } = ControlSettings.Load();

        private static readonly Color Ink = new Color32(13, 21, 32, 248);
        private static readonly Color Slate = new Color32(34, 49, 64, 255);
        private static readonly Color Edge = new Color32(89, 110, 120, 255);
        private static readonly Color Quiet = new Color32(174, 198, 210, 255);
        private static readonly Color Snow = new Color32(246, 249, 250, 255);
        private static readonly Color Green = new Color32(58, 210, 153, 255);
        private static readonly Color Blue = new Color32(72, 170, 240, 255);
        private static readonly Color Gold = new Color32(255, 196, 81, 255);
        private static readonly Color Coral = new Color32(245, 88, 82, 255);
        private static readonly Color Shade = new Color(0, .018f, .038f, .7f);
        private static readonly string[] Names = { "Teep", "Trago", "Cotovelo", "Tiger Knee" };
        private static readonly string[] Choices = { "Projeção", "Joelhadas", "Misericórdia" };
        private static readonly string[] Keys = { "Q", "W", "E", "R" };
        private static readonly string[] Guide =
        {
            "Botão direito   ·   Mover ou atacar um alvo",
            "Segure o botão direito para seguir o cursor",
            "A   ·   Mover e atacar no caminho",
            "Clique esquerdo   ·   Confirmar a mira",
            "Esc   ·   Cancelar mira ou abrir os controles",
            "S   ·   Parar movimento e ataques básicos",
            "Q   ·   Teep     W   ·   Trago     E   ·   Cotovelada",
            "R   ·   Avançar e escolher Q, W ou E em 1,5 s",
            "F3   ·   Sofrer dano de 40% da vida máxima",
            "F4   ·   Alternar a Lombra entre 0, 50 e 100",
            "F5   ·   Liberar as quatro habilidades",
            "F6   ·   Ligar ou desligar o atirador mais próximo"
        };

        private const float Width = 690, Height = 104;
        private float Scale => Mathf.Clamp(Mathf.Min(Screen.height / 970f, Screen.width / 1480f), .5f, 1.55f);
        private float W => Screen.width / Scale;
        private float H => Screen.height / Scale;
        private Rect Footer => new Rect((W - Width) / 2, H - Height - 18, Width, Height);
        private Rect GuideRect => new Rect(16, 14, fighter.Shooter != null ? 512 : 400,
            Help ? 42 + Instructions.Length * 26 : 30);
        private Rect MenuButton => new Rect(GuideRect.x+112, GuideRect.y, 151, 30);
        private Rect AimBanner => new Rect(Footer.x+56, Footer.y-32, Width-112, 29);

        public FighterHud(FighterState state, Camera view, FighterView presentation)
        {
            camera = view;
            fighter = state;
            bodies = new Rect[state.Targets.Count + 1];
            dummyTitles = new string[state.Targets.Count];
            for (int i = 0; i < dummyTitles.Length; i++) dummyTitles[i] = (i + 1).ToString("00");
            this.presentation = presentation;
            presentation.ImpactShown += Impact;
        }

        private Vector2 ToHud(Vector2 pixel) => new Vector2(pixel.x, Screen.height - pixel.y) / Scale;

        public bool ClickedMenu(Vector2 pixel) => MenuButton.Contains(ToHud(pixel));

        public bool Contains(Vector2 pixel, bool aiming)
        {
            var p = ToHud(pixel);
            var f = Footer;
            if (fighter.Clinched) f.yMin -= 32;
            var guide = GuideRect;
            if (fighter.IsNascimento && fighter.Targets[0].Concealed &&
                new Rect(guide.x+1, guide.yMax+4, 180, 24).Contains(p)) return true;
            return f.Contains(p) || guide.Contains(p) || (aiming && AimBanner.Contains(p));
        }

        private void Impact(CombatTarget target, HitKind kind, float value)
        {
            bool self = target == null;
            var n = new Number
            {
                Point = target?.Position ?? fighter.Position,
                Target = target,
                Text = Mathf.RoundToInt(value).ToString(),
                Size = 23, Side = (++sequence % 2 == 0 ? -1 : 1),
                Color = self ? new Color32(255, 142, 119, 255) : Snow
            };
            if (!self && ScreenPoint(presentation.DisplayPosition(target), 0, out var enemy) &&
                ScreenPoint(fighter.Position, 0, out var player) && Mathf.Abs(enemy.x - player.x) > 40)
                n.Side = Mathf.Sign(enemy.x - player.x);
            if (numbers.Count > 0 && numbers[numbers.Count - 1].Target == target && numbers[numbers.Count - 1].Age == 0)
                n.Side = -numbers[numbers.Count - 1].Side;
            if (fighter.IsNascimento && target != null) n.Side = DamageSide(target, n.Side);
            switch (kind)
            {
                case HitKind.Critical:
                    n.Size = 32; n.Caption = "CRÍTICO"; n.Color = new Color32(255, 139, 67, 255);
                    break;
                case HitKind.Burst:
                    n.Size = fighter.IsNascimento ? 29 : 34;
                    n.Caption = target != null && target.Health <= 0 ? "EXECUÇÃO" :
                        fighter.IsNascimento ? null : "IMPACTO";
                    n.Color = fighter.IsNascimento ? new Color32(255, 119, 98, 255) : Gold;
                    break;
                case HitKind.Immune:
                    n.Text = "IMUNE"; n.Color = Gold;
                    break;
                case HitKind.Protected:
                    n.Caption = "PROTEGIDO"; n.Color = new Color32(108, 233, 255, 255);
                    break;
                case HitKind.Clash:
                case HitKind.Wall:
                    n.Text = kind == HitKind.Wall ? "PAREDE" : "COLISÃO";
                    n.Size = 17; n.Color = Gold;
                    break;
            }
            numbers.Add(n);
        }

        public void Step(float dt)
        {
            for (int i = numbers.Count - 1; i >= 0; i--)
            {
                var n = numbers[i];
                n.Age += dt;
                if (n.Age >= .92f) numbers.RemoveAt(i);
                else numbers[i] = n;
            }
        }

        public void Draw(Vector3? throwTip, Command? aim, bool menuOpen, Vector2 pixel)
        {
            text ??= new GUIStyle(GUI.skin.label)
            {
                alignment = TextAnchor.MiddleCenter, fontStyle = FontStyle.Bold,
                padding = new RectOffset(), margin = new RectOffset(), wordWrap = false
            };
            var previous = GUI.matrix;
            float scale = Scale;
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale, scale, 1));
            try
            {
                DrawOverheads();
                if (throwTip.HasValue)
                {
                    Vector3 tip = camera.WorldToScreenPoint(throwTip.Value);
                    occupied.Add(new Rect(tip.x/scale - 44, (Screen.height-tip.y)/scale - 44, 88, 88));
                }
                DrawNumbers();
                DrawFooter(aim);
                DrawGuide(!menuOpen && ClickedMenu(pixel));
                DrawSwitch(!menuOpen && ClickedSwitch(pixel));
                if (menuOpen) DrawControls(pixel);
            }
            finally { GUI.matrix = previous; }
        }

        private void DrawGuide(bool hover)
        {
            var r = GuideRect;
            Panel(r, Edge);
            Label(r.x+9, r.y+3, 28, 24, "F1", 13, Gold);
            Label(r.x+39, r.y+3, 67, 24, "TREINO", 13, Snow);
            Box(r.x+110, r.y+8, 1, 14, Edge);
            if (hover) Box(r.x+115, r.y+3, 144, 24, Slate, 5);
            Label(r.x+117, r.y+3, 38, 24, "ESC", 13, Gold);
            Label(r.x+154, r.y+3, 104, 24, "CONTROLES", 13, Snow);
            if (fighter.Shooter != null)
                Label(r.x+398, r.y+3, 108, 24, "F6   •   ATIVO", 12, Coral);
            if (fighter.IsNascimento && fighter.Targets[0].Concealed)
            {
                Box(r.x+1, r.yMax+4, 180, 24, Ink, 4);
                Label(r.x+5, r.yMax+4, 172, 24, fighter.Targets[0].Visible ?
                    "F8    ·    01 REVELADO" : "F8    ·    01 OCULTO", 12, Coral);
            }
            if (!Help) return;
            for (int i = 0; i < Instructions.Length; i++)
                Label(r.x+15, r.y+34+i*26, 370, 24, Instructions[i], 13, i < 8 ? Snow : Quiet, TextAnchor.MiddleLeft);
        }

        private void DrawFooter(Command? aim)
        {
            var r = Footer;
            float x = r.x, y = r.y;
            bool clinch = fighter.Clinched;
            bool gold = fighter.Heated || clinch;
            Panel(r, gold ? Gold : Edge);
            Icon(x+12, y+10, 36, fighter.IsNascimento ? Mark.Wolf : Mark.Tiger, fighter.IsNascimento ? Coral : Gold);
            Label(x+55, y+13, 160, 21, fighter.IsNascimento ? "NASCIMENTO" : "TIGRE NA BRASA",
                16, Snow, TextAnchor.MiddleLeft);
            string state = fighter.IsNascimento ? fighter.RoarLeft > 0 ? "RUGIDO" :
                fighter.IsWorgen ? "WORGEN" : "HUMANO" : clinch ? "CLÍNCHE" : fighter.Shield > 0 ? "ESCUDO" :
                fighter.RegenLeft > 0 ? "DEFESA" : fighter.Heated ? "AQUECIDO" :
                fighter.InCombat ? "EM COMBATE" : "TREINO";
            Label(x+203, y+13, 94, 21, state, 11, fighter.IsWorgen ? Coral : gold ? Gold : Quiet, TextAnchor.MiddleRight);
            Vitals(x+17, y+51, 279, 15, true);
            if (clinch)
            {
                Box(x+1, y-27, Width-2, 26, Ink, 5);
                Box(x+7, y-11, Width-14, 6, Slate, 2);
                Box(x+7, y-11, (Width-14)*fighter.ClinchLeft/ClinchDuration, 6, Gold, 2);
                Label(x, y-28, Width, 16, aim.HasValue ? AimHint(aim.Value) : "CLÍNCHE    /    ESCOLHA UM GOLPE", 11, Gold);
            }
            else if (aim.HasValue)
            {
                var b = AimBanner;
                Box(b.x, b.y, b.width, b.height, Ink, 6);
                Label(b.x, b.y, b.width, b.height, AimHint(aim.Value), 13,
                    aim == Command.AttackMove ? Coral : gold ? Gold : Snow);
            }
            for (int i = 0; i < 4; i++)
            {
                float left = x+312+i*93;
                if (clinch && i == 3)
                {
                    Box(left, y+10, 85, 83, new Color32(66, 48, 30, 255), 6);
                    Label(left, y+18, 85, 40, Seconds(fighter.ClinchLeft), 31, Gold);
                    Label(left, y+60, 85, 25, "SEGUNDOS", 10, Snow);
                    continue;
                }
                float cd = clinch ? 0 : fighter.Cooldown((Skill)i);
                var outline = aim == (Command)i ? Snow : gold ? Gold : cd > 0 ? Slate : Edge;
                Box(left, y+10, 85, 83, outline, 6);
                Box(left+1.5f, y+11.5f, 82, 80, gold ? new Color32(54, 41, 26, 255) : Slate, 5);
                var mark = clinch ? (Mark)((int)Mark.Throw + i) : SlotIcon(i);
                Icon(left+26, y+15, 33, mark, cd > 0 ? Edge : fighter.IsWorgen ? Coral : gold ? Gold : Snow);
                if (cd > 0)
                {
                    Box(left+2, y+12, 81, 78, new Color(0, .025f, .055f, .65f), 4);
                    Label(left, y+15, 85, 34, Seconds(cd), 22, Snow);
                }
                Label(left+3, y+13, 20, 20, Keys[i], 14, gold ? Gold : Quiet);
                var mode = ControlSettings.IsInstant((Skill)i, fighter) ? CastMode.QuickCast : Settings[(Skill)i];
                Box(left+31, y+50, 23, 15, ModeColor(mode), 4);
                Label(left+31, y+49, 23, 16, Letters[(int)mode], 11, Ink);
                Label(left, y+65, 85, 23, clinch ? Choices[i] : SlotNames[i], 13, cd > 0 ? Quiet : Snow);
            }
        }

        private string AimHint(Command command)
        {
            if (command == Command.AttackMove) return "A-MOVE    ·    Clique esquerdo confirma    ·    RMB ou Esc cancela";
            bool normal = Settings[(Skill)command] == CastMode.Normal;
            if (fighter.IsCharging)
                return normal ? "Perfurante    ·    Clique esquerdo para disparar    ·    Esc cancela" :
                    "Perfurante    ·    Solte Q ou clique para disparar    ·    Esc cancela";
            var name = fighter.Clinched ? Choices[0] : SlotNames[(int)command];
            var action = normal ? "Clique esquerdo" : "Solte " + Keys[(int)command];
            return name + "    ·    " + action + " para lançar    ·    RMB ou Esc cancela";
        }

        private static string Seconds(float seconds) =>
            (Mathf.Ceil(seconds * 10) / 10).ToString("0.0", CultureInfo.InvariantCulture).Replace('.', ',');

        private void Vitals(float x, float y, float width, float height, bool large)
        {
            float hp = fighter.Health / fighter.HealthCap;
            float resource = fighter.Lombra / MaxLombra;
            float row = y + height + (large ? 7 : 3);
            Bar(x, y, width, height, hp, Green);
            if (fighter.Shield > 0)
                Box(x, y, width * fighter.Shield / MaxHealth, height, new Color32(180, 246, 255, 240), 1);
            if (fighter.IsNascimento)
            {
                DrawNascimentoBars(x, row, width, height, large);
                if (large) Value(y, "VIDA", $"{Mathf.CeilToInt(fighter.Health)} / {fighter.HealthCap:0}");
                return;
            }
            Bar(x, row, width, height, resource, fighter.Heated ? Gold : Blue);
            float threshold = x + width * Hot / MaxLombra;
            Box(threshold-1.5f, row-2, 3, height+4, Ink);
            Box(threshold-.5f, row-2, 1, height+4, Color.white);
            if (!large) return;
            void Value(float yy, string title, string amount)
            {
                Shadow(x+6, yy-1, width-12, height+2, title, 11, Snow, TextAnchor.MiddleLeft);
                Shadow(x+6, yy-1, width-12, height+2, amount, 12, Snow, TextAnchor.MiddleRight);
            }
            Value(y, "VIDA", $"{Mathf.CeilToInt(fighter.Health)} / {MaxHealth:0}");
            Value(row, "LOMBRA", $"{Mathf.FloorToInt(fighter.Lombra)} / {MaxLombra:0}");
        }

        private void DrawOverheads()
        {
            occupied.Clear();
            for (int i = 0; i < bodies.Length; i++)
            {
                var p = i == 0 ? fighter.Position : presentation.DisplayPosition(fighter.Targets[i-1]);
                float height = i == 0 ? ArenaGreybox.PlayerHeight : FighterView.DummyHeight;
                if (i == 0 && fighter.IsWorgen) height *= 1.25f;
                if (i == 0 && fighter.Dashing && !fighter.IsNascimento) height += 1.5f * Arena.Scale;
                bodies[i] = default;
                if (i > 0 && !fighter.Targets[i-1].Visible) continue;
                if (!ScreenPoint(p, height, out var point)) continue;
                var foot = ArenaProjection.ToWorld(p, 0);
                float bottom = (Screen.height - camera.WorldToScreenPoint(foot).y) / Scale;
                float radius = camera.WorldToScreenPoint(foot + camera.transform.right * Arena.MarkerRadius).x / Scale - point.x;
                bodies[i] = new Rect(point.x - radius, point.y - 11, 2 * radius, bottom - point.y + 18);
                occupied.Add(bodies[i]);
            }
            for (int i = 0; i < bodies.Length; i++)
            {
                var target = i == 0 ? null : fighter.Targets[i-1];
                var body = bodies[i];
                if (body.width <= 0) continue;
                float width = i == 0 ? 127 : 104;
                var box = new Rect(Mathf.Clamp(body.center.x - width / 2, 5, W - width - 5),
                    Mathf.Max(7, body.yMin - 43), width, 40);
                // Keep each bar close to its owner. Allow a small lateral shift
                // before stacking, especially when the player stands behind a bag.
                for (int attempt = 0; attempt < occupied.Count; attempt++)
                {
                    int check = 0;
                    while (check < occupied.Count && !box.Overlaps(occupied[check])) check++;
                    if (check == occupied.Count) break;
                    var other = occupied[check];
                    var right = FreeSpace(box, 1);
                    var left = FreeSpace(box, -1);
                    var nearest = right.x - box.x <= box.x - left.x ? right : left;
                    if (nearest.xMin > 4 && nearest.xMax < W-4 && Mathf.Abs(nearest.x - box.x) < width * .48f)
                    {
                        box = nearest;
                        break;
                    }
                    box.y = other.yMin - box.height - 3;
                    if (box.y < 5)
                    {
                        box.y = 6;
                        box.x = other.xMax + width + 6 < W ? other.xMax + 4 : other.xMin - width - 4;
                    }
                }
                occupied.Add(box);
                float x = box.x, y = box.y + 18;
                if (target == null)
                {
                    Box(x, y, width, 22, Ink, 4);
                    Vitals(x+3, y+3, width-6, 6.5f, false);
                    if (!fighter.Clinched && (fighter.Shield > 0 || fighter.RegenLeft > 0))
                    {
                        string status = fighter.Shield > 0 ?
                            $"ESCUDO  {fighter.Shield:0}" : $"DEFESA  {DamageReduction * 100:0}%";
                        Shadow(x, y-20, width, 20, status, 13, Snow);
                    }
                    continue;
                }

                bool shooter = target == fighter.Shooter;
                bool selected = target == fighter.AttackTarget;
                if (selected || shooter) Box(x-1, y-1, width+2, 23, selected ? Gold : Coral, 4);
                Box(x, y, width, 21, Ink, 3);
                Label(x+1, y, 24, 20, dummyTitles[i-1], 12, shooter ? Gold : Snow);
                Bar(x+25, y+4, width-29, 13, target.Health / target.MaxHealth, Coral);
                Shadow(x+25, y+2, width-29, 16, Mathf.CeilToInt(target.Health).ToString(), 11, Snow);
                string tag = target.Clinched ? "CLINCH" :
                    target.Health <= 0 ? target.RecoveryLocked ? "F6  •  PAUSA" : $"VOLTA  {Seconds(target.Recovery)}" :
                    presentation.ShowStun(target) ? "STUN" : target.MiniRemaining > 0 ? "MINI-STUN" :
                    fighter.IsNascimento && NascimentoTag(target) is string statusTag ? statusTag :
                    target.Slow > 0 ? $"SLOW  {Mathf.CeilToInt(target.Slow * 100)}%" :
                    shooter ? "F6  •  ATIVO" : null;
                if (tag != null)
                    Shadow(x-8, y-20, width+16, 20, tag, 13, fighter.IsNascimento ? Snow :
                        target.Slow > 0 && target.CanAct ? Snow : Gold);
            }
        }

        private bool ScreenPoint(ArenaPoint p, float height, out Vector2 point)
        {
            var floor = ArenaProjection.ToWorld(p, 0);
            var foot = camera.WorldToScreenPoint(floor);
            var head = camera.WorldToScreenPoint(floor + Vector3.up * height);
            point = new Vector2(foot.x, Screen.height - head.y) / Scale;
            return foot.z > 0 && point.x > 0 && point.x < W && foot.y <= Screen.height && head.y > 0;
        }

        private Rect FreeSpace(Rect span, float direction)
        {
            // Every move clears one rectangle in a single direction.
            for (int pass = 0; pass < occupied.Count; pass++)
            {
                int i = 0;
                while (i < occupied.Count && !span.Overlaps(occupied[i])) i++;
                if (i == occupied.Count) break;
                var obstacle = occupied[i];
                span.x = direction > 0 ? obstacle.xMax + 5 : obstacle.xMin - span.width - 5;
            }
            return span;
        }

        private void DrawNumbers()
        {
            for (int i = 0; i < numbers.Count; i++)
            {
                var n = numbers[i];
                if (n.Target != null && !n.Target.Visible) continue;
                if (!ScreenPoint(n.Target == null ? n.Point : presentation.DisplayPosition(n.Target), ArenaGreybox.PlayerHeight, out var p)) continue;
                var color = n.Color;
                color.a = Mathf.Clamp01((.92f - n.Age) * 5);
                float y = p.y + 32 - 88 * n.Age;
                int size = n.Size + Mathf.RoundToInt(6 * Mathf.Clamp01(1 - n.Age * 6));
                float half = Mathf.Max(n.Caption == null ? 0 : 46, n.Text.Length * size * .36f + 4);
                float x = p.x + n.Side * (69 + 28 * n.Age + n.Offset);
                float top = n.Caption == null ? 20 : 37;
                var span = new Rect(x-half, y-top, 2*half, top+22);
                var free = FreeSpace(span, n.Side);
                if (fighter.IsNascimento)
                {
                    // Moving a group with R changes screen neighbours every frame.
                    // Stack successive hits locally instead of accumulating that drift.
                    if (Mathf.Abs(free.x - span.x) > 55)
                    {
                        var below = span;
                        below.y += span.height + 3;
                        var row = FreeSpace(below, n.Side);
                        if (row.yMax < Footer.yMin && Mathf.Abs(row.x - span.x) < Mathf.Abs(free.x - span.x))
                        {
                            y += row.y - span.y;
                            free = row;
                        }
                    }
                }
                else
                {
                    n.Offset += Mathf.Abs(free.x - span.x);
                    numbers[i] = n;
                }
                occupied.Add(free);
                x = Mathf.Clamp(free.center.x, half, W - half);
                Shadow(x-68, y-22, 136, 44, n.Text, size, color);
                if (n.Caption != null)
                    Shadow(x-68, y-36, 136, 18, n.Caption, 11, color);
            }
        }

        private void Icon(float x, float y, float size, Mark mark, Color color)
        {
            GUI.DrawTexture(new Rect(x, y, size, size), glyphs[mark], ScaleMode.StretchToFill, true, 0, color, 0, 0);
        }

        private static void Box(float x, float y, float w, float h, Color color, float radius = 0)
        {
            if (w <= 0 || h <= 0) return;
            GUI.DrawTexture(new Rect(x, y, w, h), Texture2D.whiteTexture, ScaleMode.StretchToFill,
                true, 0, color, 0, radius);
        }

        private static void Panel(Rect r, Color border)
        {
            Box(r.x-2, r.y+3, r.width+4, r.height+2, Shade, 10);
            Box(r.x, r.y, r.width, r.height, border, 9);
            Box(r.x+1, r.y+1, r.width-2, r.height-2, Ink, 8);
        }

        private static void Bar(float x, float y, float width, float height, float fraction, Color color)
        {
            Box(x, y, width, height, Slate, 2);
            float filled = width * Mathf.Clamp01(fraction);
            Box(x, y, filled, height, color, 2);
            Box(x, y, filled, 1, new Color(1, 1, 1, .35f));
        }

        private void Shadow(float x, float y, float w, float h, string value, int size, Color color,
            TextAnchor align = TextAnchor.MiddleCenter)
        {
            var shadow = new Color(.02f, .03f, .06f, color.a);
            Label(x+1, y+1, w, h, value, size, shadow, align);
            Label(x-1, y, w, h, value, size, shadow, align);
            Label(x, y, w, h, value, size, color, align);
        }

        private void Label(float x, float y, float w, float h, string value, int size, Color color,
            TextAnchor align = TextAnchor.MiddleCenter)
        {
            text.normal.textColor = color;
            text.fontSize = size;
            text.alignment = align;
            GUI.Label(new Rect(x, y, w, h), value, text);
        }

        public void Dispose()
        {
            presentation.ImpactShown -= Impact;
            glyphs.Dispose();
        }
    }
}
