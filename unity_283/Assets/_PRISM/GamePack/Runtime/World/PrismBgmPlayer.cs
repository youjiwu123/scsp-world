using System;
using System.Collections;
using UnityEngine;
using static Prism283.PrismCharacterGlobalManager;

namespace Prism283.GamePack
{
    public readonly struct PrismBgmTrackInfo
    {
        public readonly string resourcePath;
        public readonly string titleZh;
        public readonly string moodTag;

        public PrismBgmTrackInfo(string resourcePath, string titleZh, string moodTag)
        {
            this.resourcePath = resourcePath;
            this.titleZh = titleZh;
            this.moodTag = moodTag;
        }
    }

    /// <summary>
    /// Smooth dual-source crossfading BGM player for 283 World.
    /// Loads curated 283 Production daily BGM OGG tracks from Resources/BGM/.
    /// Zero UnityEditor dependencies, zero OnGUI.
    /// </summary>
    public sealed class PrismBgmPlayer : MonoBehaviour
    {
        public static readonly PrismBgmTrackInfo[] Tracks =
        {
            new PrismBgmTrackInfo("BGM/bgm_016_office_tea", "悠闲茶歇 · 事务所日常", "白昼默认"),
            new PrismBgmTrackInfo("BGM/bgm_003_sunny_daily", "灿烂日光 · 元气轻快日常", "元气日常"),
            new PrismBgmTrackInfo("BGM/bgm_001_calm_piano", "宁静午后 · 舒缓钢琴", "黄昏默认"),
            new PrismBgmTrackInfo("BGM/bgm_008_starry_night", "星夜微光 · 八音盒电钢", "夜亮默认"),
            new PrismBgmTrackInfo("BGM/bgm_004_late_night", "星光絮语 · 深夜心事", "夜灭默认"),
            new PrismBgmTrackInfo("BGM/bgm_039_afternoon_jazz", "午后猫步 · 慵懒爵士", "轻松爵士"),
        };

        public int CurrentTrackIndex { get; private set; } = -1;
        public string CurrentTrackTitle => CurrentTrackIndex >= 0 && CurrentTrackIndex < Tracks.Length
            ? Tracks[CurrentTrackIndex].titleZh
            : "无曲目";
        public float Volume { get; private set; } = 0.36f;
        public bool IsMuted { get; private set; }
        public bool AutoMatchTimeOfDay { get; private set; } = true;
        public bool IsPlaying => activeSource && activeSource.isPlaying && !IsMuted && Volume > 0.001f;

        public event Action OnBgmChanged;

        AudioSource sourceA;
        AudioSource sourceB;
        AudioSource activeSource;
        readonly AudioClip[] loadedClips = new AudioClip[Tracks.Length];
        Coroutine fadeRoutine;
        bool initialized;

        public void Initialize()
        {
            if (initialized) return;
            initialized = true;

            EnsureAudioListener();

            sourceA = CreateSource("BGM_SourceA");
            sourceB = CreateSource("BGM_SourceB");
            activeSource = sourceA;
        }

        AudioSource CreateSource(string childName)
        {
            var go = new GameObject(childName);
            go.transform.SetParent(transform, false);
            var src = go.AddComponent<AudioSource>();
            src.playOnAwake = false;
            src.loop = true;
            src.spatialBlend = 0f;
            src.volume = 0f;
            src.ignoreListenerPause = true;
            return src;
        }

        static void EnsureAudioListener()
        {
            if (FindFirstObjectByType<AudioListener>()) return;
            var cam = Camera.main ?? FindFirstObjectByType<Camera>();
            if (cam) cam.gameObject.AddComponent<AudioListener>();
        }

        public void ApplyLightingPreset(LightingPreset preset)
        {
            Initialize();
            if (!AutoMatchTimeOfDay && CurrentTrackIndex >= 0) return;

            int target = preset switch
            {
                LightingPreset.Evening => 2,       // 001 宁静午后·舒缓钢琴
                LightingPreset.NightLightsOn => 3, // 008 星夜微光·八音盒电钢
                LightingPreset.NightDark => 4,     // 004 星光絮语·深夜心事
                LightingPreset.StageLive => 1,     // 003 灿烂日光·元气日常
                _ => 0                             // 016 悠闲茶歇·事务所日常
            };
            PlayTrack(target, userSelected: false);
        }

        public void PlayTrack(int index, bool userSelected = true)
        {
            Initialize();
            if (Tracks.Length == 0) return;
            int clamped = ((index % Tracks.Length) + Tracks.Length) % Tracks.Length;
            if (clamped == CurrentTrackIndex && activeSource && activeSource.clip && activeSource.isPlaying)
                return;

            var clip = GetOrLoadClip(clamped);
            if (!clip)
            {
                Debug.LogWarning("[283World] BGM clip missing in Resources: " + Tracks[clamped].resourcePath);
                return;
            }

            CurrentTrackIndex = clamped;
            var incoming = activeSource == sourceA ? sourceB : sourceA;
            var outgoing = activeSource;
            activeSource = incoming;

            incoming.clip = clip;
            incoming.time = 0f;
            incoming.volume = 0f;
            incoming.mute = IsMuted;
            incoming.Play();

            if (fadeRoutine != null) StopCoroutine(fadeRoutine);
            if (isActiveAndEnabled)
                fadeRoutine = StartCoroutine(CrossFadeRoutine(outgoing, incoming, 0.75f));
            else
            {
                if (outgoing) { outgoing.Stop(); outgoing.volume = 0f; }
                incoming.volume = IsMuted ? 0f : Volume;
            }

            OnBgmChanged?.Invoke();
        }

        public void NextTrack() => PlayTrack(CurrentTrackIndex + 1, userSelected: true);
        public void PreviousTrack() => PlayTrack(CurrentTrackIndex - 1, userSelected: true);

        public void SetVolume(float volume)
        {
            Volume = Mathf.Clamp01(volume);
            if (Volume > 0.001f && IsMuted) IsMuted = false;
            ApplyCurrentVolumeImmediate();
            OnBgmChanged?.Invoke();
        }

        public void SetMuted(bool muted)
        {
            IsMuted = muted;
            ApplyCurrentVolumeImmediate();
            OnBgmChanged?.Invoke();
        }

        public void ToggleMute() => SetMuted(!IsMuted);

        public void SetAutoMatchTimeOfDay(bool enabled)
        {
            AutoMatchTimeOfDay = enabled;
            OnBgmChanged?.Invoke();
        }

        void ApplyCurrentVolumeImmediate()
        {
            if (sourceA) sourceA.mute = IsMuted;
            if (sourceB) sourceB.mute = IsMuted;
            if (activeSource && fadeRoutine == null)
                activeSource.volume = IsMuted ? 0f : Volume;
        }

        AudioClip GetOrLoadClip(int index)
        {
            if (loadedClips[index]) return loadedClips[index];
            loadedClips[index] = Resources.Load<AudioClip>(Tracks[index].resourcePath);
            return loadedClips[index];
        }

        IEnumerator CrossFadeRoutine(AudioSource outgoing, AudioSource incoming, float duration)
        {
            float startOut = outgoing ? outgoing.volume : 0f;
            float elapsed = 0f;
            while (elapsed < duration)
            {
                elapsed += Time.unscaledDeltaTime;
                float t = Mathf.Clamp01(elapsed / duration);
                float targetVol = IsMuted ? 0f : Volume;
                if (outgoing) outgoing.volume = Mathf.Lerp(startOut, 0f, t);
                if (incoming) incoming.volume = Mathf.Lerp(0f, targetVol, t);
                yield return null;
            }
            if (outgoing)
            {
                outgoing.volume = 0f;
                outgoing.Stop();
            }
            if (incoming)
                incoming.volume = IsMuted ? 0f : Volume;
            fadeRoutine = null;
        }

        void OnDestroy()
        {
            if (fadeRoutine != null) StopCoroutine(fadeRoutine);
            if (sourceA) sourceA.Stop();
            if (sourceB) sourceB.Stop();
            for (int i = 0; i < loadedClips.Length; i++)
            {
                if (loadedClips[i])
                {
                    Resources.UnloadAsset(loadedClips[i]);
                    loadedClips[i] = null;
                }
            }
        }
    }
}
