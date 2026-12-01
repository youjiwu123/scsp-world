using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using static Prism283.GamePack.PrismRuntimeCharacterAssembler;
using static Prism283.PrismCharacterGlobalManager;

namespace Prism283.GamePack
{
    public sealed class PrismG2PlayModeProbe : MonoBehaviour
    {
        static readonly int IrisUv = Shader.PropertyToID("_IrisUV");
        public static bool Finished { get; private set; }
        public static bool Passed { get; private set; }

        readonly List<string> errors = new List<string>();
        readonly List<string> warnings = new List<string>();
        readonly List<string> failures = new List<string>();
        readonly List<object> operations = new List<object>();
        readonly Dictionary<string, object> evidence = new Dictionary<string, object>();
        readonly List<string> photos = new List<string>();
        PrismBundleVault vault;
        PrismWardrobeController wardrobe;
        PrismIconCache icons;
        string output;

        void Awake()
        {
            Finished = Passed = false;
            Application.logMessageReceived += ReceiveLog;
        }

        IEnumerator Start()
        {
            output = Path.GetFullPath(Path.Combine(Application.dataPath, "..", "..", "_review_packs", "g2_runtime_core_4k"));
            Directory.CreateDirectory(output);
            var body = Verify();
            while (true)
            {
                object wait;
                try
                {
                    if (!body.MoveNext()) break;
                    wait = body.Current;
                }
                catch (Exception ex)
                {
                    failures.Add(ex.ToString());
                    break;
                }
                yield return wait;
            }
            (body as IDisposable)?.Dispose();

            icons?.Dispose();
            wardrobe?.Dispose();
            yield return null;
            yield return Resources.UnloadUnusedAssets();
            yield return null;
            int bundles = AssetBundle.GetAllLoadedAssetBundles().Count();
            int vaultCount = vault?.ActiveBundleCount ?? 0;
            int refs = vault?.TotalRefCount ?? 0;
            evidence["final"] = new { bundles, vaultCount, refs, objects = CountObjects(), loads = vault?.TotalLoadCalls, unloads = vault?.TotalUnloadCalls };
            Check(bundles == 0 && vaultCount == 0 && refs == 0, "Residual AssetBundles or leases.");
            Check(errors.Count == 0, "Console reported errors.");
            vault?.Dispose();
            Passed = failures.Count == 0;
            File.WriteAllText(Path.Combine(output, "g2_probe_report.json"), JsonConvert.SerializeObject(new
            {
                passed = Passed, realPlayMode = Application.isPlaying, unity = Application.unityVersion,
                graphics = SystemInfo.graphicsDeviceName, failures, errors, warnings, operations, evidence, photos
            }, Formatting.Indented));
            Debug.Log($"[G2] PASS={Passed}, operations={operations.Count}, captures={photos.Count}, failures={string.Join(" | ", failures)}");
            Finished = true;
        }

        IEnumerator Verify()
        {
            Require(Application.isPlaying, "Expected genuine PlayMode.");
            var globals = FindFirstObjectByType<PrismCharacterGlobalManager>();
            var camera = Camera.main ?? FindFirstObjectByType<Camera>();
            Require(globals && camera, "Probe office has no camera or lighting manager.");
            var registry = PrismShaderRegistry.LoadDefault();
            var catalog = new PrismCatalogStore();
            vault = catalog.CreateVault();
            wardrobe = new PrismWardrobeController(catalog, vault, registry);
            icons = new PrismIconCache(catalog, vault, 2);
            var presets = new PrismPresetManager(wardrobe, globals, camera, Path.Combine(output, "Presets"));
            var shutter = new PrismPhotoShutter(Path.Combine(output, "4k"));
            camera.clearFlags = CameraClearFlags.Skybox;
            camera.fieldOfView = 42f;
            presets.SetQuality(QualityTier.High4K);
            presets.SetLighting(LightingPreset.Day);
            yield return null;
            evidence["baseline"] = CountObjects();

            wardrobe.WearCostumeSet(718001);
            var actor = wardrobe.Actor;
            var actorPos = new Vector3(-0.85f, -0.001f, -0.30f);
            actor.Root.transform.SetPositionAndRotation(actorPos, Quaternion.Euler(0f, 84f, 0f));
            actor.Cloth.floorY = actorPos.y;
            camera.transform.SetPositionAndRotation(new Vector3(1.12f, 1.48f, -0.10f),
                Quaternion.LookRotation(new Vector3(-0.85f, 0.94f, -0.34f) - new Vector3(1.12f, 1.48f, -0.10f)));
            actor.PoseAndFace.Camera = camera;
            actor.PoseAndFace.SetPhotoPose("0", 0.42f);
            actor.PoseAndFace.SetExpression(1);
            actor.PoseAndFace.SetGaze(PrismGazeMode.Camera);
            var head = actor.Head;
            var hair = actor.Hair;
            var dress = actor.Dress;
            var firstHairId = actor.Wardrobe.hairstyleId;
            string firstMotion = actor.PoseAndFace.MotionBundle;
            string motionType = catalog.GetCharacter(actor.CharacterId).motionType.ToString("00");
            Check(firstMotion == catalog.Motions.officialPhotoPoses[motionType]["0"],
                "Photo pose did not resolve by the character's motion type.");
            for (int i = 0; i < 18; i++) yield return null;
            Record("costumeset-18", wardrobe.LastSwapMilliseconds);
            Shot(shutter, camera, "01_before", PrismPhotoFormat.Portrait);

            wardrobe.SetDress(718002);
            Require(actor.Head == head && actor.Hair == hair && actor.Dress != dress, "Dress swap replaced a retained module.");
            yield return null;
            Check(!dress, "Old dress object survived deferred destruction.");
            Record("dress-only", wardrobe.LastSwapMilliseconds);
            Check(actor.PoseAndFace.MotionBundle == firstMotion && actor.PoseAndFace.State.expression == 1 &&
                actor.PoseAndFace.State.gaze == PrismGazeMode.Camera, "Dress swap reset the pose, expression or gaze.");

            wardrobe.SetHair(18004);
            Require(actor.Head == head && actor.Hair != hair, "Hair swap did not retain head.");
            Check(actor.Root.transform.Find("m_acce_02148_18ddlr_00_18"), "Associated hair accessory was not attached.");
            yield return null;
            Check(!hair, "Old hair object survived deferred destruction.");
            Record("hair-only", wardrobe.LastSwapMilliseconds);
            wardrobe.SetHair(firstHairId);
            yield return null;
            Check(!actor.Root.transform.Find("m_acce_02148_18ddlr_00_18"), "Associated hair accessory stayed after undo.");
            Record("hair-clear-associated", wardrobe.LastSwapMilliseconds);

            var originalIris = actor.PoseAndFace.IrisMaterials.Select(m => m.GetVector(IrisUv)).ToArray();
            wardrobe.SetAccessory(PrismAccessorySlot.LeftContactLens, 11301017);
            yield return null;
            Record("cross-character-left-contact", wardrobe.LastSwapMilliseconds);
            Check(actor.Head == head && actor.HeadOverrideCount >= 1 && actor.PoseAndFace.IrisMaterials.Count == 2,
                "Lens failed to override the head or rebind two iris materials.");
            Check(actor.PoseAndFace.IrisMaterials.Select(m => m.GetVector(IrisUv)).SequenceEqual(originalIris),
                "Cross-character lens changed iris calibration.");
            wardrobe.SetAccessory(PrismAccessorySlot.Makeup, 9206004);
            yield return null;
            Record("cross-character-makeup", wardrobe.LastSwapMilliseconds);
            Check(actor.HeadOverrideCount >= 2, "Makeup did not stack with the cross-character lens.");

            var bag = actor.GetSwitchModels().Single(s => s.Id.Equals("Bag", StringComparison.OrdinalIgnoreCase));
            int selected = bag.Selected == 0 ? 1 : 0;
            var beforeSwitch = SwitchVisibility(actor, catalog, bag);
            var clock = System.Diagnostics.Stopwatch.StartNew();
            int beforeLoads = vault.TotalLoadCalls;
            Require(wardrobe.SetSwitchModel(bag.Key, selected), "Bag switch failed.");
            clock.Stop();
            Check(vault.TotalLoadCalls == beforeLoads && actor.GetSwitchModels().Single(s => s.Key == bag.Key).Selected == selected &&
                !beforeSwitch.SequenceEqual(SwitchVisibility(actor, catalog, bag)), "Switch did not change object visibility without reload.");
            Record("switch-bag", clock.Elapsed.TotalMilliseconds);
            for (int i = 0; i < 18; i++) yield return null;
            Shot(shutter, camera, "02_after", PrismPhotoFormat.Portrait);

            actor.PoseAndFace.SetMotion(PrismMotionMode.Sit, 0.5f, true);
            actor.PoseAndFace.SetExpression(1);
            actor.PoseAndFace.SetEye(true, 0f, 0.15f);
            actor.PoseAndFace.SetEye(false, 0f, 0.15f);
            actor.PoseAndFace.SetEyebrows(new Dictionary<string, float> { ["eyebrow_L_unique"] = 0.2f, ["eyebrow_R_unique"] = 0.2f });
            actor.PoseAndFace.SetEmotionMouth(new Dictionary<string, float> { ["SI"] = 0.16f }, false);
            actor.PoseAndFace.SetVowels(0.08f, 0.02f, 0f, 0f, 0f);
            actor.PoseAndFace.SetGaze(PrismGazeMode.Camera);
            presets.SetLighting(LightingPreset.Evening);
            presets.SetDepthOfField(true);
            var sitAim = actorPos + Vector3.up * 0.78f;
            camera.transform.SetPositionAndRotation(new Vector3(0.88f, 1.28f, 0.03f),
                Quaternion.LookRotation(sitAim - new Vector3(0.88f, 1.28f, 0.03f)));
            float maximumDrift = 0f, maximumStretch = 0f;
            var hairFrame = HairRotations(actor);
            bool hairMoved = false;
            for (int i = 0; i < 28; i++)
            {
                yield return null;
                maximumDrift = Mathf.Max(maximumDrift, actor.PoseAndFace.EyeBoneDriftDegrees);
                maximumStretch = Mathf.Max(maximumStretch, ClothStretch(actor));
                hairMoved |= hairFrame.Zip(HairRotations(actor), (a, b) => Quaternion.Angle(a, b)).Any(a => a > 0.05f);
            }
            evidence["seated"] = new
            {
                actor.PoseAndFace.SkirtBundle, actor.PoseAndFace.AnimatedSkirtBones,
                actor.PoseAndFace.EyeBoneCount, eyeDriftDegrees = maximumDrift, maxStretchPercent = maximumStretch,
                hairMoved, actor.Cloth.AreSkirtGroupsMuted
            };
            Check(actor.PoseAndFace.SkirtBundle?.Contains("0117") == true &&
                actor.PoseAndFace.AnimatedSkirtBones > 0 && actor.Cloth.AreSkirtGroupsMuted, "Sitting skirt overlay did not apply.");
            Check(hairMoved, "Hair did not simulate while seated.");
            Check(actor.PoseAndFace.EyeBoneCount >= 2 && maximumDrift <= 0.01f, "Eye bones drifted or could not be measured.");
            Check(maximumStretch <= 5f, "Cloth links exceeded 5% stretch.");
            var aimed = actor.PoseAndFace.IrisMaterials.Select(m => m.GetVector(IrisUv)).ToArray();
            actor.PoseAndFace.SetGaze(PrismGazeMode.Neutral);
            Check(!aimed.SequenceEqual(actor.PoseAndFace.IrisMaterials.Select(m => m.GetVector(IrisUv))),
                "Camera gaze did not move the iris UV.");
            actor.PoseAndFace.SetGaze(PrismGazeMode.Camera);
            Shot(shutter, camera, "03_sit_evening", PrismPhotoFormat.Portrait);
            presets.Save("g2-cross-character");
            Check(presets.List().Contains("g2-cross-character"), "Saved preset is missing from the list.");
            var expected = JToken.FromObject(presets.Snapshot());
            var dressVis = SwitchVisibility(actor, catalog, bag);
            var lensSignature = IrisTextures(actor);

            foreach (int id in new[] { 1, 6, 28 })
            {
                wardrobe.SetCharacter(id);
                actor = wardrobe.Actor;
                Check(actor.CharacterId == id, "Default costume set selected the wrong character.");
                yield return null;
                Record("costumeset-" + id, wardrobe.LastSwapMilliseconds);
                var dresses = catalog.Ui.costumes.Where(c => c.charaId == id && c.dressModule != actor.Dress.name).ToArray();
                var hairs = catalog.Ui.hairstyles.Where(h => h.charaId == id && h.hairModule != actor.Hair.name).ToArray();
                var retainedHead = actor.Head;
                for (int loop = 0; loop < 2; loop++)
                {
                    var nextDress = dresses.First(c => c.dressModule != actor.Dress.name);
                    wardrobe.SetDress(nextDress.id);
                    yield return null;
                    Record("stress-dress-" + id, wardrobe.LastSwapMilliseconds);
                    var nextHair = hairs.First(h => h.hairModule != actor.Hair.name);
                    wardrobe.SetHair(nextHair.id);
                    yield return null;
                    Record("stress-hair-" + id, wardrobe.LastSwapMilliseconds);
                    var lens = catalog.Ui.accessories.First(a => a.accessoryType == (int)PrismAccessorySlot.LeftContactLens && a.charaId != id && a.hasHeadOverrides);
                    wardrobe.SetAccessory(PrismAccessorySlot.LeftContactLens, lens.id);
                    yield return null;
                    Record("stress-contact-" + id, wardrobe.LastSwapMilliseconds);
                    wardrobe.SetAccessory(PrismAccessorySlot.LeftContactLens, null);
                    yield return null;
                    Record("stress-clear-contact-" + id, wardrobe.LastSwapMilliseconds);
                }
                Check(actor.Head == retainedHead, "Stress loop replaced the character head.");
            }

            var reader = new PrismPresetManager(wardrobe, globals, camera, presets.DirectoryPath);
            reader.Load("g2-cross-character");
            actor = wardrobe.Actor;
            actor.Cloth.floorY = actorPos.y;
            for (int i = 0; i < 25; i++) yield return null;
            Record("preset-reload", wardrobe.LastSwapMilliseconds);
            bool presetEqual = JToken.DeepEquals(expected, JToken.FromObject(reader.Snapshot()));
            bool visEqual = dressVis.SequenceEqual(SwitchVisibility(actor, catalog, bag));
            bool lensEqual = lensSignature.SequenceEqual(IrisTextures(actor));
            bool irisEqual = aimed.Zip(actor.PoseAndFace.IrisMaterials.Select(m => m.GetVector(IrisUv)),
                Vector4.Distance).All(distance => distance < 0.002f) && actor.PoseAndFace.IrisMaterials.Count == aimed.Length;
            evidence["preset"] = new { presetEqual, visEqual, lensEqual, irisEqual };
            Check(presetEqual && visEqual && lensEqual && irisEqual && actor.PoseAndFace.AnimatedSkirtBones > 0,
                "Preset did not restore all saved or observable fields.");
            Shot(shutter, camera, "04_preset_reload", PrismPhotoFormat.Portrait);
            reader.Save("temporary-delete-check");
            reader.Delete("temporary-delete-check");
            Check(!reader.List().Contains("temporary-delete-check"), "Preset deletion failed.");

            actor.PoseAndFace.SetPhotoPose("100", 0.42f);
            Check(actor.PoseAndFace.MotionBundle == catalog.Motions.officialPhotoPoses["00"]["100"],
                "Shared photo pose did not resolve from the common group.");
            foreach (string mask in catalog.Motions.officialMasks.Keys)
            {
                actor.PoseAndFace.SetPhotoPose("0", 0.42f, "1", mask, 0.25f);
                yield return null;
            }
            actor.PoseAndFace.SetMotion(PrismMotionMode.Sit, 0.5f, true);
            foreach (var (lighting, quality) in new[]
            {
                (LightingPreset.StageLive, QualityTier.LowSpec), (LightingPreset.NightDark, QualityTier.StandardOfficial),
                (LightingPreset.NightLightsOn, QualityTier.UltraOffline4K)
            })
            {
                reader.SetLighting(lighting);
                reader.SetQuality(quality);
                Check(globals.preset == lighting && globals.qualityTier == quality, "Lighting or quality was not applied.");
                yield return null;
            }
            reader.SetDepthOfField(false);
            Check(!globals.enablePhotoDof, "Depth of field could not be disabled.");
            Shot(shutter, camera, "05_night_lights", PrismPhotoFormat.Landscape, supersample: true);

            var samples = new[]
            {
                catalog.Ui.costumes.First(c => c.id == 718002).iconBundle,
                catalog.Ui.hairstyles.First(h => h.id == 18004).iconBundle,
                catalog.Ui.accessories.First(a => a.id == 11301017).iconBundle,
                catalog.GetCharacter(18).iconBundle
            };
            int beforeIcons = vault.ActiveBundleCount;
            var held = samples.Select(icons.Acquire).ToArray();
            try
            {
                Check(held.All(l => l.Texture && l.Sprite && l.Texture.width > 16 && l.Texture.height > 16), "Missing official icon.");
                IconMosaic(held.Select(l => l.Texture).ToArray());
                evidence["icons"] = held.Select((l, i) => new { bundle = samples[i], l.Texture.width, l.Texture.height }).ToArray();
            }
            finally { foreach (var lease in held) lease.Dispose(); }
            Check(icons.ResidentCount == 2, "Icon LRU did not return to capacity.");
            icons.Clear();
            Check(icons.ResidentCount == 0 && vault.ActiveBundleCount == beforeIcons, "Icon leases did not unload cleanly.");

            camera.transform.position += camera.transform.forward * -0.25f;
            const int actorOnlyLayer = 30;
            var layers = actor.Root.GetComponentsInChildren<Transform>(true).Select(t => (t.gameObject, t.gameObject.layer)).ToArray();
            int oldCullingMask = camera.cullingMask;
            string alphaFile;
            try
            {
                foreach (var (item, _) in layers) item.layer = actorOnlyLayer;
                camera.cullingMask = 1 << actorOnlyLayer;
                alphaFile = shutter.Capture(camera, PrismPhotoFormat.Portrait, transparent: true);
            }
            finally
            {
                camera.cullingMask = oldCullingMask;
                foreach (var (item, layer) in layers) item.layer = layer;
            }
            var alphaPixels = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            try
            {
                Require(ImageConversion.LoadImage(alphaPixels, File.ReadAllBytes(alphaFile)), "Invalid transparent PNG.");
                var alpha = alphaPixels.GetPixels32();
                evidence["alpha"] = new { transparentPixels = alpha.Count(p => p.a == 0), opaquePixels = alpha.Count(p => p.a == 255),
                    partialPixels = alpha.Count(p => p.a > 0 && p.a < 255) };
                Check(alpha.Any(p => p.a == 0) && alpha.Any(p => p.a == 255) && alpha.Any(p => p.a > 0 && p.a < 255),
                    "PNG transparency or edge coverage was lost.");
            }
            finally { DestroyRuntimeObject(alphaPixels); File.Delete(alphaFile); }
        }

        void Shot(PrismPhotoShutter shutter, Camera camera, string label, PrismPhotoFormat format, bool supersample = false)
        {
            string captured = shutter.Capture(camera, format, supersample);
            string result = Path.Combine(shutter.AlbumDirectory, label + ".png");
            File.Copy(captured, result, true);
            File.Delete(captured);
            photos.Add(result);
        }

        void IconMosaic(Texture2D[] images)
        {
            const int tile = 384;
            var canvas = new Texture2D(tile * images.Length, tile, TextureFormat.RGBA32, false);
            var target = RenderTexture.GetTemporary(tile, tile, 0, RenderTextureFormat.ARGB32);
            var old = RenderTexture.active;
            try
            {
                for (int i = 0; i < images.Length; i++)
                {
                    Graphics.Blit(images[i], target);
                    RenderTexture.active = target;
                    canvas.ReadPixels(new Rect(0, 0, tile, tile), i * tile, 0, false);
                }
                canvas.Apply();
                string result = Path.Combine(output, "06_official_icons.png");
                File.WriteAllBytes(result, canvas.EncodeToPNG());
                photos.Add(result);
            }
            finally
            {
                RenderTexture.active = old;
                RenderTexture.ReleaseTemporary(target);
                DestroyRuntimeObject(canvas);
            }
        }

        static object CountObjects() => new
        {
            meshes = Resources.FindObjectsOfTypeAll<Mesh>().Length,
            textures = Resources.FindObjectsOfTypeAll<Texture2D>().Length,
            materials = Resources.FindObjectsOfTypeAll<Material>().Length,
            avatars = Resources.FindObjectsOfTypeAll<Avatar>().Length,
            sprites = Resources.FindObjectsOfTypeAll<Sprite>().Length,
            gameObjects = Resources.FindObjectsOfTypeAll<GameObject>().Length
        };

        void Record(string operation, double milliseconds)
        {
            var actor = wardrobe.Actor;
            var pink = actor.Root.GetComponentsInChildren<Renderer>(false)
                .Where(r => r.enabled).SelectMany(r => r.sharedMaterials)
                .Count(m => !m || !m.shader || !m.shader.isSupported || m.shader.name == "Hidden/InternalErrorShader");
            Check(pink == 0, operation + " produced pink or invalid materials.");
            operations.Add(new { operation, milliseconds, character = actor.CharacterId, dress = actor.Dress.name,
                hair = actor.Hair.name, bundles = vault.ActiveBundleCount, refs = vault.TotalRefCount, pink, objects = CountObjects() });
        }

        static string[] IrisTextures(PrismRuntimeActor actor) => actor.PoseAndFace.IrisMaterials
            .SelectMany(m => m.GetTexturePropertyNames().Select(n => m.GetTexture(n)?.name ?? string.Empty)).ToArray();

        static bool[] SwitchVisibility(PrismRuntimeActor actor, PrismCatalogStore catalog, PrismSwitchModelOption option)
        {
            var names = new HashSet<string>(catalog.GetModule(option.Module).switchModels.Single(s => s.switchId == option.Id)
                .units.SelectMany(names => names), StringComparer.OrdinalIgnoreCase);
            return actor.Root.transform.Find(option.Module).GetComponentsInChildren<Transform>(true)
                .Where(t => names.Contains(t.name)).Select(t => t.gameObject.activeSelf).ToArray();
        }

        static Quaternion[] HairRotations(PrismRuntimeActor actor) => actor.Cloth.clothGroups.Where(g => g.isHairGroup)
            .SelectMany(g => g.chains).SelectMany(c => c.nodes).Select(n => n.bone.localRotation).ToArray();

        static float ClothStretch(PrismRuntimeActor actor)
        {
            float maximum = 0f;
            foreach (var g in actor.Cloth.clothGroups)
                foreach (var chain in g.chains)
                    foreach (var node in chain.nodes)
                        if (node.bone && node.restLength > 0.002f)
                            maximum = Mathf.Max(maximum, 100f * Mathf.Abs(node.bone.localPosition.magnitude / node.restLength - 1f));
            return maximum;
        }

        void Check(bool condition, string message) { if (!condition) failures.Add(message); }
        static void Require(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); }

        void ReceiveLog(string message, string stack, LogType type)
        {
            if (type == LogType.Error || type == LogType.Exception || type == LogType.Assert) errors.Add(message + "\n" + stack);
            else if (type == LogType.Warning) warnings.Add(message);
        }

        void OnDestroy() => Application.logMessageReceived -= ReceiveLog;
    }
}
