using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using static Prism283.GamePack.PrismRuntimeCharacterAssembler;

namespace Prism283.GamePack
{
    /// <summary>On-demand icon cache. Hold an IconLease while an image is displayed.</summary>
    public sealed class PrismIconCache : IDisposable
    {
        internal sealed class Entry
        {
            internal PrismBundleAsset<Texture2D> Texture;
            internal Sprite Sprite;
            internal LinkedListNode<Entry> Node;
            internal int Clients;
        }

        public sealed class IconLease : IDisposable
        {
            PrismIconCache owner;
            readonly Entry entry;

            internal IconLease(PrismIconCache owner, Entry entry)
            {
                this.owner = owner;
                this.entry = entry;
            }

            public Texture2D Texture => owner != null ? entry.Texture.Value : null;
            public Sprite Sprite => owner != null ? entry.Sprite : null;

            public void Dispose()
            {
                if (owner == null) return;
                var cache = owner;
                owner = null;
                entry.Clients--;
                if (cache.disposed && entry.Clients == 0) cache.Remove(entry);
                else cache.Trim(cache.Capacity);
            }
        }

        readonly PrismCatalogStore catalog;
        readonly PrismBundleVault vault;
        readonly Dictionary<string, Entry> entries = new Dictionary<string, Entry>(StringComparer.OrdinalIgnoreCase);
        readonly LinkedList<Entry> lru = new LinkedList<Entry>();
        bool disposed;

        public int Capacity { get; }
        public int ResidentCount => entries.Count;

        public PrismIconCache(PrismCatalogStore catalog, PrismBundleVault vault, int capacity = 64)
        {
            this.catalog = catalog ?? throw new ArgumentNullException(nameof(catalog));
            this.vault = vault ?? throw new ArgumentNullException(nameof(vault));
            if (capacity < 0) throw new ArgumentOutOfRangeException(nameof(capacity));
            Capacity = capacity;
        }

        public IconLease Acquire(string iconBundle)
        {
            if (disposed) throw new ObjectDisposedException(nameof(PrismIconCache));
            if (string.IsNullOrWhiteSpace(iconBundle) || !catalog.BundlesMap.ContainsKey(iconBundle))
                throw new KeyNotFoundException("Icon bundle " + iconBundle);
            string stem = Path.GetFileNameWithoutExtension(iconBundle).ToLowerInvariant();
            if (!stem.StartsWith("phonechricon_") && !stem.StartsWith("product_icon_24_") &&
                !stem.StartsWith("product_icon_25_") && !stem.StartsWith("product_icon_26_"))
                throw new ArgumentException("Not a wardrobe icon.", nameof(iconBundle));

            if (!entries.TryGetValue(iconBundle, out var entry))
            {
                var texture = new PrismBundleAsset<Texture2D>(vault, iconBundle, bundle =>
                {
                    var assets = bundle.LoadAllAssets<Texture2D>();
                    return assets.FirstOrDefault(t => t.name.Equals(stem, StringComparison.OrdinalIgnoreCase)) ??
                        (assets.Length == 1 ? assets[0] : null);
                });
                try
                {
                    var tex = texture.Value;
                    entry = new Entry
                    {
                        Texture = texture,
                        Sprite = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f),
                            100f, 0, SpriteMeshType.FullRect)
                    };
                    entry.Sprite.name = tex.name;
                    entries.Add(iconBundle, entry);
                }
                catch { texture.Dispose(); throw; }
            }
            else lru.Remove(entry.Node);

            entry.Clients++;
            entry.Node = lru.AddFirst(entry);
            Trim(Capacity);
            return new IconLease(this, entry);
        }

        public void Clear() => Trim(0);

        void Trim(int target)
        {
            for (var node = lru.Last; node != null && entries.Count > target;)
            {
                var prev = node.Previous;
                if (node.Value.Clients == 0) Remove(node.Value);
                node = prev;
            }
        }

        void Remove(Entry entry)
        {
            entries.Remove(entry.Texture.Key);
            lru.Remove(entry.Node);
            DestroyRuntimeObject(entry.Sprite);
            entry.Texture.Dispose();
        }

        public void Dispose()
        {
            disposed = true;
            Clear();
        }
    }
}
