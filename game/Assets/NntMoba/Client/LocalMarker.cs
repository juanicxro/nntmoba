using NntMoba.Simulation;
using UnityEngine;

namespace NntMoba.Client
{
    public sealed class LocalMarker : MonoBehaviour
    {
        [SerializeField] private ArenaInput input = null;
        private readonly MarkerState marker = new MarkerState(new ArenaPoint(-Arena.SpawnOffset, 0));

#if !UNITY_SERVER || UNITY_EDITOR
        private Mesh traveller;
        private TrainingArena training;
        public FighterState Fighter => training?.State;

        private void Awake()
        {
            var mesh = new ArenaMesh();
            ArenaTraveller.Build(mesh);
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
            traveller = mesh.Bake("Traveller", -0.35f / Arena.Scale, readable: true);
            GetComponent<MeshFilter>().sharedMesh = traveller;
        }

        // DirectSession disables the local template before Start. Network
        // replicas and dedicated servers never start the training sandbox.
        private void Start()
        {
            if (!gameObject.scene.isLoaded) return;
            training = new TrainingArena(this, marker, input, traveller);
        }

        private void OnGUI()
        {
            if (Event.current.type == EventType.Repaint) training?.Draw();
        }

        private void OnDestroy()
        {
            training?.Dispose();
            Destroy(traveller);
        }
#endif

        internal void ShowSilhouette(bool visible)
        {
            var renderer = GetComponent<MeshRenderer>();
            var properties = new MaterialPropertyBlock();
            renderer.GetPropertyBlock(properties);
            properties.SetFloat("_ShowSilhouette", visible ? 1 : 0);
            renderer.SetPropertyBlock(properties);
        }

        private void Update()
        {
#if !UNITY_SERVER || UNITY_EDITOR
            training?.Step(Time.deltaTime);
            transform.position = ArenaProjection.ToWorld(marker.Position, 0.35f);
#endif
        }
    }
}
