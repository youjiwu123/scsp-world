using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Animations;
using Object = UnityEngine.Object;

namespace Prism283.GamePack
{
    public sealed partial class PrismRuntimeCharacterAssembler
    {
        internal static void DestroyRuntimeObject(Object obj)
        {
            if (!obj) return;
            if (Application.isPlaying) Object.Destroy(obj);
            else Object.DestroyImmediate(obj);
        }

        internal sealed class ModuleInstance : IDisposable
        {
            readonly PrismBundleVault vault;
            readonly List<string> bundles = new List<string>();
            readonly List<Material> materials = new List<Material>();
            readonly Dictionary<Transform, ParentConstraint> constraints = new Dictionary<Transform, ParentConstraint>();
            readonly List<(SkinnedMeshRenderer renderer, Transform root, Transform[] bones)> sourceSkins =
                new List<(SkinnedMeshRenderer, Transform, Transform[])>();

            internal readonly Dictionary<string, Material> OverrideMaterials =
                new Dictionary<string, Material>(StringComparer.OrdinalIgnoreCase);
            internal readonly Dictionary<string, GameObject[][]> Switches =
                new Dictionary<string, GameObject[][]>(StringComparer.OrdinalIgnoreCase);
            internal readonly ModuleMeta Meta;
            internal GameObject Root { get; private set; }
            internal (Transform bone, Vector3 position, Quaternion rotation, Vector3 scale)[] Rest { get; private set; }

            internal ModuleInstance(PrismCatalogStore store, PrismBundleVault vault,
                PrismRuntimeCharacterAssembler assembler, CharacterProfile profile, string key, Transform staging)
            {
                this.vault = vault;
                Meta = store.GetModule(key) ?? throw new KeyNotFoundException("Module not found: " + key);
                try
                {
                    var deps = Meta.deps.Concat(Meta.headOverrides.SelectMany(ov => ov.matBundles))
                        .Distinct(StringComparer.OrdinalIgnoreCase)
                        .OrderBy(d => d.EndsWith(".mat", StringComparison.OrdinalIgnoreCase) ? 1 : 0);
                    var identity = new Dictionary<Material, MaterialMeta>();
                    var names = new Dictionary<string, MaterialMeta>(StringComparer.OrdinalIgnoreCase);
                    foreach (string dependency in deps)
                    {
                        var bundle = Acquire(dependency);
                        if (!dependency.EndsWith(".mat", StringComparison.OrdinalIgnoreCase)) continue;
                        var mm = store.GetMaterial(dependency);
                        var raw = bundle.LoadAllAssets<Material>().FirstOrDefault();
                        if (raw)
                        {
                            OverrideMaterials[dependency] = raw;
                            if (mm != null)
                            {
                                identity[raw] = mm;
                                names[raw.name] = mm;
                            }
                        }
                    }

                    var prefabs = Acquire(Meta.prefabBundle).LoadAllAssets<GameObject>();
                    var prefab = prefabs.FirstOrDefault(x => x.name.Equals(key, StringComparison.OrdinalIgnoreCase))
                        ?? prefabs.FirstOrDefault();
                    if (!prefab) throw new InvalidOperationException("Missing prefab in " + Meta.prefabBundle);
                    Root = Object.Instantiate(prefab, staging, false);
                    Root.name = key;
                    var transforms = Root.GetComponentsInChildren<Transform>(true);
                    foreach (var t in transforms)
                        if (t.name.Equals("MaterialHolder", StringComparison.OrdinalIgnoreCase)) t.gameObject.SetActive(false);

                    var byName = transforms.ToLookup(t => t.name, StringComparer.OrdinalIgnoreCase);
                    foreach (var model in Meta.switchModels)
                        Switches.Add(model.switchId, model.units.Select(unit => unit
                            .SelectMany(name => byName[name]).Select(t => t.gameObject).Distinct().ToArray()).ToArray());

                    var clones = new Dictionary<Material, Material>();
                    var stats = new PrismRuntimeBuildStats();
                    foreach (var renderer in Root.GetComponentsInChildren<Renderer>(true))
                    {
                        var slots = renderer.sharedMaterials;
                        for (int i = 0; i < slots.Length; i++)
                        {
                            var raw = slots[i];
                            if (!raw) continue;
                            if (!clones.TryGetValue(raw, out var clone))
                            {
                                if (!identity.TryGetValue(raw, out var mm)) names.TryGetValue(raw.name, out mm);
                                clone = assembler.CloneForActor(raw, mm, profile, stats);
                                clones.Add(raw, clone);
                                materials.Add(clone);
                            }
                            slots[i] = clone;
                        }
                        renderer.sharedMaterials = slots;
                        if (renderer is SkinnedMeshRenderer skin)
                        {
                            skin.quality = SkinQuality.Bone4;
                            if (skin.sharedMesh && !skin.sharedMesh.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.Tangent))
                                EnsureMeshTangentsRuntime(skin.sharedMesh);
                            sourceSkins.Add((skin, skin.rootBone, skin.bones));
                        }
                    }
                    if (stats.notes.Count > 0) throw new InvalidOperationException(string.Join("\n", stats.notes));
                    Rest = transforms.Select(t => (t, t.localPosition, t.localRotation, t.localScale)).ToArray();
                }
                catch { Dispose(); throw; }
            }

            AssetBundle Acquire(string name)
            {
                var result = vault.Acquire(name);
                if (!result) throw new InvalidOperationException("Missing bundle key for " + Meta.name);
                bundles.Add(name);
                return result;
            }

            internal void RestoreRest()
            {
                foreach (var (bone, position, rotation, scale) in Rest)
                    bone.SetLocalPositionAndRotation(position, rotation);
                foreach (var (bone, _, _, scale) in Rest)
                    bone.localScale = scale;
            }

            internal void Bind(RuntimeSkeleton skeleton)
            {
                foreach (var pc in constraints.Values) pc.constraintActive = false;
                foreach (var (renderer, root, bones) in sourceSkins)
                {
                    renderer.rootBone = root;
                    renderer.bones = bones;
                }
                skeleton.Bind(Root, BindConstraint);
            }

            void BindConstraint(Transform anchor, Transform source)
            {
                if (!constraints.TryGetValue(anchor, out var pc))
                {
                    pc = anchor.GetComponent<ParentConstraint>();
                    if (!pc) pc = anchor.gameObject.AddComponent<ParentConstraint>();
                    constraints.Add(anchor, pc);
                }
                if (pc.constraintActive) return;
                pc.locked = false;
                var input = new ConstraintSource { sourceTransform = source, weight = 1f };
                if (pc.sourceCount == 0) pc.AddSource(input);
                else pc.SetSource(0, input);
                pc.SetTranslationOffset(0, source.InverseTransformPoint(anchor.position));
                pc.SetRotationOffset(0, (Quaternion.Inverse(source.rotation) * anchor.rotation).eulerAngles);
                pc.locked = true;
                pc.constraintActive = true;
            }

            public void Dispose()
            {
                if (Root)
                {
                    Root.SetActive(false);
                    DestroyRuntimeObject(Root);
                    Root = null;
                }
                foreach (var mat in materials) DestroyRuntimeObject(mat);
                materials.Clear();
                for (int i = bundles.Count - 1; i >= 0; i--) vault.Release(bundles[i]);
                bundles.Clear();
            }
        }

        internal PrismRuntimeCharacterAssembler(PrismShaderRegistry registry)
        {
            this.registry = registry ? registry : throw new ArgumentNullException(nameof(registry));
            registry.WarmUpIfNeeded();
        }

        Material CloneForActor(Material raw, MaterialMeta meta, CharacterProfile c, PrismRuntimeBuildStats stats) =>
            ClonePrismMaterial(raw, meta,
                ParseHex(c.faceSkinBright, new Color(0.502f, 0.502f, 0.502f, 1f)),
                ParseHex(c.faceSkinDark, new Color(0.425f, 0.295f, 0.282f, 1f)),
                ParseHex(c.bodySkinBright, new Color(0.502f, 0.502f, 0.502f, 1f)),
                ParseHex(c.bodySkinDark, new Color(0.422f, 0.290f, 0.276f, 1f)), stats);

        internal void AddActorShadow(GameObject root)
        {
            var shadow = GameObject.CreatePrimitive(PrimitiveType.Quad);
            shadow.name = "PlaneDropShadow";
            shadow.transform.SetParent(root.transform, false);
            shadow.transform.SetLocalPositionAndRotation(new Vector3(0f, 0.004f, -0.02f), Quaternion.Euler(90f, 0f, 0f));
            shadow.transform.localScale = new Vector3(0.84f, 0.84f, 1f);
            DestroyRuntimeObject(shadow.GetComponent<Collider>());
            shadow.GetComponent<MeshRenderer>().sharedMaterial = BuildPlaneDropShadowMaterial();
        }

        internal static void FitActor(GameObject root, ModuleInstance body, ModuleInstance head, ModuleInstance hair,
            RuntimeSkeleton skeleton, CharacterProfile profile, PrismExpressionAndMouthDriver face)
        {
            var bone = skeleton.Named("Head");
            var upright = head.Root.GetComponentsInChildren<Transform>(true).FirstOrDefault(t =>
                t.name.Equals("Head", StringComparison.OrdinalIgnoreCase)) ?? bone;
            face.head = upright;
            face.regularHair = hair.Root;
            face.headLocalForward = upright.InverseTransformDirection(root.transform.forward);
            face.headCenterOffset = Vector3.zero;
            face.headPlaneOffset = Vector3.zero;
            face.headPlaneNormal = Vector3.up;
            face.radius = 0.12f;
            face.tiltTopRate = 0f;
            var hairMat = hair.Root.GetComponentsInChildren<SkinnedMeshRenderer>(true).SelectMany(r => r.sharedMaterials)
                .FirstOrDefault(m => m && m.HasProperty("_CenterPos") && m.HasProperty("_Radius"));
            if (hairMat)
            {
                face.headCenterOffset = upright.InverseTransformPoint(root.transform.TransformPoint(hairMat.GetVector("_CenterPos")));
                face.radius = hairMat.GetFloat("_Radius");
                face.headPlaneOffset = upright.InverseTransformVector(root.transform.TransformVector(
                    (Vector3)(hairMat.GetVector("_PlanePoint") - hairMat.GetVector("_ReferencePoint"))));
                face.headPlaneNormal = upright.InverseTransformDirection(root.transform.TransformDirection(hairMat.GetVector("_PlaneNormal")));
            }
            var ring = hair.Meta.angelRing;
            if (ring != null)
            {
                face.tiltTopRate = Mathf.Clamp(ring.tiltTopRate, 0f, 0.95f);
                if (ring.sphereRadius > 0.01f) face.radius = ring.sphereRadius;
                var anchor = hair.Root.GetComponentsInChildren<Transform>(true).FirstOrDefault(t =>
                    t.name.Equals(ring.baseObjectName ?? "hair_boneGp", StringComparison.OrdinalIgnoreCase));
                if (anchor && ring.offset?.Length >= 3)
                    face.headCenterOffset = upright.InverseTransformPoint(anchor.TransformPoint(
                        new Vector3(ring.offset[0], ring.offset[1], ring.offset[2])));
            }
            ApplyCharacterProportions(root, body.Root, head.Root, hair.Root, bone, upright, profile);
        }

        internal int OverrideActorHead(PrismCatalogStore store, CharacterProfile profile, ModuleInstance head,
            IEnumerable<ModuleInstance> accessories, List<Material> owned)
        {
            var overrides = new List<(string, HeadOverrideMeta)>();
            var raw = new Dictionary<string, Material>(StringComparer.OrdinalIgnoreCase);
            foreach (var accessory in accessories)
            {
                foreach (var ov in accessory.Meta.headOverrides) overrides.Add((accessory.Root.name, ov));
                foreach (var item in accessory.OverrideMaterials) raw[item.Key] = item.Value;
            }
            var clones = new Dictionary<Material, Material>();
            var stats = new PrismRuntimeBuildStats();
            return ApplyHeadMaterialOverrides(head.Root, overrides, raw, (material, mm) =>
            {
                if (clones.TryGetValue(material, out var cached)) return cached;
                var clone = CloneForActor(material, mm, profile, stats);
                clones.Add(material, clone);
                owned.Add(clone);
                return clone;
            }, owned, store.GetMaterial);
        }
    }
}
