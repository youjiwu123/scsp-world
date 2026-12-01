using System;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Prism283.GamePack.Editor
{
    [InitializeOnLoad]
    public static class PrismGamePackG35Editor
    {
        const string PendingKey = "Prism.G35B.Pending";
        const string ExitKey = "Prism.G35B.Exit";
        const string StartedKey = "Prism.G35B.Started";

        static PrismGamePackG35Editor()
        {
            EditorApplication.update += WatchPlayMode;
            EditorApplication.playModeStateChanged += OnPlayModeStateChanged;
        }

        [MenuItem("PRISM/GamePack/G3.5-B - Run Vivid Runtime & UI Polish PlayMode Verification")]
        public static void RunPlayModeVerification()
        {
            try
            {
                PrismGamePackG3Editor.BuildPlayableScene();
                EditorSceneManager.OpenScene(PrismGamePackG3Editor.PlayableScenePath, OpenSceneMode.Single);

                SessionState.SetBool(PendingKey, true);
                SessionState.SetInt(ExitKey, -1);
                SessionState.SetFloat(StartedKey, (float)EditorApplication.timeSinceStartup);
                EditorApplication.EnterPlaymode();
            }
            catch (Exception ex)
            {
                SessionState.SetBool(PendingKey, false);
                Debug.LogException(ex);
                if (Application.isBatchMode) EditorApplication.Exit(1);
            }
        }

        static void WatchPlayMode()
        {
            if (!SessionState.GetBool(PendingKey, false) || SessionState.GetInt(ExitKey, -1) >= 0) return;
            bool timedOut = EditorApplication.timeSinceStartup - SessionState.GetFloat(StartedKey, 0f) > 600;
            if (timedOut)
            {
                Debug.LogError("[G3.5-B] PlayMode verification timed out.");
                End(2);
            }
            else if (EditorApplication.isPlaying && PrismG35PlayModeVerifier.Finished)
            {
                End(PrismG35PlayModeVerifier.Passed ? 0 : 1);
            }
        }

        static void End(int code)
        {
            SessionState.SetInt(ExitKey, code);
            if (EditorApplication.isPlaying) EditorApplication.ExitPlaymode();
            else Finish(code);
        }

        static void OnPlayModeStateChanged(PlayModeStateChange state)
        {
            if (state == PlayModeStateChange.EnteredPlayMode && SessionState.GetBool(PendingKey, false))
            {
                if (!Object.FindFirstObjectByType<PrismG35PlayModeVerifier>())
                    new GameObject("G35B_TransientPlayModeVerifier").AddComponent<PrismG35PlayModeVerifier>();
            }
            else if (state == PlayModeStateChange.EnteredEditMode && SessionState.GetBool(PendingKey, false))
            {
                int code = SessionState.GetInt(ExitKey, 1);
                Finish(code >= 0 ? code : 1);
            }
        }

        static void Finish(int code)
        {
            SessionState.SetBool(PendingKey, false);
            if (Application.isBatchMode) EditorApplication.Exit(code);
        }
    }
}
