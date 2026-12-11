using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace NntMoba.Builds
{
    public static class Builds
    {
        public static void LinuxServer() => Build(BuildTarget.StandaloneLinux64,
            StandaloneBuildSubtarget.Server, "Builds/LinuxServer/nntmoba.x86_64");

        public static void Windows() => Build(BuildTarget.StandaloneWindows64,
            StandaloneBuildSubtarget.Player, "Builds/Windows/nntmoba.exe");

        public static void Android()
        {
            EditorUserBuildSettings.buildAppBundle = false;
            Build(BuildTarget.Android, StandaloneBuildSubtarget.Player, "Builds/Android/nntmoba.apk");
        }

        private static void Build(BuildTarget target, StandaloneBuildSubtarget subtarget, string output)
        {
            var scenes = EditorBuildSettings.scenes.Where(scene => scene.enabled)
                .Select(scene => scene.path).ToArray();
            if (scenes.Length == 0 || scenes[0] != "Assets/Scenes/SampleScene.unity")
                throw new BuildFailedException("A primeira cena deve ser a arena.");

            Directory.CreateDirectory(Path.GetDirectoryName(output));
            BuildReport report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = scenes,
                target = target,
                subtarget = (int)subtarget,
                locationPathName = output,
                options = BuildOptions.StrictMode
            });
            if (report.summary.result != BuildResult.Succeeded || !File.Exists(output))
                throw new BuildFailedException($"Build {report.summary.result}: {report.summary.totalErrors} erro(s).");

            Debug.Log($"NNTMOBA_BUILD_OK {output}");
        }
    }
}
