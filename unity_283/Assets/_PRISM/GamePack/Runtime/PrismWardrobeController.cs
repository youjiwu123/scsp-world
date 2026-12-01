using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using UnityEngine;
using static Prism283.GamePack.PrismRuntimeCharacterAssembler;

namespace Prism283.GamePack
{
    public enum PrismAccessorySlot { Glasses = 1, Earrings, Makeup, RightContactLens, LeftContactLens, TeethJewelry }

    [Serializable]
    public sealed class PrismWardrobeState
    {
        public int charaId;
        public string dressModule;
        public string hairModule;
        public int hairstyleId;
        public bool liveWearable = true;
        public bool allowCrossCharacter;
        public Dictionary<PrismAccessorySlot, string> accessories = new Dictionary<PrismAccessorySlot, string>();
        public List<string> extraAccessories = new List<string>();
        public Dictionary<string, int> switches = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);

        internal PrismWardrobeState Copy() => new PrismWardrobeState
        {
            charaId = charaId, dressModule = dressModule, hairModule = hairModule, hairstyleId = hairstyleId,
            liveWearable = liveWearable, allowCrossCharacter = allowCrossCharacter,
            accessories = new Dictionary<PrismAccessorySlot, string>(accessories),
            extraAccessories = new List<string>(extraAccessories),
            switches = new Dictionary<string, int>(switches, StringComparer.OrdinalIgnoreCase)
        };
    }

    public sealed class PrismSwitchModelOption
    {
        public string Module { get; }
        public string Id { get; }
        public string Key => Module + "/" + Id;
        public int UnitCount { get; }
        public int Selected { get; }

        internal PrismSwitchModelOption(string module, string id, int units, int selected)
        {
            Module = module;
            Id = id;
            UnitCount = units;
            Selected = selected;
        }
    }

    /// <summary>Main-thread wardrobe session. Owns the actor and its module leases; the caller owns the vault.</summary>
    public sealed class PrismWardrobeController : IDisposable
    {
        readonly PrismBundleVault vault;
        readonly PrismRuntimeCharacterAssembler assembler;
        readonly Transform parent;
        readonly Dictionary<int, CatalogCostumeSetEntry> sets;
        readonly Dictionary<int, CatalogCostumeEntry> costumes;
        readonly Dictionary<int, CatalogHairstyleEntry> hairs;
        readonly Dictionary<int, CatalogAccessoryEntry> accessories;
        bool disposed;

        public PrismCatalogStore Catalog { get; }
        public PrismRuntimeActor Actor { get; private set; }
        public double LastSwapMilliseconds { get; private set; }
        public bool AllowCrossCharacter { get; set; }

        public PrismWardrobeController(PrismCatalogStore catalog, PrismBundleVault vault,
            PrismShaderRegistry registry, Transform parent = null)
        {
            Catalog = catalog ?? throw new ArgumentNullException(nameof(catalog));
            this.vault = vault ?? throw new ArgumentNullException(nameof(vault));
            this.parent = parent;
            assembler = new PrismRuntimeCharacterAssembler(registry);
            sets = catalog.Ui.costumeSets.ToDictionary(e => e.id);
            costumes = catalog.Ui.costumes.ToDictionary(e => e.id);
            hairs = catalog.Ui.hairstyles.ToDictionary(e => e.id);
            accessories = catalog.Ui.accessories.ToDictionary(e => e.id);
        }

        public void SetCharacter(int charaId, bool live = false)
        {
            var character = Catalog.GetCharacter(charaId) ?? throw new KeyNotFoundException("Character " + charaId);
            var id = live ? character.defaultLiveCostumeSetId : character.defaultCasualCostumeSetId;
            if (!sets.ContainsKey(id))
                id = sets.Values.Where(s => costumes.TryGetValue(s.costumeId, out var c) && c.charaId == charaId)
                    .OrderBy(s => s.sortId).First().id;
            WearCostumeSet(id);
        }

        public void WearCostumeSet(int id, bool keepCurrentCharacter = false)
        {
            var set = sets[id];
            var costume = costumes[set.costumeId];
            var hair = hairs[set.hairstyleId];
            bool cross = keepCurrentCharacter && Actor != null && costume.charaId != Actor.CharacterId;
            if (cross && !AllowCrossCharacter)
                throw new ArgumentException("Costume set belongs to another character.");
            var next = new PrismWardrobeState
            {
                charaId = cross ? Actor.CharacterId : costume.charaId,
                dressModule = costume.dressModule,
                hairModule = hair.hairModule,
                hairstyleId = hair.id,
                liveWearable = costume.isWearableLive,
                allowCrossCharacter = cross
            };
            foreach (int accessoryId in set.accessoryIds)
            {
                if (!accessories.TryGetValue(accessoryId, out var entry)) continue;
                var slot = (PrismAccessorySlot)entry.accessoryType;
                if (!next.accessories.TryAdd(slot, entry.acceModule))
                    next.extraAccessories.Add(entry.acceModule);
            }
            ApplyWearChange(next);
        }

        public void SetDress(int costumeId, bool allowCrossCharacter = false)
        {
            var next = RequireActor().Wardrobe;
            var dress = costumes[costumeId];
            bool cross = dress.charaId != next.charaId;
            if (cross && !(allowCrossCharacter || AllowCrossCharacter))
                throw new ArgumentException("Costume belongs to another character.");
            next.dressModule = dress.dressModule;
            next.liveWearable = dress.isWearableLive;
            if (cross) next.allowCrossCharacter = true;
            ApplyWearChange(next);
        }

        public void SetHair(int hairstyleId, bool allowCrossCharacter = false)
        {
            var next = RequireActor().Wardrobe;
            var hair = hairs[hairstyleId];
            bool cross = hair.charaId != next.charaId;
            if (cross && !(allowCrossCharacter || AllowCrossCharacter))
                throw new ArgumentException("Hairstyle belongs to another character.");
            next.hairModule = hair.hairModule;
            next.hairstyleId = hairstyleId;
            if (cross) next.allowCrossCharacter = true;
            ApplyWearChange(next);
        }

        public void SetAccessory(PrismAccessorySlot slot, int? accessoryId, bool allowCrossCharacter = false)
        {
            var next = RequireActor().Wardrobe;
            if (accessoryId.HasValue)
            {
                var entry = accessories[accessoryId.Value];
                if (entry.accessoryType != (int)slot) throw new ArgumentException("Accessory slot does not match catalog.");
                bool cross = entry.charaId != next.charaId && !entry.isCommon && slot != PrismAccessorySlot.Makeup &&
                    slot != PrismAccessorySlot.LeftContactLens && slot != PrismAccessorySlot.RightContactLens;
                if (cross && !(allowCrossCharacter || AllowCrossCharacter))
                    throw new ArgumentException("Accessory is specific to another character.");
                next.accessories[slot] = entry.acceModule;
                if (cross) next.allowCrossCharacter = true;
            }
            else next.accessories.Remove(slot);
            Apply(next);
        }

        public void SetExtraAccessories(IEnumerable<string> moduleKeys)
        {
            var next = RequireActor().Wardrobe;
            next.extraAccessories = moduleKeys?.Distinct(StringComparer.OrdinalIgnoreCase).ToList() ?? new List<string>();
            Apply(next);
        }

        public bool SetSwitchModel(string key, int unit) => RequireActor().SetSwitchModel(key, unit);

        public void Apply(PrismWardrobeState state) => Apply(state, null);

        internal void Apply(PrismWardrobeState state, PrismPoseAndFaceState pose)
        {
            if (disposed) throw new ObjectDisposedException(nameof(PrismWardrobeController));
            if (state != null && (state.accessories == null || state.extraAccessories == null || state.switches == null))
                throw new ArgumentException("Incomplete wardrobe state.", nameof(state));
            var next = state?.Copy() ?? throw new ArgumentNullException(nameof(state));
            var character = Catalog.GetCharacter(next.charaId) ?? throw new ArgumentException("Unknown character.");
            bool allowCross = next.allowCrossCharacter || AllowCrossCharacter;
            if (!costumes.Values.Any(c => (allowCross || c.charaId == next.charaId) &&
                    string.Equals(c.dressModule, next.dressModule, StringComparison.OrdinalIgnoreCase)))
                throw new ArgumentException("Invalid dress for character.");
            if (!hairs.TryGetValue(next.hairstyleId, out var hair) || (!allowCross && hair.charaId != next.charaId) ||
                !string.Equals(hair.hairModule, next.hairModule, StringComparison.OrdinalIgnoreCase))
                throw new ArgumentException("Invalid hairstyle for character.");
            foreach (var entry in next.accessories)
                if (!accessories.Values.Any(a => a.accessoryType == (int)entry.Key &&
                        string.Equals(a.acceModule, entry.Value, StringComparison.OrdinalIgnoreCase)))
                    throw new ArgumentException("Invalid accessory for slot " + entry.Key);
            foreach (var key in next.extraAccessories)
                if (string.IsNullOrEmpty(key) || !key.StartsWith("m_acce_", StringComparison.OrdinalIgnoreCase) ||
                    !Catalog.ModuleShardIndex.ContainsKey(key))
                    throw new ArgumentException("Invalid extra accessory module " + key);

            var clock = Stopwatch.StartNew();
            if (Actor != null && Actor.CharacterId == next.charaId) Actor.Apply(next, hair, pose);
            else
            {
                var previous = Actor;
                var replacement = new PrismRuntimeActor(Catalog, vault, assembler, character, parent);
                try
                {
                    if (previous != null)
                        replacement.Root.transform.SetPositionAndRotation(previous.Root.transform.position, previous.Root.transform.rotation);
                    replacement.Apply(next, hair, pose);
                    replacement.PoseAndFace.Camera = previous?.PoseAndFace.Camera;
                    Actor = replacement;
                }
                catch { replacement.Dispose(); throw; }
                previous?.Dispose();
            }
            LastSwapMilliseconds = clock.Elapsed.TotalMilliseconds;
        }

        void ApplyWearChange(PrismWardrobeState next)
        {
            var previous = Actor?.Wardrobe;
            Apply(next);
            if (previous != null && previous.charaId == next.charaId &&
                (previous.dressModule != next.dressModule || previous.hairModule != next.hairModule))
                Actor.PoseAndFace.PlayDressReaction();
        }

        PrismRuntimeActor RequireActor() => Actor ?? throw new InvalidOperationException("Select a character first.");

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            Actor?.Dispose();
            Actor = null;
        }
    }
}
