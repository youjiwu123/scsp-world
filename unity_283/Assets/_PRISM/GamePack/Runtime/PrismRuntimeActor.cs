using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using static Prism283.GamePack.PrismRuntimeCharacterAssembler;

namespace Prism283.GamePack
{
    public sealed class PrismRuntimeActor : IDisposable
    {
        readonly PrismCatalogStore catalog;
        readonly PrismBundleVault vault;
        readonly PrismRuntimeCharacterAssembler assembler;
        readonly CatalogCharacterEntry character;
        readonly CharacterProfile profile;
        readonly Transform staging;
        readonly PrismExpressionAndMouthDriver face;
        readonly Dictionary<Renderer, Material[]> headMaterials = new Dictionary<Renderer, Material[]>();
        List<Material> headOverrides = new List<Material>();
        List<ModuleInstance> modules = new List<ModuleInstance>();
        PrismWardrobeState state;
        Avatar avatar;
        bool disposed;

        public GameObject Root { get; }
        public GameObject Dress => modules.Count > 0 ? modules[0].Root : null;
        public GameObject Head => modules.Count > 1 ? modules[1].Root : null;
        public GameObject Hair => modules.Count > 2 ? modules[2].Root : null;
        public int CharacterId => character.id;
        public PrismWardrobeState Wardrobe => state?.Copy();
        public PrismRuntimePoseAndFaceController PoseAndFace { get; }
        public PrismClothAndColliderDriver Cloth { get; private set; }
        public int HeadOverrideCount { get; private set; }

        internal PrismRuntimeActor(PrismCatalogStore catalog, PrismBundleVault vault, PrismRuntimeCharacterAssembler assembler,
            CatalogCharacterEntry character, Transform parent)
        {
            this.catalog = catalog;
            this.vault = vault;
            this.assembler = assembler;
            this.character = character;
            profile = character.ToProfile();
            Root = new GameObject("PRISM Actor " + character.id);
            Root.transform.SetParent(parent, false);
            var stagingGo = new GameObject("Wardrobe staging") { hideFlags = HideFlags.HideAndDontSave };
            stagingGo.SetActive(false);
            staging = stagingGo.transform;
            face = Root.AddComponent<PrismExpressionAndMouthDriver>();
            assembler.AddActorShadow(Root);
            PoseAndFace = Root.AddComponent<PrismRuntimePoseAndFaceController>();
            PoseAndFace.Initialize(catalog, vault, character, face);
        }

        internal void Apply(PrismWardrobeState next, CatalogHairstyleEntry hair, PrismPoseAndFaceState pose)
        {
            var desired = new[] { next.dressModule, character.headModule, hair.hairModule }
                .Concat(hair.hairAcceModules).Concat(next.accessories.OrderBy(e => e.Key).Select(e => e.Value))
                .Concat(next.extraAccessories).Distinct(StringComparer.OrdinalIgnoreCase).ToArray();
            var old = modules;
            var previousState = state;
            var previousPose = PoseAndFace.State;
            var existing = old.ToDictionary(m => m.Root.name, StringComparer.OrdinalIgnoreCase);
            var added = new List<ModuleInstance>();
            var pending = new List<ModuleInstance>();
            var savedTransforms = old.SelectMany(m => m.Rest).Select(x =>
                (x.bone, x.bone.localPosition, x.bone.localRotation, x.bone.localScale)).ToArray();
            Avatar oldAvatar = avatar;
            bool committed = false;
            bool explicitPose = pose != null;
            bool clothChanged = false;
            try
            {
                foreach (string key in desired)
                {
                    if (!existing.TryGetValue(key, out var module))
                    {
                        module = new ModuleInstance(catalog, vault, assembler, profile, key, staging);
                        added.Add(module);
                    }
                    pending.Add(module);
                }

                bool bodyChanged = old.Count == 0 || old[0] != pending[0];
                bool changed = !old.SequenceEqual(pending);
                if (pose == null && previousState == null) pose = new PrismPoseAndFaceState();
                using var prepared = PoseAndFace.Prepare(pose ?? previousPose, next.dressModule);
                var obsolete = old.Except(pending).ToArray();

                if (changed)
                {
                    committed = true;
                    foreach (var module in obsolete) module.Root.transform.SetParent(staging, false);
                    foreach (var module in added) module.Root.transform.SetParent(Root.transform, false);
                    modules = pending;
                    if (bodyChanged)
                    {
                        PoseAndFace.DetachSkeleton();
                        avatar = null;
                    }
                    bool hairChanged = old.Count == 0 || old[2] != pending[2];
                    clothChanged = bodyChanged || hairChanged || obsolete.Concat(added).Any(HasPhysics);
                    bool overridesChanged = previousState == null || !old.Skip(3).Where(HasOverrides)
                        .SequenceEqual(pending.Skip(3).Where(HasOverrides));
                    Rebind(added, bodyChanged, previousState == null, clothChanged, overridesChanged, savedTransforms);
                }
                state = next;
                RefreshSwitches();
                PoseAndFace.Bind(prepared, Dress, Head, avatar, Cloth, bodyChanged, clothChanged,
                    applyMotion: explicitPose, explicitSample: explicitPose);
                if (changed) face.RefreshParts();
                PoseAndFace.ApplyFaceAndGaze();
                foreach (var module in obsolete) module.Dispose();
                if (oldAvatar != avatar) DestroyRuntimeObject(oldAvatar);
            }
            catch
            {
                if (committed && old.Count > 0)
                {
                    PoseAndFace.DetachSkeleton();
                    foreach (var module in added) module.Root.transform.SetParent(staging, false);
                    foreach (var module in old) module.Root.transform.SetParent(Root.transform, false);
                    modules = old;
                    state = previousState;
                    if (avatar != oldAvatar) DestroyRuntimeObject(avatar);
                    avatar = oldAvatar;
                    Rebind(old, true, false, true, true, savedTransforms);
                    RefreshSwitches();
                    using var restored = PoseAndFace.Prepare(previousPose, previousState.dressModule);
                    PoseAndFace.Bind(restored, Dress, Head, avatar, Cloth, true);
                    face.RefreshParts();
                    PoseAndFace.ApplyFaceAndGaze();
                }
                foreach (var module in added) module.Dispose();
                throw;
            }
        }

        static bool HasPhysics(ModuleInstance module) => module.Meta.capsuleColliders.Count != 0 ||
            module.Meta.swayColliders.Count != 0 || module.Meta.magicaGroups.Count != 0 || module.Meta.swayStrings.Count != 0;

        static bool HasOverrides(ModuleInstance module) => module.Meta.headOverrides.Count != 0;

        void Rebind(ICollection<ModuleInstance> changed, bool bodyChanged, bool initializeHead, bool clothChanged,
            bool overridesChanged,
            (Transform bone, Vector3 position, Quaternion rotation, Vector3 scale)[] previousTransforms)
        {
            if (overridesChanged) PoseAndFace.DetachGaze();
            Root.transform.localScale = Vector3.one;
            foreach (var module in modules) module.RestoreRest();
            var body = modules[0];
            var head = modules[1];
            var hair = modules[2];
            if (bodyChanged && !avatar)
            {
                avatar = PrismRuntimeAvatarBuilder.BuildHumanoidAvatar(Dress);
                if (!avatar || !avatar.isHuman || !avatar.isValid)
                    throw new InvalidOperationException("Invalid humanoid avatar on " + Dress.name);
            }

            var skeleton = new RuntimeSkeleton(Dress);
            if (bodyChanged) head.Bind(skeleton);
            skeleton.AddMissingBonesFrom(Head);
            foreach (var module in modules.Skip(2))
                if (bodyChanged || changed.Contains(module)) module.Bind(skeleton);

            FitActor(Root, body, head, hair, skeleton, profile, face);
            if (clothChanged) Cloth = PrismRuntimeClothBinder.Bind(Root, Dress, Head, modules.Select(m =>
                new PrismRuntimeClothBinder.ModuleBindingInput { module = m.Root, meta = m.Meta }).ToList(), profile.shape);
            Root.transform.localScale = Vector3.one * profile.heightScale;
            if (!bodyChanged)
            {
                foreach (var (bone, position, rotation, _) in previousTransforms)
                    if (bone.IsChildOf(Root.transform))
                        bone.SetLocalPositionAndRotation(position, rotation);
            }

            if (!overridesChanged) return;
            if (initializeHead)
                foreach (var r in Head.GetComponentsInChildren<Renderer>(true)) headMaterials.Add(r, r.sharedMaterials);
            foreach (var (renderer, materials) in headMaterials) renderer.sharedMaterials = materials;
            var oldOverrides = headOverrides;
            headOverrides = new List<Material>();
            try { HeadOverrideCount = assembler.OverrideActorHead(catalog, profile, head, modules.Skip(3), headOverrides); }
            finally { foreach (var mat in oldOverrides) DestroyRuntimeObject(mat); }
        }

        void RefreshSwitches()
        {
            var active = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);
            foreach (var module in modules)
            {
                foreach (var (id, units) in module.Switches)
                {
                    if (units.Length == 0) continue;
                    string key = module.Root.name + "/" + id;
                    int value = state.switches.TryGetValue(key, out var selected) ? selected :
                        id.Equals("Shoes", StringComparison.OrdinalIgnoreCase) && !state.liveWearable ? 1 : 0;
                    active.Add(key, Mathf.Clamp(value, 0, units.Length - 1));
                }
            }
            state.switches = active;
            foreach (var module in modules) ApplySwitches(module);

            if (!modules[0].Switches.ContainsKey("Shoes"))
            {
                var byName = Dress.GetComponentsInChildren<Transform>(true).ToLookup(t => t.name, StringComparer.OrdinalIgnoreCase);
                var shoes = byName["Shoes"].FirstOrDefault();
                var roomShoes = byName["RoomShoes"].FirstOrDefault();
                if (shoes && roomShoes)
                {
                    shoes.gameObject.SetActive(state.liveWearable);
                    roomShoes.gameObject.SetActive(!state.liveWearable);
                }
            }
            RefreshTeeth();
        }

        void ApplySwitches(ModuleInstance module)
        {
            var visibility = new Dictionary<GameObject, bool>();
            foreach (var (id, units) in module.Switches)
            {
                if (units.Length == 0) continue;
                int selected = state.switches[module.Root.name + "/" + id];
                for (int i = 0; i < units.Length; i++)
                    foreach (var obj in units[i])
                        visibility[obj] = (visibility.TryGetValue(obj, out var visible) && visible) || i == selected;
            }
            foreach (var (obj, visible) in visibility) obj.SetActive(visible);
        }

        void RefreshTeeth()
        {
            bool replacement = modules.Skip(3).SelectMany(m => m.Root.GetComponentsInChildren<SkinnedMeshRenderer>(false))
                .Any(r => r.name.Equals("teeth", StringComparison.OrdinalIgnoreCase) && r.gameObject.activeInHierarchy);
            foreach (var r in headMaterials.Keys)
                if (r.name.Equals("teeth", StringComparison.OrdinalIgnoreCase)) r.gameObject.SetActive(!replacement);
        }

        public IReadOnlyList<PrismSwitchModelOption> GetSwitchModels() => modules.SelectMany(m => m.Switches
            .Where(s => s.Value.Length > 0).Select(s => new PrismSwitchModelOption(m.Root.name, s.Key,
                s.Value.Length, state.switches[m.Root.name + "/" + s.Key]))).ToArray();

        internal bool SetSwitchModel(string key, int unit)
        {
            var options = GetSwitchModels();
            var option = options.FirstOrDefault(o => o.Key.Equals(key, StringComparison.OrdinalIgnoreCase));
            if (option == null)
            {
                var matches = options.Where(o => o.Id.Equals(key, StringComparison.OrdinalIgnoreCase)).ToArray();
                if (matches.Length != 1) return false;
                option = matches[0];
            }
            if (unit < 0 || unit >= option.UnitCount) return false;
            state.switches[option.Key] = unit;
            ApplySwitches(modules.First(m => m.Root.name == option.Module));
            RefreshTeeth();
            face.RefreshParts();
            PoseAndFace.ApplyFaceAndGaze();
            return true;
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            Root.SetActive(false);
            PoseAndFace.Release();
            foreach (var mat in headOverrides) DestroyRuntimeObject(mat);
            headOverrides.Clear();
            var shadow = Root.transform.Find("PlaneDropShadow");
            if (shadow) DestroyRuntimeObject(shadow.GetComponent<Renderer>().sharedMaterial);
            foreach (var module in modules) module.Dispose();
            modules.Clear();
            DestroyRuntimeObject(avatar);
            DestroyRuntimeObject(staging.gameObject);
            DestroyRuntimeObject(Root);
        }
    }
}
