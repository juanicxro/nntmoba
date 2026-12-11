using NntMoba.Simulation;
using UnityEngine;

namespace NntMoba.Client
{
    [ExecuteAlways, RequireComponent(typeof(MeshRenderer))]
    public sealed class ArenaFloor : MonoBehaviour
    {
        private void OnEnable()
        {
            transform.localScale = new Vector3(2 * Arena.HalfWidth, 0.4f, 2 * Arena.HalfDepth);
            var properties = new MaterialPropertyBlock();
            properties.SetVector("_Arena", new Vector4(Arena.HalfWidth, Arena.HalfDepth, Arena.SpawnOffset, 0));
            GetComponent<MeshRenderer>().SetPropertyBlock(properties);
        }
    }
}
