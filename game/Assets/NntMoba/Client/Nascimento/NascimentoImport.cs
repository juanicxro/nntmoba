#if UNITY_EDITOR
using System;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace NntMoba.Client
{
    // Run explicitly after tools/unity/export_nascimento.py. No work on normal project load.
    public static class NascimentoImport
    {
        private const string Folder = "Assets/NntMoba/Client/Nascimento/";
        private static readonly string[] Loops =
            { "Idle", "Run", "Idle_Combat", "Run_Predator", "Q_Charge_Loop", "R_DragLoop" };

        [MenuItem("NNT MOBA/Nascimento/Rebuild avatar")]
        public static void Build()
        {
            var root = new GameObject("Nascimento");
            try
            {
                var data = root.AddComponent<NascimentoAvatar>();
                var uniform = Surface("Humano");
                data.human = Actor(root, "Humano", uniform, out data.humanClips);
                data.worgen = Actor(root, "Worgen", Surface("Worgen"), out data.worgenClips);
                data.upperBody = Mask(data.human.transform);
                if (data.humanClips.Length != 9 || data.worgenClips.Length != 11)
                    throw new InvalidOperationException("Expected 9 human clips and 11 Worgen clips.");

                var prop = Instance("Brecha", root.transform, uniform, false);
                data.cylinder = PrefabUtility.SaveAsPrefabAsset(prop, Folder + "Brecha.prefab");
                UnityEngine.Object.DestroyImmediate(prop);
                PrefabUtility.SaveAsPrefabAsset(root, Folder + "Nascimento.prefab");
                AssetDatabase.SaveAssets();
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(root);
            }
        }

        private static Material Surface(string key)
        {
            var path = Folder + key + ".mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                var shader = AssetDatabase.LoadAssetAtPath<Shader>("Assets/NntMoba/Client/Tigre/Tigre.shader");
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, path);
            }
            void Map(string slot, string suffix)
            {
                string source = Folder + "T_" + key + "_" + suffix + ".png";
                var texture = (TextureImporter)AssetImporter.GetAtPath(source);
                texture.textureType = suffix == "Normal" ? TextureImporterType.NormalMap : TextureImporterType.Default;
                texture.sRGBTexture = suffix == "Albedo" || suffix == "Emissive";
                texture.wrapMode = TextureWrapMode.Clamp;
                texture.maxTextureSize = 2048;
                texture.textureCompression = TextureImporterCompression.CompressedHQ;
                texture.SaveAndReimport();
                material.SetTexture(slot, AssetDatabase.LoadAssetAtPath<Texture2D>(source));
            }
            Map("_BaseMap", "Albedo");
            Map("_NormalMap", "Normal");
            Map("_SurfaceMap", "MaskRoughnessMetallic");
            Map("_EmberMap", "Emissive");
            material.SetFloat("_EmberStrength", 3.5f);
            material.SetFloat("_Heated", 1);
            EditorUtility.SetDirty(material);
            return material;
        }

        private static AvatarMask Mask(Transform root)
        {
            const string path = Folder + "Torso.mask";
            var mask = AssetDatabase.LoadAssetAtPath<AvatarMask>(path);
            if (mask == null)
            {
                mask = new AvatarMask();
                AssetDatabase.CreateAsset(mask, path);
            }
            var joints = root.GetComponentsInChildren<Transform>(true);
            mask.transformCount = joints.Length;
            bool any = false;
            for (int i = 0; i < mask.transformCount; i++)
            {
                // Clip paths are relative to the Animator, not its prefab container.
                string bone = AnimationUtility.CalculateTransformPath(joints[i], root);
                mask.SetTransformPath(i, bone);
                bool spine = ("/" + bone).Contains("/Spine");
                any |= spine;
                mask.SetTransformActive(i, spine);
            }
            if (!any) throw new InvalidOperationException("Spine missing from animated rig.");
            EditorUtility.SetDirty(mask);
            return mask;
        }

        private static Animator Actor(GameObject root, string key, Material material, out AnimationClip[] library)
        {
            var model = Instance(key, root.transform, material, true);
            library = AssetDatabase.LoadAllAssetsAtPath(Folder + key + ".fbx").OfType<AnimationClip>()
                .Where(clip => !clip.name.StartsWith("__preview__")).OrderBy(clip => clip.name).ToArray();
            var actor = model.GetComponent<Animator>();
            actor.applyRootMotion = false;
            actor.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            Debug.Log("NASCIMENTO " + key + " " + string.Join(", ", library.Select(c => c.name)));
            return actor;
        }

        private static GameObject Instance(string key, Transform parent, Material material, bool animated)
        {
            var asset = Folder + key + ".fbx";
            var importer = (ModelImporter)AssetImporter.GetAtPath(asset);
            importer.animationType = animated ? ModelImporterAnimationType.Generic : ModelImporterAnimationType.None;
            importer.importAnimation = animated;
            importer.materialImportMode = ModelImporterMaterialImportMode.None;
            importer.importNormals = ModelImporterNormals.Import;
            importer.importTangents = ModelImporterTangents.CalculateMikk;
            if (animated)
            {
                importer.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
                importer.animationCompression = ModelImporterAnimationCompression.Off;
                var clips = importer.defaultClipAnimations;
                foreach (var clip in clips)
                {
                    clip.name = clip.takeName.Split('|').Last();
                    clip.keepOriginalOrientation = true;
                    clip.keepOriginalPositionY = true;
                    clip.keepOriginalPositionXZ = true;
                    clip.loopTime = Loops.Contains(clip.name);
                }
                importer.clipAnimations = clips;
            }
            importer.SaveAndReimport();
            var source = AssetDatabase.LoadAssetAtPath<GameObject>(asset);
            var model = (GameObject)PrefabUtility.InstantiatePrefab(source, parent);
            foreach (var renderer in model.GetComponentsInChildren<Renderer>())
            {
                renderer.sharedMaterial = material;
                PrefabUtility.RecordPrefabInstancePropertyModifications(renderer);
            }
            return model;
        }
    }
}
#endif
