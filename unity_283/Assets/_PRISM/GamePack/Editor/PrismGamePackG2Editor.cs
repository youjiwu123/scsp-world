using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Prism283.GamePack.Editor
{
    [InitializeOnLoad]
    public static class PrismGamePackG2Editor
    {
        const string SceneDirectory = "Assets/_PRISM/GamePack/Scenes/";
        const string Source = SceneDirectory + "G0_RuntimeWardrobeProbe.unity";
        const string Scene = SceneDirectory + "G2_RuntimeCoreProbe.unity";
        const string Pending = "Prism.G2.Pending";
        const string Exit = "Prism.G2.Exit";
        const string Started = "Prism.G2.Started";

        static PrismGamePackG2Editor()
        {
            EditorApplication.update += Watch;
            EditorApplication.playModeStateChanged += OnPlayModeStateChanged;
        }

        [MenuItem("PRISM/GamePack/G2 - Run runtime core PlayMode probe")]
        public static void RunBatch()
        {
            try
            {
                var scene = EditorSceneManager.OpenScene(AssetDatabase.LoadAssetAtPath<SceneAsset>(Scene) ? Scene : Source);
                if (scene.path == Source)
                {
                    foreach (var old in Object.FindObjectsByType<PrismG0PlayModeProbe>(FindObjectsSortMode.None))
                        Object.DestroyImmediate(old.gameObject);
                    new GameObject("G2 Runtime Core Probe").AddComponent<PrismG2PlayModeProbe>();
                    if (!EditorSceneManager.SaveScene(scene, Scene)) throw new IOException("Could not save G2 probe scene.");
                }
                SessionState.SetBool(Pending, true);
                SessionState.SetInt(Exit, -1);
                SessionState.SetFloat(Started, (float)EditorApplication.timeSinceStartup);
                EditorApplication.EnterPlaymode();
            }
            catch (Exception ex)
            {
                SessionState.SetBool(Pending, false);
                Debug.LogException(ex);
                if (Application.isBatchMode) EditorApplication.Exit(1);
            }
        }

        static void Watch()
        {
            if (!SessionState.GetBool(Pending, false) || SessionState.GetInt(Exit, -1) >= 0) return;
            bool timeout = EditorApplication.timeSinceStartup - SessionState.GetFloat(Started, 0f) > 600;
            if (timeout)
            {
                Debug.LogError("[G2] Timed out waiting for the PlayMode probe.");
                End(2);
            }
            else if (EditorApplication.isPlaying && PrismG2PlayModeProbe.Finished)
                End(PrismG2PlayModeProbe.Passed ? 0 : 1);
        }

        static void End(int code)
        {
            SessionState.SetInt(Exit, code);
            if (EditorApplication.isPlaying) EditorApplication.ExitPlaymode();
            else Finish(code);
        }

        static void OnPlayModeStateChanged(PlayModeStateChange state)
        {
            if (state == PlayModeStateChange.EnteredEditMode && SessionState.GetBool(Pending, false))
            {
                int code = SessionState.GetInt(Exit, 1);
                Finish(code >= 0 ? code : 1);
            }
        }

        static void Finish(int code)
        {
            SessionState.SetBool(Pending, false);
            if (Application.isBatchMode) EditorApplication.Exit(code);
        }
    }
}
