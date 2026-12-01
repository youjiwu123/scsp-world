using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using static Prism283.GamePack.PrismRuntimeCharacterAssembler;

namespace Prism283.GamePack
{
    public enum PrismPhotoFormat { Portrait, Landscape, Landscape8K }

    public sealed class PrismPhotoShutter
    {
        public string AlbumDirectory { get; }

        public PrismPhotoShutter(string albumDirectory = null)
        {
            AlbumDirectory = Path.GetFullPath(albumDirectory ?? Path.Combine(Application.persistentDataPath, "Photos"));
        }

        public string CaptureActorCutout(Camera camera, GameObject actorRoot, PrismPhotoFormat format,
            bool supersample = true, bool hideDropShadow = true)
        {
            if (!camera) throw new ArgumentNullException(nameof(camera));
            if (!actorRoot) throw new ArgumentNullException(nameof(actorRoot));
            const int actorOnlyLayer = 30;
            var transforms = actorRoot.GetComponentsInChildren<Transform>(true);
            var savedLayers = new (GameObject go, int layer)[transforms.Length];
            int oldMask = camera.cullingMask;
            var shadow = hideDropShadow ? actorRoot.transform.Find("PlaneDropShadow") : null;
            bool shadowWasActive = shadow && shadow.gameObject.activeSelf;
            try
            {
                for (int i = 0; i < transforms.Length; i++)
                {
                    var go = transforms[i].gameObject;
                    savedLayers[i] = (go, go.layer);
                    go.layer = actorOnlyLayer;
                }
                if (shadow && shadowWasActive) shadow.gameObject.SetActive(false);
                camera.cullingMask = 1 << actorOnlyLayer;
                return Capture(camera, format, supersample, transparent: true);
            }
            finally
            {
                camera.cullingMask = oldMask;
                if (shadow && shadowWasActive) shadow.gameObject.SetActive(true);
                for (int i = 0; i < savedLayers.Length; i++)
                    if (savedLayers[i].go) savedLayers[i].go.layer = savedLayers[i].layer;
            }
        }

        public string Capture(Camera camera, PrismPhotoFormat format, bool supersample = true, bool transparent = false)
        {
            if (!camera) throw new ArgumentNullException(nameof(camera));
            if (!Enum.IsDefined(typeof(PrismPhotoFormat), format)) throw new ArgumentOutOfRangeException(nameof(format));
            int width = format switch
            {
                PrismPhotoFormat.Portrait => 2160,
                PrismPhotoFormat.Landscape8K => 7680,
                _ => 3840
            };
            int height = format switch
            {
                PrismPhotoFormat.Portrait => 2880,
                PrismPhotoFormat.Landscape8K => 4320,
                _ => 2160
            };
            bool doSupersample = supersample && format != PrismPhotoFormat.Landscape8K;
            int maxTex = Mathf.Max(4096, SystemInfo.maxTextureSize);
            int renderWidth = doSupersample ? Mathf.Min(width * 2, maxTex) : Mathf.Min(width, maxTex);
            int renderHeight = doSupersample ? Mathf.Min(height * 2, maxTex) : Mathf.Min(height, maxTex);
            if (doSupersample && (renderWidth <= width || renderHeight <= height))
                doSupersample = false;
            var desc = new RenderTextureDescriptor(renderWidth, renderHeight,
                GraphicsFormat.R8G8B8A8_UNorm, GraphicsFormat.D32_SFloat_S8_UInt) { msaaSamples = 4 };
            if (SystemInfo.GetRenderTextureSupportedMSAASampleCount(desc) < 4)
                desc.msaaSamples = Math.Max(1, SystemInfo.GetRenderTextureSupportedMSAASampleCount(desc));

            var extra = camera.GetUniversalAdditionalCameraData();
            if (extra.renderType == CameraRenderType.Overlay) throw new ArgumentException("Use a base camera.", nameof(camera));
            var stack = extra.cameraStack;
            var originalStack = stack?.ToArray();
            var pipeline = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            float scale = pipeline ? pipeline.renderScale : 1f;
            int samples = pipeline ? pipeline.msaaSampleCount : 4;
            var previousTarget = camera.targetTexture;
            var previousActive = RenderTexture.active;
            var previousAA = extra.antialiasing;
            var previousPost = extra.renderPostProcessing;
            var previousDepth = extra.requiresDepthOption;
            var previousBackground = camera.backgroundColor;
            var previousClear = camera.clearFlags;
            var previousRect = camera.rect;
            bool previousMsaa = camera.allowMSAA;
            bool previousHdr = camera.allowHDR;
            bool previousDynamic = camera.allowDynamicResolution;
            var canvases = new List<Canvas>();
            RenderTexture render = null, resolved = null, scaled = null;
            Texture2D pixels = null;
            try
            {
                foreach (var canvas in UnityEngine.Object.FindObjectsByType<Canvas>(FindObjectsSortMode.None))
                {
                    if (!canvas.enabled) continue;
                    canvases.Add(canvas);
                    canvas.enabled = false;
                }
                stack?.Clear();
                extra.antialiasing = AntialiasingMode.None;
                extra.requiresDepthTexture = true;
                if (transparent && (!pipeline || !pipeline.allowPostProcessAlphaOutput)) extra.renderPostProcessing = false;
                if (pipeline) { pipeline.renderScale = 1f; pipeline.msaaSampleCount = 4; }
                camera.allowMSAA = true;
                camera.allowHDR = false;
                camera.allowDynamicResolution = false;
                camera.rect = new Rect(0f, 0f, 1f, 1f);
                if (transparent)
                {
                    camera.clearFlags = CameraClearFlags.SolidColor;
                    camera.backgroundColor = new Color(0f, 0f, 0f, 0f);
                }
                else
                {
                    var background = camera.backgroundColor;
                    background.a = 1f;
                    camera.backgroundColor = background;
                    if (camera.clearFlags == CameraClearFlags.Nothing || camera.clearFlags == CameraClearFlags.Depth)
                        camera.clearFlags = CameraClearFlags.SolidColor;
                }
                render = NewTarget(desc);
                camera.targetTexture = render;
                camera.Render();

                desc.msaaSamples = 1;
                desc.depthStencilFormat = GraphicsFormat.None;
                resolved = NewTarget(desc);
                render.ResolveAntiAliasedSurface(resolved);
                var final = resolved;
                if (doSupersample)
                {
                    desc.width = width;
                    desc.height = height;
                    scaled = NewTarget(desc);
                    resolved.filterMode = FilterMode.Bilinear;
                    Graphics.Blit(resolved, scaled);
                    final = scaled;
                }

                RenderTexture.active = final;
                pixels = new Texture2D(width, height, TextureFormat.RGBA32, false);
                pixels.ReadPixels(new Rect(0, 0, width, height), 0, 0, false);
                pixels.Apply(false);
                Directory.CreateDirectory(AlbumDirectory);
                string name = DateTime.Now.ToString("yyyyMMdd_HHmmss_fff", CultureInfo.InvariantCulture) + "_" +
                    format + "_" + Guid.NewGuid().ToString("N").Substring(0, 6) + ".png";
                string path = Path.Combine(AlbumDirectory, name);
                File.WriteAllBytes(path, pixels.EncodeToPNG());
                return path;
            }
            finally
            {
                camera.targetTexture = previousTarget;
                camera.rect = previousRect;
                camera.backgroundColor = previousBackground;
                camera.clearFlags = previousClear;
                camera.allowMSAA = previousMsaa;
                camera.allowHDR = previousHdr;
                camera.allowDynamicResolution = previousDynamic;
                extra.antialiasing = previousAA;
                extra.renderPostProcessing = previousPost;
                extra.requiresDepthOption = previousDepth;
                if (pipeline) { pipeline.renderScale = scale; pipeline.msaaSampleCount = samples; }
                if (originalStack != null) stack.AddRange(originalStack);
                foreach (var canvas in canvases) if (canvas) canvas.enabled = true;
                RenderTexture.active = previousActive;
                DestroyRuntimeObject(pixels);
                foreach (var target in new[] { render, resolved, scaled })
                {
                    if (!target) continue;
                    target.Release();
                    DestroyRuntimeObject(target);
                }
            }
        }

        static RenderTexture NewTarget(RenderTextureDescriptor desc)
        {
            var target = new RenderTexture(desc);
            if (target.Create()) return target;
            DestroyRuntimeObject(target);
            throw new InvalidOperationException("Failed to allocate a photo render target.");
        }
    }
}
