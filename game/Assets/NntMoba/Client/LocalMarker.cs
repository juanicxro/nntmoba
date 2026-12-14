using NntMoba.Simulation;
using UnityEngine;
using UnityEngine.Rendering;

namespace NntMoba.Client
{
    public sealed class LocalMarker : MonoBehaviour
    {
        internal TigreAvatar Character { get; private set; }
        internal NascimentoAvatar Nascimento { get; private set; }
        internal bool Tracked { get; private set; }

#if !UNITY_SERVER || UNITY_EDITOR
        [SerializeField] private ArenaInput input = null;
        [SerializeField] private TigreAvatar characterPrefab;
        [SerializeField] private NascimentoAvatar nascimentoPrefab;
        private Mesh ring;
        private TrainingArena training;
        public FighterState Fighter => training?.State;

        private void Awake()
        {
            var mesh = new ArenaMesh();
            const int sides = 80;
            for (int i = 0; i < sides; ++i)
            {
                Vector3 Point(int index, float radius)
                {
                    float angle = index * (2 * Mathf.PI / sides);
                    return new Vector3(Mathf.Sin(angle) * radius, .115f, Mathf.Cos(angle) * radius);
                }
                mesh.Quad(Point(i, 1.13f), Point(i, 1.19f), Point(i+1, 1.19f), Point(i+1, 1.13f), Color.white, -2);
            }
            // Keep the original simulation and snapshot pivot 0.35 units above the floor.
            transform.localScale = Vector3.one * Arena.Scale;
            ring = mesh.Bake("Selection", -.35f / Arena.Scale);
            GetComponent<MeshFilter>().sharedMesh = ring;
            GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;

            // A second network player may be cloned from an already initialized template.
            Character = GetComponentInChildren<TigreAvatar>(true);
            if (Character == null)
                Character = Instantiate(characterPrefab, transform, false);
        }

        // DirectSession disables the local template before Start. Network
        // replicas and dedicated servers never start the training sandbox.
        private void Start()
        {
            if (!gameObject.scene.isLoaded) return;
            var args = System.Environment.GetCommandLineArgs();
            int index = System.Array.IndexOf(args, "-champion");
            bool startNascimento = index >= 0 && index + 1 < args.Length &&
                string.Equals(args[index + 1], "nascimento", System.StringComparison.OrdinalIgnoreCase);
            StartTraining(startNascimento ? FighterKind.Nascimento : FighterKind.Tigre);
        }

        private void StartTraining(FighterKind kind)
        {
            training?.Dispose();
            bool alternate = kind == FighterKind.Nascimento;
            Character.gameObject.SetActive(!alternate);
            if (alternate && Nascimento == null) Nascimento = Instantiate(nascimentoPrefab, transform, false);
            if (Nascimento != null) Nascimento.gameObject.SetActive(alternate);
            var marker = new MarkerState(new ArenaPoint(-Arena.SpawnOffset, 0));
            transform.position = ArenaProjection.ToWorld(marker.Position, .35f);
            training = new TrainingArena(this, marker, input, kind);
        }

        private void Update()
        {
            if (training == null) return;
            training.Step(Time.deltaTime);
            if (training.SwitchRequested)
                StartTraining(Fighter.IsNascimento ? FighterKind.Tigre : FighterKind.Nascimento);
        }

        private void OnGUI()
        {
            if (Event.current.type == EventType.Repaint) training?.Draw();
        }

        private void OnDestroy()
        {
            training?.Dispose();
            Destroy(ring);
        }
#endif

        internal void ShowSilhouette(bool visible)
        {
            Tracked = visible;
            if (Character != null && Character.isActiveAndEnabled) Character.Appearance();
            if (Nascimento != null && Nascimento.isActiveAndEnabled) Nascimento.Appearance();
        }

        public void PresentSnapshot(Vector3 delta, bool atDestination)
        {
            if (Character != null) Character.Replica(delta, atDestination);
        }
    }
}
