using System;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Prism283.GamePack.Editor
{
    public static class PrismGamePackG3GeometryProbe
    {
        const string SourceScene = "Assets/_PRISM/GamePack/Scenes/G0_RuntimeWardrobeProbe.unity";

        [MenuItem("PRISM/GamePack/G3 - Inspect 0010 Office Furniture Bounds")]
        public static void InspectOfficeBounds()
        {
            try
            {
                EditorSceneManager.OpenScene(SourceScene, OpenSceneMode.Single);
                var office = GameObject.Find("DioramaBackground_0001_0101");
                if (!office) throw new InvalidOperationException("DioramaBackground_0001_0101 not found.");

                var sb = new StringBuilder();
                var totalBounds = new Bounds();
                bool hasTotal = false;

                sb.AppendLine("=== 0010 2F OFFICE FURNITURE & ROOM MESH BOUNDS ===");
                var renderers = office.GetComponentsInChildren<Renderer>(true);
                foreach (var r in renderers.OrderBy(x => x.name, StringComparer.OrdinalIgnoreCase))
                {
                    var b = r.bounds;
                    string n = r.name;
                    if (!n.Contains("Sky") && !n.Contains("Cloud") && !n.Contains("Window_Morning") && !n.Contains("BgModel_3350"))
                    {
                        if (!hasTotal) { totalBounds = b; hasTotal = true; }
                        else totalBounds.Encapsulate(b);
                    }
                    string low = n.ToLowerInvariant();
                    if (low.Contains("sofa") || low.Contains("chair") || low.Contains("table") ||
                        low.Contains("desk") || low.Contains("floor") || low.Contains("wall") ||
                        low.Contains("kitchen") || low.Contains("door") || low.Contains("window") ||
                        low.Contains("shelf") || low.Contains("carpet") || low.Contains("rug") ||
                        low.Contains("furniture") || low.Contains("living"))
                    {
                        sb.AppendLine($"{n,-36} | min=({b.min.x:F3}, {b.min.y:F3}, {b.min.z:F3}) | max=({b.max.x:F3}, {b.max.y:F3}, {b.max.z:F3}) | center=({b.center.x:F3}, {b.center.y:F3}, {b.center.z:F3}) | size=({b.size.x:F3}, {b.size.y:F3}, {b.size.z:F3})");
                    }
                }
                sb.AppendLine($"TOTAL INTERIOR BOUNDS: min={totalBounds.min:F3}, max={totalBounds.max:F3}");

                // Raycast key chair/sofa surfaces
                var tempCols = office.GetComponentsInChildren<MeshFilter>(true)
                    .Where(mf => mf.sharedMesh && (
                        mf.name.IndexOf("sofa", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        mf.name.IndexOf("chair", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        mf.name.IndexOf("floor", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        mf.name.IndexOf("table", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        mf.name.IndexOf("desk", StringComparison.OrdinalIgnoreCase) >= 0))
                    .Select(mf =>
                    {
                        var mc = mf.gameObject.GetComponent<MeshCollider>();
                        if (mc) return (mc, false);
                        mc = mf.gameObject.AddComponent<MeshCollider>();
                        mc.sharedMesh = mf.sharedMesh;
                        return (mc, true);
                    }).ToArray();
                Physics.SyncTransforms();

                sb.AppendLine("\n=== CHAIR & SOFA SEAT SURFACE RAYCASTS ===");
                foreach (var r in renderers.Where(r =>
                    r.name.IndexOf("chair", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    r.name.IndexOf("sofa", StringComparison.OrdinalIgnoreCase) >= 0))
                {
                    var b = r.bounds;
                    sb.AppendLine($"-- {r.name} center=({b.center.x:F3},{b.center.y:F3},{b.center.z:F3}) size=({b.size.x:F3},{b.size.y:F3},{b.size.z:F3}) --");
                    for (float dx = -0.35f; dx <= 0.351f; dx += 0.35f)
                    {
                        for (float dz = -0.35f; dz <= 0.351f; dz += 0.35f)
                        {
                            float sx = b.center.x + dx * b.size.x;
                            float sz = b.center.z + dz * b.size.z;
                            if (Physics.Raycast(new Vector3(sx, b.max.y + 0.5f, sz), Vector3.down, out var hit, 2.0f))
                                sb.AppendLine($"   ({sx:F3}, {sz:F3}) -> topY={hit.point.y:F3} ({hit.collider.name})");
                        }
                    }
                }

                foreach (var (mc, created) in tempCols)
                    if (created && mc) Object.DestroyImmediate(mc);

                string outDir = Path.GetFullPath(Path.Combine(Application.dataPath, "..", "..", "_review_packs", "g3_playable_ui_4k"));
                Directory.CreateDirectory(outDir);
                string reportPath = Path.Combine(outDir, "office_0010_bounds.txt");
                File.WriteAllText(reportPath, sb.ToString());
                Debug.Log("[G3Bounds] Wrote " + reportPath);
                if (Application.isBatchMode) EditorApplication.Exit(0);
            }
            catch (Exception ex)
            {
                Debug.LogException(ex);
                if (Application.isBatchMode) EditorApplication.Exit(1);
            }
        }
    }
}
