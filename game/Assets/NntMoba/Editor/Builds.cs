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
        public static void LinuxServer()
        {
            var scenes = EditorBuildSettings.scenes.Where(scene => scene.enabled)
                .Select(scene => scene.path).ToArray();
            if (scenes.Length == 0 || scenes[0] != "Assets/Scenes/SampleScene.unity")
                throw new BuildFailedException("A primeira cena deve ser a arena.");

            const string output = "Builds/LinuxServer/nntmoba.x86_64";
            Directory.CreateDirectory(Path.GetDirectoryName(output));
            BuildReport report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = scenes,
                target = BuildTarget.StandaloneLinux64,
                subtarget = (int)StandaloneBuildSubtarget.Server,
                locationPathName = output,
                options = BuildOptions.StrictMode
            });
            if (report.summary.result != BuildResult.Succeeded || !File.Exists(output))
                throw new BuildFailedException($"Build {report.summary.result}: {report.summary.totalErrors} erro(s).");

            Debug.Log($"Servidor Linux gerado em {Path.GetFullPath(output)}");
        }
    }
}
