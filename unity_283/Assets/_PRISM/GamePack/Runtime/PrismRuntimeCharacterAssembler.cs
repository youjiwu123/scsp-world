using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Rendering;
using Debug = UnityEngine.Debug;
using Object = UnityEngine.Object;

namespace Prism283.GamePack
{
    public sealed class PrismRuntimeCharacterRequest
    {
        public int charaId;
        public string dressModule;
        public string hairModule;
        public List<string> accessoryModules = new List<string>();
        public Dictionary<string, int> switchSelections = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);
        public bool isLiveWearable = true;
        public string label;
    }

    public sealed class PrismRuntimeBuildStats
    {
        public double totalMs;
        public double bundleLoadMs;
        public double instantiateAndBindMs;
        public double materialRemapMs;
        public double clothBindMs;
        public int acquiredBundleRefs;
        public int remappedMaterials;
        public int headOverridesApplied;
        public int clothGroupsCount;
        public int capsuleCollidersCount;
        public int pinkMaterialCount;
        public int missingTangentMeshes;
        public int totalSkinnedMeshes;
        public bool accessoryTeethReplacedHeadTeeth;
        public List<string> switchModelLog = new List<string>();
        public List<string> notes = new List<string>();
    }

    public sealed class PrismRuntimeCharacterHandle : IDisposable
    {
        public GameObject Root { get; internal set; }
        public GameObject BodyModule { get; internal set; }
        public GameObject HeadModule { get; internal set; }
        public GameObject HairModule { get; internal set; }
        public PrismExpressionAndMouthDriver FaceDriver { get; internal set; }
        public PrismClothAndColliderDriver ClothDriver { get; internal set; }
        public PrismRuntimeBuildStats Stats { get; internal set; }

        readonly PrismBundleVault vault;
        internal readonly List<string> acquiredBundles = new List<string>();
        internal readonly List<Material> ownedMaterials = new List<Material>();
        internal readonly Dictionary<string, List<List<GameObject>>> switchModelGroups =
            new Dictionary<string, List<List<GameObject>>>(StringComparer.OrdinalIgnoreCase);
        bool disposed;

        internal PrismRuntimeCharacterHandle(PrismBundleVault vault)
        {
            this.vault = vault;
        }

        public bool SetSwitchModel(string switchId, int unitIndex)
        {
            if (string.IsNullOrEmpty(switchId) || !switchModelGroups.TryGetValue(switchId, out var units) || units.Count == 0)
                return false;
            int clamped = Mathf.Clamp(unitIndex, 0, units.Count - 1);
            for (int u = 0; u < units.Count; u++)
            {
                bool active = u == clamped;
                foreach (var go in units[u])
                {
                    if (go) go.SetActive(active);
                }
            }
            return true;
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;

            if (Root)
            {
                if (Application.isPlaying) Object.Destroy(Root);
                else Object.DestroyImmediate(Root);
                Root = null;
            }

            for (int i = 0; i < ownedMaterials.Count; i++)
            {
                if (ownedMaterials[i])
                {
                    if (Application.isPlaying) Object.Destroy(ownedMaterials[i]);
                    else Object.DestroyImmediate(ownedMaterials[i]);
                }
            }
            ownedMaterials.Clear();

            vault?.ReleaseBatch(acquiredBundles);
            acquiredBundles.Clear();
            switchModelGroups.Clear();
        }
    }

    /// <summary>
    /// Pure runtime modular character assembler loading directly from .scsp-cache AssetBundles.
    /// Zero UnityEditor APIs. Full parity with Dialogue A PRISM/* shaders + Dialogue B P0/P1/P2/M1 rules.
    /// </summary>
    public sealed partial class PrismRuntimeCharacterAssembler
    {
        readonly PrismG0Manifest manifest;
        readonly PrismBundleVault vault;
        readonly PrismShaderRegistry registry;

        public PrismRuntimeCharacterAssembler(PrismG0Manifest manifest, PrismBundleVault vault, PrismShaderRegistry registry)
        {
            this.manifest = manifest ?? throw new ArgumentNullException(nameof(manifest));
            this.vault = vault ?? throw new ArgumentNullException(nameof(vault));
            this.registry = registry ?? throw new ArgumentNullException(nameof(registry));
            this.registry.WarmUpIfNeeded();
        }

        public PrismRuntimeCharacterHandle Assemble(PrismRuntimeCharacterRequest req)
        {
            if (req == null) throw new ArgumentNullException(nameof(req));

            var swTotal = Stopwatch.StartNew();
            var stats = new PrismRuntimeBuildStats();
            var handle = new PrismRuntimeCharacterHandle(vault) { Stats = stats };

            var charInfo = manifest.GetCharacter(req.charaId);
            Color faceSkinBright = ParseHex(charInfo.faceSkinBright, new Color(0.502f, 0.502f, 0.502f, 1f));
            Color faceSkinDark = ParseHex(charInfo.faceSkinDark, new Color(0.425f, 0.295f, 0.282f, 1f));
            Color bodySkinBright = ParseHex(charInfo.bodySkinBright, new Color(0.502f, 0.502f, 0.502f, 1f));
            Color bodySkinDark = ParseHex(charInfo.bodySkinDark, new Color(0.422f, 0.290f, 0.276f, 1f));

            string headName = $"m_head_{req.charaId:00}";
            var moduleNames = new List<string> { req.dressModule, headName, req.hairModule };
            if (req.accessoryModules != null)
            {
                foreach (var a in req.accessoryModules)
                    if (!string.IsNullOrEmpty(a)) moduleNames.Add(a);
            }

            // Material asset reference -> MaterialMeta lookup (exact AssetBundle object identity!)
            var matObjToMeta = new Dictionary<Material, MaterialMeta>();
            var matNameToMeta = new Dictionary<string, MaterialMeta>(StringComparer.OrdinalIgnoreCase);
            var matBundleToObj = new Dictionary<string, Material>(StringComparer.OrdinalIgnoreCase);
            var clonedMats = new Dictionary<Material, Material>();

            var root = new GameObject($"Runtime_{req.charaId:00}_{req.dressModule}");
            handle.Root = root;

            try
            {
                // Phase 1: Acquire all required bundles (deps first so Unity resolves cross-bundle PPtrs!)
                var swBundles = Stopwatch.StartNew();
                var loadedModulePrefabs = new Dictionary<string, (GameObject prefab, ModuleMeta meta)>(StringComparer.OrdinalIgnoreCase);

                void AcquireTracked(string logical)
                {
                    if (string.IsNullOrEmpty(logical)) return;
                    if (!manifest.bundles.ContainsKey(logical)) return;
                    vault.Acquire(logical);
                    handle.acquiredBundles.Add(logical);
                }

                foreach (var modName in moduleNames)
                {
                    var meta = manifest.GetModule(modName);
                    if (meta == null) throw new InvalidDataException($"Module '{modName}' missing from manifest.");

                    // Acquire non-mat dependencies (textures, fbx, assets) first
                    foreach (var d in meta.deps)
                    {
                        if (!d.EndsWith(".mat", StringComparison.OrdinalIgnoreCase))
                            AcquireTracked(d);
                    }
                    // Acquire material dependencies and register exact Material -> MaterialMeta identity
                    foreach (var d in meta.deps)
                    {
                        if (!d.EndsWith(".mat", StringComparison.OrdinalIgnoreCase)) continue;
                        AcquireTracked(d);
                        RegisterMatBundle(d);
                    }
                    // Also acquire any headOverride material bundles (e.g. applyMaterialDataList)
                    if (meta.headOverrides != null)
                    {
                        foreach (var ov in meta.headOverrides)
                        {
                            if (ov.matBundles == null) continue;
                            foreach (var mb in ov.matBundles)
                            {
                                AcquireTracked(mb);
                                RegisterMatBundle(mb);
                            }
                        }
                    }

                    // Now acquire the prefab bundle itself
                    AcquireTracked(meta.prefabBundle);
                    if (vault.TryGetLoaded(meta.prefabBundle, out var prefabAb))
                    {
                        var prefabs = prefabAb.LoadAllAssets<GameObject>();
                        GameObject mainPrefab = prefabs.FirstOrDefault(g => g.name.Equals(modName, StringComparison.OrdinalIgnoreCase))
                            ?? prefabs.FirstOrDefault();
                        if (!mainPrefab) throw new InvalidDataException($"No GameObject prefab inside bundle {meta.prefabBundle}");
                        loadedModulePrefabs[modName] = (mainPrefab, meta);
                    }
                }
                swBundles.Stop();
                stats.bundleLoadMs = swBundles.Elapsed.TotalMilliseconds;
                stats.acquiredBundleRefs = handle.acquiredBundles.Count;

                void RegisterMatBundle(string matLogical)
                {
                    if (matBundleToObj.ContainsKey(matLogical)) return;
                    if (!vault.TryGetLoaded(matLogical, out var mab)) return;
                    var mm = manifest.GetMaterial(matLogical);
                    var mats = mab.LoadAllAssets<Material>();
                    if (mats != null && mats.Length > 0)
                    {
                        var m = mats[0];
                        matBundleToObj[matLogical] = m;
                        if (mm != null)
                        {
                            matObjToMeta[m] = mm;
                            if (!string.IsNullOrEmpty(mm.name)) matNameToMeta[mm.name] = mm;
                        }
                    }
                }

                // Phase 2: Instantiate modules & bind skeletons
                var swInst = Stopwatch.StartNew();
                var clothInputs = new List<PrismRuntimeClothBinder.ModuleBindingInput>();
                var allHeadOverrides = new List<(string sourceModel, HeadOverrideMeta ov)>();

                GameObject InstantiateModule(string modName)
                {
                    var (prefab, meta) = loadedModulePrefabs[modName];
                    var go = Object.Instantiate(prefab, root.transform, false);
                    go.name = modName;
                    // Hide any MaterialHolder carrier branches immediately
                    foreach (var t in go.GetComponentsInChildren<Transform>(true))
                    {
                        if (t != go.transform && t.name.Equals("MaterialHolder", StringComparison.OrdinalIgnoreCase))
                            t.gameObject.SetActive(false);
                    }
                    clothInputs.Add(new PrismRuntimeClothBinder.ModuleBindingInput { module = go, meta = meta });
                    return go;
                }

                var body = InstantiateModule(req.dressModule);
                handle.BodyModule = body;
                var skeleton = new RuntimeSkeleton(body);
                Transform headBone = skeleton.Named("Head");

                var head = InstantiateModule(headName);
                handle.HeadModule = head;
                skeleton.Bind(head);
                skeleton.AddMissingBonesFrom(head);

                var hair = InstantiateModule(req.hairModule);
                handle.HairModule = hair;
                skeleton.Bind(hair);

                bool hasAccessoryTeeth = false;
                if (req.accessoryModules != null)
                {
                    foreach (var accName in req.accessoryModules)
                    {
                        if (string.IsNullOrEmpty(accName)) continue;
                        var accObj = InstantiateModule(accName);
                        skeleton.Bind(accObj);

                        if (accObj.GetComponentsInChildren<SkinnedMeshRenderer>(true)
                            .Any(r => r.name.Equals("teeth", StringComparison.OrdinalIgnoreCase) && r.gameObject.activeInHierarchy))
                        {
                            hasAccessoryTeeth = true;
                        }

                        var accMeta = loadedModulePrefabs[accName].meta;
                        if (accMeta.headOverrides != null)
                        {
                            foreach (var ov in accMeta.headOverrides)
                                allHeadOverrides.Add((accName, ov));
                        }
                    }
                }

                // P2-2: TeethJewelry replaces m_head_XX/teeth to prevent Z-fighting / occlusion
                if (hasAccessoryTeeth)
                {
                    foreach (var r in head.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                    {
                        if (r.name.Equals("teeth", StringComparison.OrdinalIgnoreCase))
                        {
                            r.gameObject.SetActive(false);
                            stats.accessoryTeethReplacedHeadTeeth = true;
                        }
                    }
                }

                // SwitchModel resolution (Shoes/RoomShoes, vogr01 Element0..3, etc.)
                var dressMeta = loadedModulePrefabs[req.dressModule].meta;
                ApplySwitchModels(handle, body, dressMeta, req, stats);

                // Fallback Shoes / RoomShoes mutual exclusion if dress had no SwitchModel for Shoes
                if (!handle.switchModelGroups.ContainsKey("Shoes"))
                {
                    Transform shoesTr = body.GetComponentsInChildren<Transform>(true)
                        .FirstOrDefault(t => t.name.Equals("shoes", StringComparison.OrdinalIgnoreCase));
                    Transform roomShoesTr = body.GetComponentsInChildren<Transform>(true)
                        .FirstOrDefault(t => t.name.Equals("RoomShoes", StringComparison.OrdinalIgnoreCase));
                    if (shoesTr && roomShoesTr)
                    {
                        shoesTr.gameObject.SetActive(req.isLiveWearable);
                        roomShoesTr.gameObject.SetActive(!req.isLiveWearable);
                    }
                }

                if (!body.GetComponent<Animator>()) body.AddComponent<Animator>();
                foreach (var smr in root.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    smr.quality = SkinQuality.Bone4;
                    stats.totalSkinnedMeshes++;
                    if (smr.sharedMesh && !smr.sharedMesh.HasVertexAttribute(VertexAttribute.Tangent))
                    {
                        stats.missingTangentMeshes++;
                        EnsureMeshTangentsRuntime(smr.sharedMesh);
                    }
                }
                swInst.Stop();
                stats.instantiateAndBindMs = swInst.Elapsed.TotalMilliseconds;

                // Phase 3: Material Takeover to sealed PRISM/* shaders + P2 Head Material Overrides
                var swMat = Stopwatch.StartNew();

                Material RemapAndCloneMaterial(Material srcMat, MaterialMeta explicitMeta = null)
                {
                    if (!srcMat) return null;
                    if (clonedMats.TryGetValue(srcMat, out var cached)) return cached;

                    MaterialMeta meta = explicitMeta;
                    if (meta == null) matObjToMeta.TryGetValue(srcMat, out meta);
                    if (meta == null) matNameToMeta.TryGetValue(srcMat.name, out meta);

                    var clone = ClonePrismMaterial(srcMat, meta, faceSkinBright, faceSkinDark, bodySkinBright, bodySkinDark, stats);
                    handle.ownedMaterials.Add(clone);
                    clonedMats[srcMat] = clone;
                    stats.remappedMaterials++;
                    return clone;
                }

                // Remap all module renderers
                foreach (var r in root.GetComponentsInChildren<Renderer>(true))
                {
                    var sm = r.sharedMaterials;
                    if (sm == null || sm.Length == 0) continue;
                    var replaced = new Material[sm.Length];
                    for (int i = 0; i < sm.Length; i++)
                        replaced[i] = RemapAndCloneMaterial(sm[i]);
                    r.sharedMaterials = replaced;
                }

                // Apply P2 Head Material Overrides (Contact lenses 8xxxx, Makeup 9xxxx, Eyepatches 1xxxx)
                stats.headOverridesApplied = ApplyHeadMaterialOverrides(
                    head, allHeadOverrides, matBundleToObj, RemapAndCloneMaterial, handle.ownedMaterials);

                swMat.Stop();
                stats.materialRemapMs = swMat.Elapsed.TotalMilliseconds;

                // Phase 4: PlaneDropShadow, PrismExpressionAndMouthDriver, AngelRingController, Proportions
                var plane = GameObject.CreatePrimitive(PrimitiveType.Quad);
                plane.name = "PlaneDropShadow";
                plane.transform.SetParent(root.transform, false);
                var col = plane.GetComponent<Collider>();
                if (col)
                {
                    if (Application.isPlaying) Object.Destroy(col); else Object.DestroyImmediate(col);
                }
                plane.transform.localPosition = new Vector3(0f, 0.004f, -0.02f);
                plane.transform.localRotation = Quaternion.Euler(90f, 0f, 0f);
                plane.transform.localScale = new Vector3(0.84f, 0.84f, 1f);
                var dropMat = BuildPlaneDropShadowMaterial();
                handle.ownedMaterials.Add(dropMat);
                plane.GetComponent<MeshRenderer>().sharedMaterial = dropMat;

                var faceDriver = root.AddComponent<PrismExpressionAndMouthDriver>();
                handle.FaceDriver = faceDriver;
                faceDriver.regularHair = hair;
                Transform uprightHead = head.GetComponentsInChildren<Transform>(true)
                    .FirstOrDefault(t => t.name.Equals("Head", StringComparison.OrdinalIgnoreCase)) ?? headBone;
                faceDriver.head = uprightHead;
                faceDriver.headLocalForward = uprightHead.InverseTransformDirection(root.transform.forward);

                var hairMat = hair.GetComponentsInChildren<SkinnedMeshRenderer>(true)
                    .SelectMany(r => r.sharedMaterials)
                    .FirstOrDefault(m => m && m.HasProperty("_CenterPos") && m.HasProperty("_Radius"));
                if (hairMat)
                {
                    Vector3 center = hairMat.GetVector("_CenterPos");
                    faceDriver.headCenterOffset = uprightHead.InverseTransformPoint(root.transform.TransformPoint(center));
                    faceDriver.radius = hairMat.GetFloat("_Radius");
                    Vector3 planeDelta = hairMat.GetVector("_PlanePoint") - hairMat.GetVector("_ReferencePoint");
                    faceDriver.headPlaneOffset = uprightHead.InverseTransformVector(root.transform.TransformVector(planeDelta));
                    faceDriver.headPlaneNormal = uprightHead.InverseTransformDirection(root.transform.TransformDirection(hairMat.GetVector("_PlaneNormal")));
                }

                // Exact per-hair AngelRingController from manifest
                var hairMeta = loadedModulePrefabs[req.hairModule].meta;
                if (hairMeta.angelRing != null)
                {
                    var ar = hairMeta.angelRing;
                    faceDriver.tiltTopRate = Mathf.Clamp(ar.tiltTopRate, 0f, 0.95f);
                    if (ar.sphereRadius > 0.01f) faceDriver.radius = ar.sphereRadius;
                    if (ar.offset != null && ar.offset.Length >= 3)
                    {
                        Transform baseTr = hair.GetComponentsInChildren<Transform>(true)
                            .FirstOrDefault(t => t.name.Equals(ar.baseObjectName ?? "hair_boneGp", StringComparison.OrdinalIgnoreCase))
                            ?? hair.GetComponentsInChildren<Transform>(true)
                                .FirstOrDefault(t => t.name.Equals("hair_boneGp", StringComparison.OrdinalIgnoreCase));
                        if (baseTr)
                        {
                            Vector3 worldCenter = baseTr.TransformPoint(new Vector3(ar.offset[0], ar.offset[1], ar.offset[2]));
                            faceDriver.headCenterOffset = uprightHead.InverseTransformPoint(worldCenter);
                        }
                    }
                }

                // Apply official CharacterInfos proportions BEFORE binding cloth (exact same order as Dialogue B!)
                ApplyCharacterProportions(root, body, head, hair, headBone, uprightHead, charInfo);

                // Phase 5: Runtime Cloth & Collider Binding from JSON
                var swCloth = Stopwatch.StartNew();
                var clothDriver = PrismRuntimeClothBinder.Bind(root, body, head, clothInputs, charInfo.shape);
                handle.ClothDriver = clothDriver;
                stats.clothGroupsCount = clothDriver.clothGroups.Count;
                stats.capsuleCollidersCount = clothDriver.colliders.Count;
                swCloth.Stop();
                stats.clothBindMs = swCloth.Elapsed.TotalMilliseconds;

                root.transform.localScale = Vector3.one * charInfo.heightScale;

                faceDriver.RefreshParts();

                // Audit active renderers for pink/error shaders
                foreach (var r in root.GetComponentsInChildren<Renderer>(true))
                {
                    if (!r.gameObject.activeInHierarchy || !r.enabled) continue;
                    foreach (var m in r.sharedMaterials)
                    {
                        if (!m || !m.shader || m.shader.name == "Hidden/InternalErrorShader")
                        {
                            stats.pinkMaterialCount++;
                            stats.notes.Add($"PINK/ERROR mat on '{r.name}': {(m ? m.name : "null")} (shader={(m && m.shader ? m.shader.name : "null")})");
                        }
                    }
                }

                swTotal.Stop();
                stats.totalMs = swTotal.Elapsed.TotalMilliseconds;
                return handle;
            }
            catch
            {
                handle.Dispose();
                throw;
            }
        }

        void ApplySwitchModels(
            PrismRuntimeCharacterHandle handle,
            GameObject body,
            ModuleMeta dressMeta,
            PrismRuntimeCharacterRequest req,
            PrismRuntimeBuildStats stats)
        {
            if (dressMeta?.switchModels == null || dressMeta.switchModels.Count == 0) return;

            var byName = body.GetComponentsInChildren<Transform>(true)
                .ToLookup(t => t.name, StringComparer.OrdinalIgnoreCase);

            foreach (var sm in dressMeta.switchModels)
            {
                if (string.IsNullOrEmpty(sm.switchId) || sm.units == null || sm.units.Count == 0) continue;

                var unitGos = new List<List<GameObject>>();
                for (int u = 0; u < sm.units.Count; u++)
                {
                    var list = new List<GameObject>();
                    foreach (var goName in sm.units[u])
                    {
                        foreach (var t in byName[goName])
                            list.Add(t.gameObject);
                    }
                    unitGos.Add(list);
                }
                handle.switchModelGroups[sm.switchId] = unitGos;

                int selected = 0;
                if (req.switchSelections != null && req.switchSelections.TryGetValue(sm.switchId, out int requested))
                {
                    selected = requested;
                }
                else if (sm.switchId.Equals("Shoes", StringComparison.OrdinalIgnoreCase))
                {
                    selected = req.isLiveWearable ? 0 : 1;
                }

                handle.SetSwitchModel(sm.switchId, selected);
                stats.switchModelLog.Add($"{sm.switchId}=unit[{selected}]/{unitGos.Count}");
            }
        }

        int ApplyHeadMaterialOverrides(
            GameObject head,
            List<(string sourceModel, HeadOverrideMeta ov)> overrides,
            Dictionary<string, Material> matBundleToObj,
            Func<Material, MaterialMeta, Material> remapAndClone,
            List<Material> ownedMaterials, Func<string, MaterialMeta> getMaterial = null)
        {
            if (!head || overrides == null || overrides.Count == 0) return 0;

            var headRenderers = head.GetComponentsInChildren<Renderer>(true);
            var origMatNames = new Dictionary<Renderer, string[]>();
            bool hasLeftIrisUV = false, hasRightIrisUV = false;
            Vector4 origLeftIrisUV = Vector4.zero, origRightIrisUV = Vector4.zero;

            foreach (var r in headRenderers)
            {
                var sm = r.sharedMaterials;
                origMatNames[r] = sm.Select(m => m ? m.name : "").ToArray();
                if (r.name.Equals("eyesclera_L", StringComparison.OrdinalIgnoreCase))
                {
                    var m = sm.FirstOrDefault(x => x && x.HasProperty("_IrisUV"));
                    if (m) { origLeftIrisUV = m.GetVector("_IrisUV"); hasLeftIrisUV = true; }
                }
                else if (r.name.Equals("eyesclera_R", StringComparison.OrdinalIgnoreCase))
                {
                    var m = sm.FirstOrDefault(x => x && x.HasProperty("_IrisUV"));
                    if (m) { origRightIrisUV = m.GetVector("_IrisUV"); hasRightIrisUV = true; }
                }
            }

            List<Renderer> ResolveTargets(string targetId, string firstLogicalMat)
            {
                string tid = (targetId ?? "").ToLowerInvariant();
                string matStem = Path.GetFileNameWithoutExtension(firstLogicalMat ?? "").ToLowerInvariant();
                bool matIsLeftOnly = matStem.EndsWith("_l") || matStem.EndsWith("_off_l") || matStem.EndsWith("_offb_l");
                bool matIsRightOnly = matStem.EndsWith("_r") || matStem.EndsWith("_off_r") || matStem.EndsWith("_offb_r");

                bool Matches(Renderer r)
                {
                    string rn = r.name.ToLowerInvariant();
                    switch (tid)
                    {
                        case "m_eye_l": return rn == "eyesclera_l";
                        case "m_eye_r": return rn == "eyesclera_r";
                        case "m_face": return rn == "face" || rn == "face_close";
                        case "m_faceline": return rn == "faceline";
                        case "m_eyelash_l": return rn == "eyelash_l" || rn == "eyelashop_l";
                        case "m_eyelash_r": return rn == "eyelash_r" || rn == "eyelashop_r";
                        case "m_eyelash":
                            if (matIsLeftOnly) return rn == "eyelash_l" || rn == "eyelashop_l";
                            if (matIsRightOnly) return rn == "eyelash_r" || rn == "eyelashop_r";
                            return rn == "eyelash_l" || rn == "eyelash_r" || rn == "eyelashop_l" || rn == "eyelashop_r";
                        case "m_eyebrow_l": return rn == "eyebrow_l";
                        case "m_eyebrow_r": return rn == "eyebrow_r";
                        case "m_eyebrow":
                            if (matIsLeftOnly) return rn == "eyebrow_l";
                            if (matIsRightOnly) return rn == "eyebrow_r";
                            return rn == "eyebrow_l" || rn == "eyebrow_r";
                        case "m_eyehole":
                            if (matIsLeftOnly) return rn == "eye_hole_l";
                            if (matIsRightOnly) return rn == "eye_hole_r";
                            return rn == "eye_hole_l" || rn == "eye_hole_r";
                        default:
                            return origMatNames.TryGetValue(r, out var arr) &&
                                   arr.Any(mn => mn.Equals(targetId, StringComparison.OrdinalIgnoreCase));
                    }
                }
                return headRenderers.Where(Matches).ToList();
            }

            int applied = 0;
            foreach (var item in overrides.OrderBy(x => x.ov.applyOrder).ThenBy(x => x.ov.sequenceIndex))
            {
                var ov = item.ov;
                if (ov.matBundles == null || ov.matBundles.Count == 0) continue;
                var targets = ResolveTargets(ov.targetId, ov.matBundles[0]);
                if (targets.Count == 0) continue;

                foreach (var target in targets)
                {
                    bool isRightEye = target.name.Equals("eyesclera_R", StringComparison.OrdinalIgnoreCase);
                    bool isLeftEye = target.name.Equals("eyesclera_L", StringComparison.OrdinalIgnoreCase);
                    var newMats = new Material[ov.matBundles.Count];
                    bool allOk = true;

                    for (int i = 0; i < ov.matBundles.Count; i++)
                    {
                        string mb = ov.matBundles[i];
                        if (!matBundleToObj.TryGetValue(mb, out var rawMat) || !rawMat)
                        {
                            allOk = false;
                            break;
                        }
                        var mat = remapAndClone(rawMat, (getMaterial ?? manifest.GetMaterial)(mb));
                        if (!mat) { allOk = false; break; }

                        // Protect per-eye _IrisUV calibration (right eye clone + cross-chara left eye calibration)
                        if (mat.HasProperty("_IrisUV"))
                        {
                            if (isRightEye && hasRightIrisUV)
                            {
                                var eyeClone = new Material(mat) { name = mat.name + "_eyeR" };
                                eyeClone.SetVector("_IrisUV", origRightIrisUV);
                                ownedMaterials.Add(eyeClone);
                                mat = eyeClone;
                            }
                            else if (isLeftEye && hasLeftIrisUV && Vector4.Distance(mat.GetVector("_IrisUV"), origLeftIrisUV) > 1e-4f)
                            {
                                var eyeClone = new Material(mat) { name = mat.name + "_eyeL" };
                                eyeClone.SetVector("_IrisUV", origLeftIrisUV);
                                ownedMaterials.Add(eyeClone);
                                mat = eyeClone;
                            }
                        }
                        newMats[i] = mat;
                    }

                    if (allOk)
                    {
                        target.sharedMaterials = newMats;
                        applied++;
                    }
                }
            }
            return applied;
        }

        static void ApplyCharacterProportions(
            GameObject root,
            GameObject body,
            GameObject head,
            GameObject hair,
            Transform headBone,
            Transform uprightHead,
            CharacterProfile charInfo)
        {
            const float armScale = 0.95f;
            const float handScale = 0.90f;

            foreach (var smr in body.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                var mesh = smr.sharedMesh;
                if (!mesh) continue;
                for (int bi = 0; bi < mesh.blendShapeCount; bi++)
                {
                    string bsn = mesh.GetBlendShapeName(bi);
                    if (bsn.Equals("bust_up", StringComparison.OrdinalIgnoreCase) ||
                        bsn.EndsWith(".bust_up", StringComparison.OrdinalIgnoreCase))
                        smr.SetBlendShapeWeight(bi, charInfo.shape * 100f);
                }
            }

            foreach (var armName in new[] { "LeftArm", "RightArm" })
            {
                var armBone = body.GetComponentsInChildren<Transform>(true)
                    .FirstOrDefault(t => t.name.Equals(armName, StringComparison.OrdinalIgnoreCase));
                if (armBone) armBone.localScale = Vector3.one * armScale;
            }
            foreach (var handName in new[] { "LeftHand", "RightHand" })
            {
                var handBone = body.GetComponentsInChildren<Transform>(true)
                    .FirstOrDefault(t => t.name.Equals(handName, StringComparison.OrdinalIgnoreCase));
                if (handBone) handBone.localScale = Vector3.one * (handScale / armScale);
            }

            Vector3 headScaleVec = Vector3.one * charInfo.headShape;
            if (headBone)
            {
                headBone.localScale = headScaleVec;
                foreach (Transform moduleRoot in root.transform)
                {
                    if (moduleRoot == body.transform) continue;
                    foreach (var pc in moduleRoot.GetComponentsInChildren<ParentConstraint>(true))
                    {
                        if (pc.sourceCount == 0) continue;
                        Transform src = pc.GetSource(0).sourceTransform;
                        bool onHead = src && (src.IsChildOf(headBone) || (uprightHead && src.IsChildOf(uprightHead)));
                        if (!onHead) continue;
                        bool ancestorAlreadyScaled = false;
                        for (Transform p = pc.transform.parent; p && p != moduleRoot; p = p.parent)
                        {
                            var ppc = p.GetComponent<ParentConstraint>();
                            if (ppc && ppc.sourceCount > 0 && ppc.GetSource(0).sourceTransform &&
                                (ppc.GetSource(0).sourceTransform.IsChildOf(headBone) || (uprightHead && ppc.GetSource(0).sourceTransform.IsChildOf(uprightHead))))
                            {
                                ancestorAlreadyScaled = true;
                                break;
                            }
                        }
                        if (!ancestorAlreadyScaled) pc.transform.localScale = headScaleVec;
                    }
                }
            }

            if (uprightHead && uprightHead != headBone) uprightHead.localScale = headScaleVec;
            Transform hairHead = hair.GetComponentsInChildren<Transform>(true)
                .FirstOrDefault(t => t.name.Equals("Head", StringComparison.OrdinalIgnoreCase));
            if (hairHead && hairHead != headBone) hairHead.localScale = headScaleVec;
        }

        Material BuildPlaneDropShadowMaterial()
        {
            var sh = registry.ResolveShader("Universal Render Pipeline/Unlit");
            var mat = new Material(sh) { name = "PlaneDropShadow_Runtime" };
            if (registry.planeDropShadowTexture)
            {
                mat.SetTexture("_BaseMap", registry.planeDropShadowTexture);
                if (mat.HasProperty("_MainTex")) mat.SetTexture("_MainTex", registry.planeDropShadowTexture);
            }
            var shadowCol = new Color(0.04717f, 0.0465f, 0.0465f, 0.28f);
            mat.SetColor("_BaseColor", shadowCol);
            if (mat.HasProperty("_Color")) mat.SetColor("_Color", shadowCol);
            mat.SetFloat("_Surface", 1f);
            mat.SetFloat("_Blend", 0f);
            mat.SetFloat("_BlendOp", 0f);
            mat.SetFloat("_AlphaClip", 0f);
            mat.SetFloat("_AlphaToMask", 0f);
            mat.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
            mat.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
            mat.SetFloat("_SrcBlendAlpha", (float)BlendMode.One);
            mat.SetFloat("_DstBlendAlpha", (float)BlendMode.OneMinusSrcAlpha);
            mat.SetFloat("_ZWrite", 0f);
            mat.SetFloat("_Cull", 0f);
            mat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            mat.SetOverrideTag("RenderType", "Transparent");
            mat.SetShaderPassEnabled("DepthOnly", false);
            mat.SetShaderPassEnabled("ShadowCaster", false);
            mat.SetShaderPassEnabled("MotionVectors", false);
            mat.SetFloat("_QueueOffset", 2f);
            mat.renderQueue = 3002;
            return mat;
        }

        Material ClonePrismMaterial(Material srcMat, MaterialMeta meta, Color faceSkinBright, Color faceSkinDark,
            Color bodySkinBright, Color bodySkinDark, PrismRuntimeBuildStats stats)
        {
            int origQueue = srcMat.renderQueue;
            var clone = new Material(srcMat) { name = srcMat.name };

            string lower = (clone.name ?? "").ToLowerInvariant();
            string shaderName = meta != null && !string.IsNullOrEmpty(meta.shader)
                ? meta.shader
                : InferFallbackShader(lower);

            Shader targetShader = registry.ResolveShader(shaderName);
            if (targetShader != null)
            {
                clone.shader = targetShader;
                clone.renderQueue = (meta != null && meta.renderQueue >= 0) ? meta.renderQueue : origQueue;
                if (shaderName == "PRISM/FakeShadow")
                {
                    // PRISM/FakeShadow is a Transparent-queue (3000) stencil-masked bangs shadow overlay.
                    // Never inherit missing-shader origQueue=2000 (which draws before PRISM/Hair q=2001
                    // with ZWrite=1 and punches a peach depth-hole through FrontHair bangs in Standalone builds!).
                    clone.renderQueue = targetShader.renderQueue;
                    if (clone.HasProperty("_ZWrite")) clone.SetFloat("_ZWrite", 0f);
                }
            }
            else
            {
                stats.notes.Add($"Missing shader '{shaderName}' for material '{clone.name}'");
            }

            // Keywords & special shader rules (Dialogue B P0/P1/P2 exact parity)
            bool specOn = (meta != null && meta.specularOn) ||
                          (clone.HasProperty("_SPECULAR") && clone.GetFloat("_SPECULAR") > 0f);
            if (specOn) clone.EnableKeyword("_SPECULAR_ON");

            // 28-character official skin tone profile
            bool isFaceMat = lower == "m_face" || lower == "m_faceline" || lower.StartsWith("m_face_");
            bool isBodySkinMat = lower.Contains("_skin_") && !lower.Contains("_bloom");
            if ((isFaceMat || isBodySkinMat) && clone.HasProperty("_DarkColor") && clone.HasProperty("_BrightColor"))
            {
                Vector4 dark = clone.GetVector("_DarkColor");
                bool isNeutralDark = Mathf.Abs(dark.x - 0.5f) < 0.003f &&
                                     Mathf.Abs(dark.y - 0.5f) < 0.003f &&
                                     Mathf.Abs(dark.z - 0.5f) < 0.003f;
                if (isFaceMat)
                {
                    if (isNeutralDark) clone.SetColor("_DarkColor", faceSkinDark);
                    clone.SetColor("_BrightColor", faceSkinBright);
                }
                else
                {
                    if (isNeutralDark) clone.SetColor("_DarkColor", bodySkinDark);
                    clone.SetColor("_BrightColor", bodySkinBright);
                }
            }

            // Eyebrows & eyelashes
            if (lower == "m_eyebrow" || lower.StartsWith("m_eyebrow_") || lower.StartsWith("m_eyelash"))
            {
                if (clone.HasProperty("_PrismBrow")) clone.SetFloat("_PrismBrow", 1f);
                if (shaderName == "PRISM/CharacterOutline")
                    clone.SetShaderPassEnabled("LB_Outline02", false);
            }

            // Tinted glasses lenses & cheek blush (NormalTextureMaskBlend StencilReadMask sync)
            if (shaderName == "PRISM/NormalTextureMaskBlend" && clone.HasProperty("_StencilReadMask") && clone.HasProperty("_StencilRef"))
            {
                if (meta == null || !meta.hasStencilReadMask)
                    clone.SetFloat("_StencilReadMask", clone.GetFloat("_StencilRef"));
            }

            clone.SetShaderPassEnabled("GreaterDepth", false);

            // Ensure AngelRing Cubemap is bound on Hair/HairBloom
            if ((shaderName == "PRISM/Hair" || shaderName == "PRISM/HairBloom") && clone.HasProperty("_AngelRingTex"))
            {
                bool zeroRing = clone.HasProperty("_AngelRingColor") && clone.GetColor("_AngelRingColor").maxColorComponent <= 1e-4f;
                if (!zeroRing && clone.GetTexture("_AngelRingTex") == null)
                {
                    var cube = registry.ResolveHairRing(meta?.angelRingTex);
                    if (cube) clone.SetTexture("_AngelRingTex", cube);
                }
            }

            // Boost texture anisotropy to 16 for crisp 4K oblique angles
            BoostMaterialTextureAniso(clone);
            return clone;
        }

        static void BoostMaterialTextureAniso(Material mat)
        {
            if (!mat || !mat.shader) return;
            var sh = mat.shader;
            int count = sh.GetPropertyCount();
            for (int i = 0; i < count; i++)
            {
                if (sh.GetPropertyType(i) != ShaderPropertyType.Texture) continue;
                int pid = sh.GetPropertyNameId(i);
                var tex = mat.GetTexture(pid) as Texture2D;
                if (tex == null) continue;
                if (tex.anisoLevel < 16)
                    tex.anisoLevel = 16;
                if (tex.filterMode == FilterMode.Bilinear)
                    tex.filterMode = FilterMode.Trilinear;
                string propName = sh.GetPropertyName(i) ?? "";
                bool isAuxMap = propName.IndexOf("Normal", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                propName.IndexOf("Bump", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                propName.IndexOf("Ramp", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                propName.IndexOf("Lut", StringComparison.OrdinalIgnoreCase) >= 0;
                if (!isAuxMap && tex.mipmapCount > 1 && tex.mipMapBias > -0.65f)
                    tex.mipMapBias = -0.65f;
            }
        }

        static void EnsureMeshTangentsRuntime(Mesh mesh)
        {
            if (!mesh || !mesh.isReadable) return;
            var verts = mesh.vertices;
            var norms = mesh.normals;
            if (norms == null || norms.Length != verts.Length)
            {
                mesh.RecalculateNormals();
                norms = mesh.normals;
            }
            var tangents = new Vector4[verts.Length];
            for (int i = 0; i < verts.Length; i++)
                tangents[i] = new Vector4(norms[i].x, norms[i].y, norms[i].z, 1f);
            mesh.tangents = tangents;
        }

        static string InferFallbackShader(string lowerMatName)
        {
            if (lowerMatName.Contains("hairshadow")) return "PRISM/FakeShadow";
            if (lowerMatName.Contains("holemouth") || lowerMatName.Contains("holeeye")) return "PRISM/HoleMouth";
            if (lowerMatName.Contains("mouth_inner")) return "PRISM/MaskedRigid";
            if (lowerMatName.Contains("m_eye_")) return "PRISM/EyeBall";
            if (lowerMatName.Contains("m_hair")) return "PRISM/Hair";
            if (lowerMatName.Contains("eyebrow") || lowerMatName.Contains("eyelash")) return "PRISM/CharacterUnlit";
            if (lowerMatName.Contains("cheek") || lowerMatName.Contains("lens") || lowerMatName.Contains("glass")) return "PRISM/NormalTextureMaskBlend";
            return "PRISM/CharacterOutline";
        }

        static Color ParseHex(string hex, Color fallback)
        {
            if (!string.IsNullOrEmpty(hex) && ColorUtility.TryParseHtmlString(hex, out Color c))
                return new Color(c.r, c.g, c.b, 1f);
            return fallback;
        }

        internal sealed class RuntimeSkeleton
        {
            readonly Dictionary<string, List<Transform>> byName;

            public RuntimeSkeleton(GameObject dress)
            {
                byName = dress.GetComponentsInChildren<Transform>(true)
                    .GroupBy(t => t.name, StringComparer.OrdinalIgnoreCase)
                    .ToDictionary(g => g.Key, g => g.ToList(), StringComparer.OrdinalIgnoreCase);
            }

            public void AddMissingBonesFrom(GameObject module)
            {
                if (!module) return;
                foreach (var g in module.GetComponentsInChildren<Transform>(true).GroupBy(t => t.name, StringComparer.OrdinalIgnoreCase))
                {
                    if (!byName.ContainsKey(g.Key))
                        byName[g.Key] = g.ToList();
                }
            }

            public Transform Named(string name)
            {
                if (!byName.TryGetValue(name, out var list) || list.Count != 1)
                    throw new InvalidDataException("Ambiguous or missing body bone " + name);
                return list[0];
            }

            public void Bind(GameObject module, Action<Transform, Transform> bindConstraint = null)
            {
                var mapped = new Dictionary<Transform, Transform>();
                bool isAcceModule = module.name.StartsWith("m_acce", StringComparison.OrdinalIgnoreCase);

                Transform Resolve(Transform bone)
                {
                    if (!bone || bone == module.transform) return bone;
                    if (mapped.TryGetValue(bone, out var found)) return found;

                    Transform parent = Resolve(bone.parent);
                    Transform target = null;
                    if (parent && parent != bone.parent) target = parent.Find(bone.name);
                    if (!target && byName.TryGetValue(bone.name, out var candidates) && candidates.Count == 1)
                        target = candidates[0];

                    if (!target && isAcceModule && byName.TryGetValue("Head", out var headCandidates) && headCandidates.Count == 1)
                    {
                        Transform dressHead = headCandidates[0];
                        bool isAcceGroup = bone.name.Equals("acce_boneGp", StringComparison.OrdinalIgnoreCase);
                        bool isAcceLeaf = bone.name.Equals("acce", StringComparison.OrdinalIgnoreCase);
                        if ((isAcceGroup && (!bone.Find("acce") || Vector3.Distance(bone.position, dressHead.position) < 0.2f)) ||
                            (isAcceLeaf && Vector3.Distance(bone.position, dressHead.position) < 0.35f))
                        {
                            (bindConstraint ?? ConstrainTo)(bone, dressHead);
                            mapped[bone] = bone;
                            return bone;
                        }
                    }

                    if (target && (Quaternion.Angle(bone.rotation, target.rotation) > 1f || Vector3.Distance(bone.position, target.position) > 0.01f))
                    {
                        (bindConstraint ?? ConstrainTo)(bone, target);
                        target = bone;
                    }
                    else if (!target)
                    {
                        if (parent && parent != bone.parent) (bindConstraint ?? ConstrainTo)(bone.parent, parent);
                        target = bone;
                    }

                    mapped[bone] = target;
                    return target;
                }

                static void ConstrainTo(Transform anchor, Transform source)
                {
                    if (anchor.GetComponent<ParentConstraint>()) return;
                    var constraint = anchor.gameObject.AddComponent<ParentConstraint>();
                    constraint.AddSource(new ConstraintSource { sourceTransform = source, weight = 1f });
                    constraint.SetTranslationOffset(0, source.InverseTransformPoint(anchor.position));
                    constraint.SetRotationOffset(0, (Quaternion.Inverse(source.rotation) * anchor.rotation).eulerAngles);
                    constraint.constraintActive = true;
                    constraint.locked = true;
                }

                foreach (var r in module.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    var old = r.bones;
                    var rebound = new Transform[old.Length];
                    for (int i = 0; i < old.Length; i++) rebound[i] = Resolve(old[i]);
                    r.rootBone = Resolve(r.rootBone);
                    r.bones = rebound;
                }
                foreach (var animator in module.GetComponentsInChildren<Animator>(true))
                    animator.enabled = false;
            }
        }
    }
}
