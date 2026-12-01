using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;

namespace Prism283.GamePack
{
    /// <summary>
    /// Reference-counted runtime AssetBundle loader that reads official .scsp-cache bundles
    /// directly via UnityFS\0 header offset without UnityEditor APIs.
    /// </summary>
    public sealed class PrismBundleVault : IDisposable
    {
        sealed class Entry
        {
            public string logicalName;
            public string fileHash;
            public string fullPath;
            public ulong unityFsOffset;
            public AssetBundle bundle;
            public int refCount;
        }

        readonly List<string> searchDirs = new List<string>();
        readonly Dictionary<string, string> logicalToHash;
        readonly Dictionary<string, Entry> loaded = new Dictionary<string, Entry>(StringComparer.OrdinalIgnoreCase);

        public IReadOnlyList<string> SearchDirectories => searchDirs;
        public string LastResolvedSourceDir { get; private set; }
        public int ActiveBundleCount => loaded.Count;
        public int TotalLoadCalls { get; private set; }
        public int TotalUnloadCalls { get; private set; }

        public int TotalRefCount
        {
            get
            {
                int sum = 0;
                foreach (var kv in loaded) sum += kv.Value.refCount;
                return sum;
            }
        }

        public PrismBundleVault(string cacheDir, string dmmFallbackDir, Dictionary<string, string> logicalToHash)
            : this(new[] { cacheDir, dmmFallbackDir }, logicalToHash)
        {
        }

        public PrismBundleVault(IEnumerable<string> orderedSearchDirs, Dictionary<string, string> logicalToHash)
        {
            if (orderedSearchDirs != null)
            {
                var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                foreach (var dir in orderedSearchDirs)
                {
                    if (string.IsNullOrWhiteSpace(dir)) continue;
                    string norm = dir.Trim();
                    if (seen.Add(norm)) searchDirs.Add(norm);
                }
            }
            this.logicalToHash = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            if (logicalToHash != null)
            {
                foreach (var kv in logicalToHash)
                    this.logicalToHash[kv.Key] = kv.Value;
            }
        }

        public string ResolveBundlePath(string logicalName, out string fileHash)
        {
            if (!logicalToHash.TryGetValue(logicalName, out fileHash) || string.IsNullOrEmpty(fileHash))
                return null;

            for (int i = 0; i < searchDirs.Count; i++)
            {
                string dir = searchDirs[i];
                if (string.IsNullOrEmpty(dir)) continue;

                // Support flat layout (<dir>/<hash>) first
                string pFlat = Path.Combine(dir, fileHash);
                if (File.Exists(pFlat))
                {
                    LastResolvedSourceDir = dir;
                    return pFlat;
                }

                // Support 2-char prefix sharded layout (<dir>/<hash[0..1]>/<hash>)
                if (fileHash.Length >= 2)
                {
                    string pShard = Path.Combine(dir, fileHash.Substring(0, 2), fileHash);
                    if (File.Exists(pShard))
                    {
                        LastResolvedSourceDir = dir;
                        return pShard;
                    }
                }
            }
            return null;
        }

        public static ulong DetectUnityFsOffset(string filePath)
        {
            byte[] header = new byte[128];
            int read;
            using (var fs = File.OpenRead(filePath))
                read = fs.Read(header, 0, header.Length);
            int idx = Encoding.ASCII.GetString(header, 0, read).IndexOf("UnityFS\0", StringComparison.Ordinal);
            if (idx < 0)
                throw new InvalidDataException($"UnityFS\\0 magic not found in first {read} bytes of {filePath}");
            return (ulong)idx;
        }

        public AssetBundle Acquire(string logicalName)
        {
            if (string.IsNullOrEmpty(logicalName)) return null;
            if (loaded.TryGetValue(logicalName, out var existing))
            {
                existing.refCount++;
                return existing.bundle;
            }

            string path = ResolveBundlePath(logicalName, out string fileHash);
            if (string.IsNullOrEmpty(path))
                throw new FileNotFoundException($"SCSP bundle not found for logical key '{logicalName}' (hash='{fileHash}')");

            ulong offset = DetectUnityFsOffset(path);
            AssetBundle ab = AssetBundle.LoadFromFile(path, 0u, offset);
            if (ab == null)
                throw new IOException($"AssetBundle.LoadFromFile failed for '{logicalName}' at '{path}' (offset={offset})");

            loaded[logicalName] = new Entry
            {
                logicalName = logicalName,
                fileHash = fileHash,
                fullPath = path,
                unityFsOffset = offset,
                bundle = ab,
                refCount = 1
            };
            TotalLoadCalls++;
            return ab;
        }

        public bool TryGetLoaded(string logicalName, out AssetBundle bundle)
        {
            if (loaded.TryGetValue(logicalName, out var e) && e.bundle != null)
            {
                bundle = e.bundle;
                return true;
            }
            bundle = null;
            return false;
        }

        public void Release(string logicalName)
        {
            if (string.IsNullOrEmpty(logicalName)) return;
            if (!loaded.TryGetValue(logicalName, out var entry)) return;

            entry.refCount--;
            if (entry.refCount <= 0)
            {
                if (entry.bundle != null)
                {
                    entry.bundle.Unload(true);
                    TotalUnloadCalls++;
                }
                loaded.Remove(logicalName);
            }
        }

        public void ReleaseBatch(IEnumerable<string> logicalNames)
        {
            if (logicalNames == null) return;
            foreach (var name in logicalNames) Release(name);
        }

        public void ReleaseAll()
        {
            foreach (var kv in loaded)
            {
                if (kv.Value.bundle != null)
                {
                    kv.Value.bundle.Unload(true);
                    TotalUnloadCalls++;
                }
            }
            loaded.Clear();
        }

        public void Dispose()
        {
            ReleaseAll();
        }
    }
}
