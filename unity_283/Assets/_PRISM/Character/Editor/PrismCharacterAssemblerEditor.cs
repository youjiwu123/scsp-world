using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using UnityEngine.Animations;
using Object = UnityEngine.Object;

namespace Prism283.Editor
{
    public enum PrismAccessoryType
    {
        Glasses = 1,
        Earrings = 2,
        Makeup = 3,
        RightContactLens = 4,
        LeftContactLens = 5,
        TeethJewelry = 6,
    }

    public sealed class PrismAccessoryMixOptions
    {
        public bool inheritCostumeSetAccessories = true;
        /// <summary>
        /// Per-slot AccessoryType overrides. Value = AccessoryResourceId (or null to clear that slot).
        /// </summary>
        public Dictionary<PrismAccessoryType, int?> slotOverrides = new Dictionary<PrismAccessoryType, int?>();
        /// <summary>Additional AccessoryResourceIds to stack on top of resolved slots.</summary>
        public List<int> extraAcceResIds = new List<int>();
        /// <summary>Optional direct m_acce_* prefab names (e.g. "m_acce_82425_11desr_l1_11") for direct cross-character mix.</summary>
        public List<string> extraPrefabNames = new List<string>();
    }

    public static class PrismCharacterAssemblerEditor
    {
        internal const string Root = @"D:\prism_game";
        internal const string ByPath = Root + "/04_Assets_By_Path";
        internal const string Models = Root + "/01_3D_Models";
        internal const string Output = "Assets/_PRISM/Generated";
        const string Office = "dioramabackground_0001_0101";
        const string Pack = "Assets/_PRISM/Shaders/PRISM_FakeShadow_And_DropShadow.shader";
        static readonly Regex Companions = new Regex(@"/\* PRISM_COMPANION\s+(Shader ""PRISM/(\w+)""[\s\S]+?)\s+PRISM_END \*/");
        static readonly UTF8Encoding Utf8 = new UTF8Encoding(false);

        [InitializeOnLoadMethod]
        static void Load() => EditorApplication.delayCall += EnsureCompanions;
        internal static void EnsureCompanions()
        {
            if (!File.Exists(Pack)) return;
            var matches = Companions.Matches(File.ReadAllText(Pack));
            if (matches.Count!=2) throw new InvalidDataException("Expected two companion shaders in "+Pack);
            foreach (Match match in matches)
            {
                string path="Assets/_PRISM/Shaders/PRISM_"+match.Groups[2].Value+".shader";
                var bytes=Utf8.GetBytes("// Generated from PRISM_FakeShadow_And_DropShadow.shader\n"+match.Groups[1].Value+"\n");
                WriteAsset(path,bytes);
            }
        }
        internal static void Folder(string assetPath)
        {
            if (AssetDatabase.IsValidFolder(assetPath)) return;
            string parent=Path.GetDirectoryName(assetPath).Replace('\\','/');
            Folder(parent);
            AssetDatabase.CreateFolder(parent,Path.GetFileName(assetPath));
        }
        internal static void WriteAsset(string path,byte[] bytes)
        {
            if (File.Exists(path) && File.ReadAllBytes(path).SequenceEqual(bytes)) return;
            Folder(Path.GetDirectoryName(path).Replace('\\','/'));
            File.WriteAllBytes(path,bytes);
            AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport);
        }
        internal static T Need<T>(string path) where T:Object
        {
            var asset=AssetDatabase.LoadAssetAtPath<T>(path);
            if (!asset) throw new InvalidDataException("Cannot import "+path+" as "+typeof(T).Name);
            return asset;
        }
        static JObject Row(string table,Func<JObject,bool> predicate)
        {
            var rows=JArray.Parse(File.ReadAllText(Root+"/05_Decoded_Extras/06_masterdata_tables/"+table+".json"));
            return rows.OfType<JObject>().FirstOrDefault(predicate) ?? throw new InvalidDataException("No matching row in "+table);
        }
        static JObject Id(string table,int id) => Row(table,r=>(int?)r["Id"]==id);
        static string ModelFile(string category,string model)
        {
            string folder=Path.Combine(Models,category,model);
            return Directory.GetFiles(folder,"*.fbx").Single(p=>
            {
                string name=Path.GetFileNameWithoutExtension(p);
                return name.Equals(model,StringComparison.OrdinalIgnoreCase) || name.Equals(model+"_fbx",StringComparison.OrdinalIgnoreCase);
            });
        }
        static GameObject Spawn(string category,string model)
        {
            string source=ModelFile(category,model);
            string dest=PrismModelPostprocessor.Models+(category=="06_scenes" ? "Office/" : "")+model+"/"+Path.GetFileName(source);
            byte[] bytes=File.ReadAllBytes(source);
            if (category=="02_hairs") bytes=PrismModelPostprocessor.NormalizeHairUV(bytes);
            WriteAsset(dest,bytes);
            var instance=(GameObject)PrefabUtility.InstantiatePrefab(Need<GameObject>(dest));
            // The saved modular prefab owns the renderer overrides and bone assignments.
            PrefabUtility.UnpackPrefabInstance(instance,PrefabUnpackMode.Completely,InteractionMode.AutomatedAction);
            instance.name=model;
            return instance;
        }

        [MenuItem("PRISM/Assemble Benchmark Fuyuko 18AKZN + Office 0010")]
        public static void Benchmark()
        {
            EnsureCompanions();
            if (!Directory.Exists(ByPath)) throw new DirectoryNotFoundException(ByPath);
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            Folder(Output);
            var previous=EditorSceneManager.GetSceneManagerSetup();
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            try
            {
                ConfigureRenderer();
                var builder=new PrismMaterialBuilder();
                var office=Spawn("06_scenes",Office);
                builder.BindOffice(office,Path.GetDirectoryName(ModelFile("06_scenes",Office)));
                var camera=new GameObject("Benchmark Camera",typeof(Camera)).GetComponent<Camera>();
                camera.tag="MainCamera"; camera.fieldOfView=75;
                camera.nearClipPlane=0.01f; camera.farClipPlane=150;
                camera.allowHDR=false; camera.allowMSAA=false;
                camera.transform.SetPositionAndRotation(new Vector3(0.2447f,1.6200f,-0.2010f),Quaternion.Euler(14.75f,247.45f,0));
                var cameraData=camera.GetUniversalAdditionalCameraData();
                cameraData.requiresDepthTexture=true; cameraData.renderPostProcessing=true;
                cameraData.antialiasing=AntialiasingMode.SubpixelMorphologicalAntiAliasing;
                cameraData.antialiasingQuality=AntialiasingQuality.High;
                var light=new GameObject("PRISM indoor light",typeof(Light)).GetComponent<Light>();
                var globals=light.gameObject.AddComponent<PrismCharacterGlobalManager>();
                globals.useOfficeDayProbe=true; globals.mainLight=light; globals.SetPreset(PrismCharacterGlobalManager.LightingPreset.Day);
                RenderSettings.defaultReflectionMode=DefaultReflectionMode.Custom;
                RenderSettings.customReflectionTexture=Need<Cubemap>("Assets/_PRISM/Character/Office0010DayReflection.asset");
                RenderSettings.reflectionIntensity=1.0f;
                var character=Assemble(18,null,2163,null,Array.Empty<int>());
                // The capture supplies the camera pose only. Frame the character on
                // its floor plane along the camera azimuth, preserving the measured lens.
                Vector3 forward=Vector3.ProjectOnPlane(camera.transform.forward,Vector3.up).normalized;
                character.transform.position=Vector3.ProjectOnPlane(camera.transform.position,Vector3.up)+forward*1.2f;
                character.transform.rotation=Quaternion.LookRotation(-forward);
                AssetDatabase.SaveAssets();
                if (!EditorSceneManager.SaveScene(scene,Output+"/Fuyuko18AKZN_Office0010.unity"))
                    throw new IOException("Could not save the benchmark scene.");
                Selection.activeGameObject=character;
            }
            catch
            {
                if (previous.Length>0 && previous.All(s=>!string.IsNullOrEmpty(s.path)))
                    EditorSceneManager.RestoreSceneManagerSetup(previous);
                else EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
                throw;
            }
        }

        static JArray CachedTable(string table)
        {
            if (!cachedTables.TryGetValue(table, out var arr))
                cachedTables[table] = arr = JArray.Parse(File.ReadAllText(Root+"/05_Decoded_Extras/06_masterdata_tables/"+table+".json"));
            return arr;
        }
        static readonly Dictionary<string, JArray> cachedTables = new Dictionary<string, JArray>(StringComparer.OrdinalIgnoreCase);

        static string ResolveAccessoryFolderOrPrefab(string stem, int charaId)
        {
            string accRoot = Path.Combine(Models, "04_accessories_props");
            if (Directory.Exists(Path.Combine(accRoot, stem))) return stem;
            string charaScoped = stem + $"_{charaId:00}";
            if (Directory.Exists(Path.Combine(accRoot, charaScoped))) return charaScoped;
            // Cross-character mix-and-match fallback (e.g. contact lenses _8xxxx_*_l1_11 worn by any idol)
            if (Directory.Exists(accRoot))
            {
                string anyDir = Directory.GetDirectories(accRoot, stem + "_*").FirstOrDefault();
                if (!string.IsNullOrEmpty(anyDir)) return Path.GetFileName(anyDir);
            }
            // Metadata-only fallback (prefab.json at ByPath without an FBX folder)
            if (File.Exists(Path.Combine(ByPath, stem + ".prefab.json"))) return stem;
            if (File.Exists(Path.Combine(ByPath, charaScoped + ".prefab.json"))) return charaScoped;
            string anyJson = Directory.GetFiles(ByPath, stem + "_*.prefab.json").FirstOrDefault();
            if (!string.IsNullOrEmpty(anyJson)) return Path.GetFileName(anyJson).Replace(".prefab.json", "");
            return null;
        }

        public static GameObject Assemble(int charaId,int? costumeSetId,int? dressResId,int? hairStyleId,
            int[] acceResIds,int? makeupId=null)
        {
            return AssembleCore(charaId, costumeSetId, dressResId, hairStyleId, acceResIds, null, makeupId);
        }

        public static GameObject AssembleWithAccessoryMix(int charaId,int? costumeSetId,int? dressResId,int? hairStyleId,
            PrismAccessoryMixOptions mix,int? makeupId=null)
        {
            return AssembleCore(charaId, costumeSetId, dressResId, hairStyleId, null, mix, makeupId);
        }

        static GameObject AssembleCore(int charaId,int? costumeSetId,int? dressResId,int? hairStyleId,
            int[] acceResIds,PrismAccessoryMixOptions mix,int? makeupId)
        {
            EnsureCompanions();
            var builder=new PrismMaterialBuilder();
            JObject charInfo=Id("CharacterInfos",charaId);
            builder.SetCharacterSkinProfile(charaId,charInfo);
            JObject set=costumeSetId.HasValue ? Id("CostumeSets",costumeSetId.Value) : null;
            int dress=dressResId ?? (set!=null ? (int)Id("Costumes",(int)set["MstCostumeId"])["ResourceId"] :
                throw new ArgumentException("Supply a costume set or dress resource."));
            string dressName="m_dress"+((string)Id("CostumeResources",dress)["PrefabName"]).ToLowerInvariant()+"_00";
            int? style=hairStyleId ?? (int?)set?["MstHairstyleId"];
            int resource=style.HasValue ? (int)Id("Hairstyles",style.Value)["HairResourceIdForClient"] : 1;
            var hair=Row("HairstyleResources",r=>(int)r["MstCharacterInfoId"]==charaId && (int)r["StyleType"]==resource);
            string hairName=$"m_hair_{charaId:00}_{(int)hair["HairId"]:000}_{(int)hair["HeadWearId"]:00000}";
            string headName=$"m_head_{charaId:00}";
            var root=new GameObject(dressName.Substring(8));
            try
            {
                var body=Part("03_dresses",dressName);
                var bones=new Skeleton(body);
                Transform headBone=bones.Named("Head");
                var head=Part("01_heads",headName);
                bones.Bind(head);
                // Register head-local bones (e.g. MOUTH, CHIN) so TeethJewelry (m_acce_7xxxx) binds directly to m_head_XX.
                bones.AddMissingBonesFrom(head);
                var regularHair=Part("02_hairs",hairName);
                bones.Bind(regularHair);
                GameObject alternateHair=null;
                if (charaId==18 && dress==2163 && hairName=="m_hair_18_001_00000")
                {
                    alternateHair=Part("02_hairs","m_hair_18_022_42162");
                    bones.Bind(alternateHair);
                    alternateHair.SetActive(false);
                }
                var acceIdList = new List<int>();
                var extraPrefabs = new List<string>();
                if (mix != null)
                {
                    var slots = new Dictionary<int, int>(); // AccessoryType (1..6) -> ResourceId
                    var unslotted = new List<int>();
                    if (mix.inheritCostumeSetAccessories && set?["MstAccessoryIdList"] != null)
                    {
                        foreach (int aid in set["MstAccessoryIdList"].Values<int>().Where(id => id != 0))
                        {
                            var accRow = Id("Accessories", aid);
                            int aType = (int?)accRow["AccessoryType"] ?? 0;
                            int aRes = (int)accRow["ResourceId"];
                            if (aType >= 1 && aType <= 6) slots[aType] = aRes;
                            else unslotted.Add(aRes);
                        }
                    }
                    if (mix.slotOverrides != null)
                    {
                        foreach (var kv in mix.slotOverrides)
                        {
                            int aType = (int)kv.Key;
                            if (kv.Value.HasValue && kv.Value.Value != 0) slots[aType] = kv.Value.Value;
                            else slots.Remove(aType);
                        }
                    }
                    foreach (int aType in slots.Keys.OrderBy(k => k))
                        acceIdList.Add(slots[aType]);
                    acceIdList.AddRange(unslotted);
                    if (mix.extraAcceResIds != null)
                        acceIdList.AddRange(mix.extraAcceResIds.Where(id => id != 0));
                    if (mix.extraPrefabNames != null)
                        extraPrefabs.AddRange(mix.extraPrefabNames.Where(s => !string.IsNullOrEmpty(s)).Select(s => s.ToLowerInvariant()));
                }
                else if (acceResIds != null)
                {
                    acceIdList.AddRange(acceResIds);
                }
                else
                {
                    if (set?["MstAccessoryIdList"] != null)
                        acceIdList.AddRange(set["MstAccessoryIdList"].Values<int>().Where(id => id != 0)
                            .Select(id => (int)Id("Accessories", id)["ResourceId"]));
                }
                // Always attach Hairstyle's official hair accessories (HairAccessoryResourceIdListForClient: hairpins, stars, sakura, wing hairwear)
                if (style.HasValue)
                {
                    var hairRow = Id("Hairstyles", style.Value);
                    var hairAccs = hairRow?["HairAccessoryResourceIdListForClient"]?.Values<int>().Where(id => id != 0);
                    if (hairAccs != null) acceIdList.AddRange(hairAccs);
                }
                int[] ids = acceIdList.Distinct().ToArray();
                var attachedPrefabs = new List<string>();
                foreach (int id in ids)
                {
                    var accRes = CachedTable("AccessoryResources").OfType<JObject>().FirstOrDefault(r => (int?)r["Id"] == id);
                    if (accRes == null) continue;
                    string stem = "m_acce" + ((string)accRes["PrefabName"]).ToLowerInvariant();
                    string accessory = ResolveAccessoryFolderOrPrefab(stem, charaId);
                    if (string.IsNullOrEmpty(accessory)) continue;
                    attachedPrefabs.Add(accessory);
                }
                foreach (string pf in extraPrefabs)
                {
                    string accessory = ResolveAccessoryFolderOrPrefab(pf, charaId);
                    if (!string.IsNullOrEmpty(accessory) && !attachedPrefabs.Contains(accessory, StringComparer.OrdinalIgnoreCase))
                        attachedPrefabs.Add(accessory);
                }
                bool hasAccessoryTeeth = false;
                foreach (string accessory in attachedPrefabs)
                {
                    string accFolder = Path.Combine(Models, "04_accessories_props", accessory);
                    if (Directory.Exists(accFolder) && Directory.GetFiles(accFolder, "*.fbx").Length > 0)
                    {
                        var accObj = Part("04_accessories_props", accessory);
                        bones.Bind(accObj);
                        if (accObj.GetComponentsInChildren<SkinnedMeshRenderer>(true)
                            .Any(r => r.name.Equals("teeth", StringComparison.OrdinalIgnoreCase) && r.gameObject.activeInHierarchy))
                            hasAccessoryTeeth = true;
                    }
                    else
                    {
                        builder.CollectHeadMaterialOverridesOnly(accessory, accFolder);
                    }
                }
                // When TeethJewelry (m_acce_7xxxx) is equipped, its 'teeth' mesh is a full replacement for m_head_XX/teeth
                // (at identical or -0.25..-2.52mm Z); hide the default head teeth so it never occludes or Z-fights the fangs/grillz.
                if (hasAccessoryTeeth)
                {
                    foreach (var r in head.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                    {
                        if (r.name.Equals("teeth", StringComparison.OrdinalIgnoreCase))
                            r.gameObject.SetActive(false);
                    }
                }
                // Apply MaterialHolder (contact lenses 8xxxx, makeup 9xxxx) & applyMaterialDataList (eyepatches 1xxxx)
                // overrides to m_head_XX BEFORE driver.RefreshParts() so base face textures & EyeBall instances register cleanly.
                builder.ApplyHeadMaterialOverrides(head);
                // Mutually exclude outdoor 'shoes' vs indoor 'RoomShoes' submeshes so they never double-render/clip!
                // Official rule: Costumes with IsWearableLive==false (school uniform, tracksuit, etc.) use RoomShoes indoors;
                // Costumes with IsWearableLive==true use outdoor 'shoes' and hide 'RoomShoes'.
                Transform shoesTr = body.GetComponentsInChildren<Transform>(true)
                    .FirstOrDefault(t => t.name.Equals("shoes", StringComparison.OrdinalIgnoreCase));
                Transform roomShoesTr = body.GetComponentsInChildren<Transform>(true)
                    .FirstOrDefault(t => t.name.Equals("RoomShoes", StringComparison.OrdinalIgnoreCase));
                if (shoesTr && roomShoesTr)
                {
                    bool isLiveWearable = set == null || ((bool?)Id("Costumes", (int)set["MstCostumeId"])?["IsWearableLive"] ?? true);
                    shoesTr.gameObject.SetActive(isLiveWearable);
                    roomShoesTr.gameObject.SetActive(!isLiveWearable);
                }
                if (!body.GetComponent<Animator>()) body.AddComponent<Animator>();
                foreach (var smr in root.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                    smr.quality=SkinQuality.Bone4;
                var plane=GameObject.CreatePrimitive(PrimitiveType.Quad);
                plane.name="PlaneDropShadow"; plane.transform.SetParent(root.transform,false);
                Object.DestroyImmediate(plane.GetComponent<Collider>());
                plane.transform.localPosition=new Vector3(0f,0.004f,-0.02f);
                plane.transform.localRotation=Quaternion.Euler(90,0,0);
                plane.transform.localScale=new Vector3(0.84f,0.84f,1f);
                plane.GetComponent<MeshRenderer>().sharedMaterial=builder.MaterialFrom("j52sxoy/planedropshadow.mat.json");
                var driver=root.AddComponent<PrismExpressionAndMouthDriver>();
                driver.regularHair=regularHair;
                driver.alternateHair=alternateHair;
                // Prefer the head module's own upright Head bone (rigidly constrained to the dress Head bone)
                // so AngelRing Cubemap sampling & headCenterOffset operate in canonical upright head space.
                Transform uprightHead=head.GetComponentsInChildren<Transform>(true)
                    .FirstOrDefault(t=>t.name.Equals("Head",StringComparison.OrdinalIgnoreCase)) ?? headBone;
                driver.head=uprightHead;
                driver.headLocalForward=uprightHead.InverseTransformDirection(root.transform.forward);
                var hairMaterial=regularHair.GetComponentsInChildren<SkinnedMeshRenderer>(true)
                    .SelectMany(renderer=>renderer.sharedMaterials)
                    .FirstOrDefault(mat=>mat && mat.HasProperty("_CenterPos") && mat.HasProperty("_Radius"));
                if (hairMaterial)
                {
                    // The serialized sphere is in character bind space. Convert it before posing the rig.
                    Vector3 center=hairMaterial.GetVector("_CenterPos");
                    driver.headCenterOffset=uprightHead.InverseTransformPoint(root.transform.TransformPoint(center));
                    driver.radius=hairMaterial.GetFloat("_Radius");
                    Vector3 planeDelta=hairMaterial.GetVector("_PlanePoint")-hairMaterial.GetVector("_ReferencePoint");
                    driver.headPlaneOffset=uprightHead.InverseTransformVector(root.transform.TransformVector(planeDelta));
                    driver.headPlaneNormal=uprightHead.InverseTransformDirection(root.transform.TransformDirection(hairMaterial.GetVector("_PlaneNormal")));
                }
                // Override with exact per-hairstore PRISM.AngelRingController (offset, tiltTopRate, sphereRadius)
                // directly from official m_hair_*.prefab.json in bind space.
                ApplyOfficialAngelRingFromPrefab(driver, regularHair, hairName, uprightHead);
                Transform hairHead=regularHair.GetComponentsInChildren<Transform>(true)
                    .FirstOrDefault(t=>t.name.Equals("Head",StringComparison.OrdinalIgnoreCase));
                Transform altHairHead=alternateHair ? alternateHair.GetComponentsInChildren<Transform>(true)
                    .FirstOrDefault(t=>t.name.Equals("Head",StringComparison.OrdinalIgnoreCase)) : null;
                if (charaId==18 || makeupId.HasValue)
                {
                    string texture=$"{charaId:00}_face_{makeupId ?? 2162}_col.png";
                    driver.limitedMakeup=builder.NamedMakeup(texture,charaId);
                }
                // Apply official CharacterInfos.json proportions (AssembleCharacter.ApplyParam):
                // HeightScale -> character root, HeadShape -> Head bones & head-constrained accessories,
                // Shape -> dress bust_up BlendShape, arm=0.95 / hand=0.90 (compensated under arm).
                float heightScale=(float?)charInfo["HeightScale"] ?? 1f;
                float bodyShape=(float?)charInfo["Shape"] ?? 0f;
                float headShape=(float?)charInfo["HeadShape"] ?? 1f;
                const float armScale=0.95f;
                const float handScale=0.90f;
                foreach (var smr in body.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    var mesh=smr.sharedMesh;
                    if (!mesh) continue;
                    for (int bi=0;bi<mesh.blendShapeCount;bi++)
                    {
                        string bsn=mesh.GetBlendShapeName(bi);
                        if (bsn.Equals("bust_up",StringComparison.OrdinalIgnoreCase) ||
                            bsn.EndsWith(".bust_up",StringComparison.OrdinalIgnoreCase))
                            smr.SetBlendShapeWeight(bi,bodyShape*100f);
                    }
                }
                foreach (var armName in new[]{"LeftArm","RightArm"})
                {
                    var armBone=body.GetComponentsInChildren<Transform>(true)
                        .FirstOrDefault(t=>t.name.Equals(armName,StringComparison.OrdinalIgnoreCase));
                    if (armBone) armBone.localScale=Vector3.one*armScale;
                }
                foreach (var handName in new[]{"LeftHand","RightHand"})
                {
                    var handBone=body.GetComponentsInChildren<Transform>(true)
                        .FirstOrDefault(t=>t.name.Equals(handName,StringComparison.OrdinalIgnoreCase));
                    if (handBone) handBone.localScale=Vector3.one*(handScale/armScale);
                }
                Vector3 headScaleVec=Vector3.one*headShape;
                if (headBone)
                {
                    headBone.localScale=headScaleVec;
                    // ParentConstraint only transfers position/rotation, not scale. Scale the root-most
                    // head-constrained transforms across head, regularHair/alternateHair (root bone HAIR),
                    // and m_acce_* so hair wigs, headwear, and facial accessories match HeadShape 1:1.
                    foreach (Transform moduleRoot in root.transform)
                    {
                        if (moduleRoot==body.transform) continue;
                        foreach (var pc in moduleRoot.GetComponentsInChildren<ParentConstraint>(true))
                        {
                            if (pc.sourceCount==0) continue;
                            Transform src=pc.GetSource(0).sourceTransform;
                            bool onHead = src && (src.IsChildOf(headBone) || (uprightHead && src.IsChildOf(uprightHead)));
                            if (!onHead) continue;
                            bool ancestorAlreadyScaled=false;
                            for (Transform p=pc.transform.parent; p && p!=moduleRoot; p=p.parent)
                            {
                                var ppc=p.GetComponent<ParentConstraint>();
                                if (ppc && ppc.sourceCount>0 && ppc.GetSource(0).sourceTransform &&
                                    (ppc.GetSource(0).sourceTransform.IsChildOf(headBone) || (uprightHead && ppc.GetSource(0).sourceTransform.IsChildOf(uprightHead))))
                                { ancestorAlreadyScaled=true; break; }
                            }
                            if (!ancestorAlreadyScaled) pc.transform.localScale=headScaleVec;
                        }
                    }
                }
                if (uprightHead && uprightHead!=headBone) uprightHead.localScale=headScaleVec;
                if (hairHead && hairHead!=headBone) hairHead.localScale=headScaleVec;
                if (altHairHead && altHairHead!=headBone) altHairHead.localScale=headScaleVec;
                builder.AttachPrismClothDriver(root, body, head, bodyShape);
                root.transform.localScale=Vector3.one*heightScale;

                driver.RefreshParts(); driver.SetLimitedMakeup(makeupId.HasValue);
                Folder(Output+"/Characters");
                var keyParts = new List<string>{dressName, hairName};
                keyParts.AddRange(ids.Select(i=>i.ToString()));
                keyParts.AddRange(extraPrefabs.Select(p=>p.Replace("m_acce_","p")));
                string key=string.Join("_", keyParts);
                if (key.Length > 120)
                {
                    // Hash overflow suffix safely so Windows path limit is never exceeded when mixing many accessories
                    uint h = 2166136261u;
                    foreach (char ch in key) { h ^= ch; h *= 16777619u; }
                    key = key.Substring(0, 108) + "_" + h.ToString("x8");
                }
                string prefabPath=Output+"/Characters/"+key+(makeupId.HasValue ? "_make"+makeupId : "")+".prefab";
                var saved=PrefabUtility.SaveAsPrefabAssetAndConnect(root,prefabPath,InteractionMode.AutomatedAction);
                if (!saved) throw new IOException("Could not save "+prefabPath);
                return root;

                GameObject Part(string category,string name)
                {
                    var go=Spawn(category,name);
                    go.transform.SetParent(root.transform,false);
                    builder.BindModule(go,name,Path.Combine(Models,category,name));
                    return go;
                }
            }
            catch { Object.DestroyImmediate(root); throw; }
        }

        sealed class Skeleton
        {
            readonly Dictionary<string,List<Transform>> byName;
            public Skeleton(GameObject dress)
            {
                byName=dress.GetComponentsInChildren<Transform>(true).GroupBy(t=>t.name,StringComparer.OrdinalIgnoreCase)
                    .ToDictionary(g=>g.Key,g=>g.ToList(),StringComparer.OrdinalIgnoreCase);
            }
            public void AddMissingBonesFrom(GameObject module)
            {
                if (!module) return;
                foreach (var g in module.GetComponentsInChildren<Transform>(true).GroupBy(t=>t.name,StringComparer.OrdinalIgnoreCase))
                {
                    if (!byName.ContainsKey(g.Key))
                        byName[g.Key]=g.ToList();
                }
            }
            public Transform Named(string name)
            {
                if (!byName.TryGetValue(name,out var list) || list.Count!=1)
                    throw new InvalidDataException("Ambiguous or missing body bone "+name);
                return list[0];
            }
            public void Bind(GameObject module)
            {
                var mapped=new Dictionary<Transform,Transform>();
                bool isAcceModule=module.name.StartsWith("m_acce",StringComparison.OrdinalIgnoreCase);
                Transform Resolve(Transform bone)
                {
                    if (!bone || bone==module.transform) return bone;
                    if (mapped.TryGetValue(bone,out var found)) return found;
                    Transform parent=Resolve(bone.parent);
                    Transform target=null;
                    if (parent && parent!=bone.parent) target=parent.Find(bone.name);
                    if (!target && byName.TryGetValue(bone.name,out var candidates) && candidates.Count==1)
                        target=candidates[0];
                    // Accessory modules (eyewear, earrings, headwear) expose acce_boneGp/acce instead of a Head bone.
                    // Rigidly constrain the head-coincident root (acce_boneGp when near Head, else child acce) to Head.
                    if (!target && isAcceModule && byName.TryGetValue("Head",out var headCandidates) && headCandidates.Count==1)
                    {
                        Transform dressHead=headCandidates[0];
                        bool isAcceGroup=bone.name.Equals("acce_boneGp",StringComparison.OrdinalIgnoreCase);
                        bool isAcceLeaf=bone.name.Equals("acce",StringComparison.OrdinalIgnoreCase);
                        if ((isAcceGroup && (!bone.Find("acce") || Vector3.Distance(bone.position,dressHead.position)<0.2f)) ||
                            (isAcceLeaf && Vector3.Distance(bone.position,dressHead.position)<0.35f))
                        {
                            ConstrainTo(bone,dressHead);
                            target=bone;
                            mapped[bone]=target;
                            return target;
                        }
                    }
                    // If the body bone exists in a different rest orientation or position (e.g. Head in Maya joint
                    // space vs m_head_18's identity-oriented Head), keep the module's own bone for skinning so its
                    // bindpose remains exact, and rigidly constrain it to the body bone with its rest offset.
                    if (target && (Quaternion.Angle(bone.rotation,target.rotation)>1f || Vector3.Distance(bone.position,target.position)>0.01f))
                    {
                        ConstrainTo(bone,target);
                        target=bone;
                    }
                    else if (!target)
                    {
                        // Hair tips, ribbons and accessory-only bones follow their
                        // nearest rebound ancestor and retain their own animation hierarchy.
                        if (parent && parent!=bone.parent) ConstrainTo(bone.parent,parent);
                        target=bone;
                    }
                    mapped[bone]=target;
                    return target;
                }
                static void ConstrainTo(Transform anchor,Transform source)
                {
                    var constraint=anchor.GetComponent<ParentConstraint>();
                    if (constraint) return;
                    constraint=anchor.gameObject.AddComponent<ParentConstraint>();
                    constraint.AddSource(new ConstraintSource { sourceTransform=source,weight=1 });
                    constraint.SetTranslationOffset(0,source.InverseTransformPoint(anchor.position));
                    constraint.SetRotationOffset(0,(Quaternion.Inverse(source.rotation)*anchor.rotation).eulerAngles);
                    constraint.constraintActive=true; constraint.locked=true;
                }
                foreach (var r in module.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    var old=r.bones;
                    var rebound=new Transform[old.Length];
                    for (int i=0;i<old.Length;i++) rebound[i]=Resolve(old[i]);
                    r.rootBone=Resolve(r.rootBone);
                    r.bones=rebound;
                }
                foreach (var animator in module.GetComponentsInChildren<Animator>(true)) animator.enabled=false;
            }
        }

        static Dictionary<long,string> cachedMonoScripts;
        internal static Dictionary<long,string> GetMonoScripts()
        {
            if (cachedMonoScripts!=null) return cachedMonoScripts;
            cachedMonoScripts=JObject.Parse(File.ReadAllText(Path.Combine(ByPath,"remote_monoscript.bundle.json")))["objects"]
                .Where(o=>(string)o["type"]=="MonoScript").ToDictionary(o=>(long)o["path_id"],
                    o=>(string)o["data"]["m_Namespace"]+"."+(string)o["data"]["m_ClassName"]);
            return cachedMonoScripts;
        }

        static void ApplyOfficialAngelRingFromPrefab(PrismExpressionAndMouthDriver driver, GameObject regularHair, string hairName, Transform uprightHead)
        {
            if (!driver || !regularHair || !uprightHead || string.IsNullOrEmpty(hairName)) return;
            string prefabPath=Path.Combine(ByPath, hairName+".prefab.json");
            if (!File.Exists(prefabPath)) return;
            var prefab=JObject.Parse(File.ReadAllText(prefabPath));
            var objects=(JArray)prefab["objects"];
            var scripts=GetMonoScripts();
            var names=objects.Where(o=>(string)o["type"]=="GameObject")
                .ToDictionary(o=>(long)o["path_id"],o=>(string)o["data"]["m_Name"]);
            var transforms=objects.Where(o=>(string)o["type"]=="Transform")
                .ToDictionary(o=>(long)o["path_id"],o=>(long)o["data"]["m_GameObject"]["m_PathID"]);

            foreach (var o in objects)
            {
                if ((string)o["type"]!="MonoBehaviour") continue;
                var d=o["data"];
                long sid=(long?)d?["m_Script"]?["m_PathID"] ?? 0L;
                if (!scripts.TryGetValue(sid, out var cls) || !cls.EndsWith("AngelRingController", StringComparison.Ordinal)) continue;

                float tilt=(float?)d["tiltTopRate"] ?? driver.tiltTopRate;
                float rad=(float?)d["sphereRadius"] ?? driver.radius;
                driver.tiltTopRate=Mathf.Clamp(tilt, 0f, 0.95f);
                if (rad>0.01f) driver.radius=rad;

                var offTok=d["offset"];
                if (offTok!=null)
                {
                    Vector3 offset=new Vector3((float?)offTok["x"] ?? 0f, (float?)offTok["y"] ?? 0f, (float?)offTok["z"] ?? 0f);
                    long basePid=(long?)d["baseObject"]?["m_PathID"] ?? 0L;
                    string baseName=null;
                    if (basePid!=0)
                    {
                        if (names.TryGetValue(basePid, out var gn)) baseName=gn;
                        else if (transforms.TryGetValue(basePid, out var tgo) && names.TryGetValue(tgo, out var tgn)) baseName=tgn;
                    }
                    Transform baseTr=null;
                    if (!string.IsNullOrEmpty(baseName))
                        baseTr=regularHair.GetComponentsInChildren<Transform>(true)
                            .FirstOrDefault(t=>t.name.Equals(baseName, StringComparison.OrdinalIgnoreCase));
                    if (!baseTr)
                        baseTr=regularHair.GetComponentsInChildren<Transform>(true)
                            .FirstOrDefault(t=>t.name.Equals("hair_boneGp", StringComparison.OrdinalIgnoreCase));
                    if (baseTr)
                    {
                        Vector3 worldCenter=baseTr.TransformPoint(offset);
                        driver.headCenterOffset=uprightHead.InverseTransformPoint(worldCenter);
                    }
                }
                break;
            }
        }

        [MenuItem("PRISM/Configure URP for benchmark")]
        public static void ConfigureRenderer()
        {
            var pipeline=GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            if (!pipeline) throw new InvalidOperationException("Select a URP asset in Graphics or Quality settings.");
            var serialized=new SerializedObject(pipeline);
            int index=serialized.FindProperty("m_DefaultRendererIndex").intValue;
            var renderer=serialized.FindProperty("m_RendererDataList").GetArrayElementAtIndex(index).objectReferenceValue as UniversalRendererData;
            if (!renderer) throw new InvalidOperationException("The default renderer must be a Universal Renderer.");
            PlayerSettings.colorSpace=ColorSpace.Gamma;
            Undo.RecordObject(pipeline,"Configure PRISM pipeline");
            pipeline.supportsHDR=false; pipeline.msaaSampleCount=4; pipeline.shadowDistance=0;
            pipeline.renderScale=1.0f; pipeline.upscalingFilter=UpscalingFilterSelection.Point;
            pipeline.supportsCameraDepthTexture=true;
            // Clear template SampleSceneProfile override (which forces Neutral Tonemapping, Bloom=0.25, Vignette=0.2)
            // so DefaultVolumeProfile (Tonemapping=None, Bloom=0, Vignette=0) governs the LDR Gamma pipeline.
            var volProp=serialized.FindProperty("m_VolumeProfile");
            if (volProp!=null && volProp.objectReferenceValue!=null)
            {
                volProp.objectReferenceValue=null;
                serialized.ApplyModifiedPropertiesWithoutUndo();
            }
            var graph=GraphicsSettings.GetRenderPipelineSettings<RenderGraphSettings>();
            if (!graph.enableRenderCompatibilityMode)
            {
                bool changed=false;
                foreach (string guid in AssetDatabase.FindAssets("t:UniversalRenderPipelineGlobalSettings"))
                {
                    var settings=AssetDatabase.LoadMainAssetAtPath(AssetDatabase.GUIDToAssetPath(guid));
                    var globalSO=new SerializedObject(settings);
                    var iterator=globalSO.GetIterator();
                    while (iterator.Next(true))
                    {
                        if (iterator.propertyType!=SerializedPropertyType.ManagedReference ||
                            !ReferenceEquals(iterator.managedReferenceValue,graph)) continue;
                        var compat=iterator.FindPropertyRelative("m_EnableRenderCompatibilityMode");
                        if (compat==null) break;
                        compat.boolValue=true;
                        globalSO.ApplyModifiedProperties();
                        changed=true;
                        break;
                    }
                    if (changed) break;
                }
                if (!changed) throw new InvalidOperationException("Enable Compatibility Mode under Graphics > URP > Render Graph.");
            }
            var rendererSO=new SerializedObject(renderer);
            var mode=rendererSO.FindProperty("m_RenderingMode");
            if (mode!=null) mode.intValue=0; // Forward, including per-object additional lights
            // Depth rim is evaluated by the forward opaque pass, before an
            // after-opaques depth copy would become available.
            var copyDepth=rendererSO.FindProperty("m_CopyDepthMode");
            if (copyDepth!=null)
            {
                int prepass=Array.FindIndex(copyDepth.enumNames,s=>s.IndexOf("Prepass",StringComparison.OrdinalIgnoreCase)>=0);
                if (prepass>=0) copyDepth.enumValueIndex=prepass;
            }
            var priming=rendererSO.FindProperty("m_DepthPrimingMode");
            if (priming!=null) priming.enumValueIndex=Array.IndexOf(priming.enumNames,"Disabled");
            var format=rendererSO.FindProperty("m_DepthAttachmentFormat");
            if (format!=null)
            {
                int stencil=Array.FindIndex(format.enumNames,n=>n.Contains("32") && n.Contains("8"));
                if (stencil>=0) format.enumValueIndex=stencil;
            }
            rendererSO.ApplyModifiedProperties();
            InstallPass("LB_Outline02",RenderPassEvent.AfterRenderingOpaques);
            // Official Prism Default Renderer does NOT run non-official PrismVisibleHair / GreaterDepth
            // (prevents gray/white ghost eyebrows over dark hair). Never reactivate them here.
            EditorUtility.SetDirty(pipeline); EditorUtility.SetDirty(renderer);
            AssetDatabase.SaveAssets();
            void InstallPass(string tag,RenderPassEvent evt)
            {
                string name="PRISM "+tag;
                var feature=renderer.rendererFeatures.OfType<RenderObjects>().FirstOrDefault(f=>f.name==name);
                if (!feature)
                {
                    feature=ScriptableObject.CreateInstance<RenderObjects>(); feature.name=name;
                    AssetDatabase.AddObjectToAsset(feature,renderer);
                    renderer.rendererFeatures.Add(feature);
                }
                feature.settings.passTag=name; feature.settings.Event=evt;
                feature.settings.filterSettings.PassNames=new[]{tag};
                feature.settings.filterSettings.LayerMask=~0;
                feature.settings.filterSettings.RenderQueueType=default; // Opaque (0)
                feature.SetActive(true); feature.Create();
                EditorUtility.SetDirty(feature);
                // Synchronize URP's local-file-ID list so features survive reload.
                var data=new SerializedObject(renderer);
                var map=data.FindProperty("m_RendererFeatureMap");
                if (map!=null)
                {
                    map.arraySize=renderer.rendererFeatures.Count;
                    for (int i=0;i<map.arraySize;i++)
                        if (renderer.rendererFeatures[i] && AssetDatabase.TryGetGUIDAndLocalFileIdentifier(
                            renderer.rendererFeatures[i],out string _,out long id))
                            map.GetArrayElementAtIndex(i).longValue=id;
                    data.ApplyModifiedProperties();
                }
                renderer.SetDirty();
            }
        }
    }

    public sealed class PrismMaterialBuilder
    {
        const string ByPath=PrismCharacterAssemblerEditor.ByPath;
        const string Out=PrismCharacterAssemblerEditor.Output;
        const string Shared=@"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\assets\chara\shared";
        readonly Dictionary<string,Material> materials=new Dictionary<string,Material>(StringComparer.OrdinalIgnoreCase);
        readonly Dictionary<string,Texture2D> textures=new Dictionary<string,Texture2D>(StringComparer.OrdinalIgnoreCase);
        readonly List<PrismClothPhysicsBakerEditor.ModuleJsonRecord> clothModules=new List<PrismClothPhysicsBakerEditor.ModuleJsonRecord>();
        sealed class HeadMaterialOverride
        {
            public string sourceModel;
            public string targetId;
            public int applyOrder;
            public int sequenceIndex;
            public string[] logicalMats;
        }
        readonly List<HeadMaterialOverride> headMaterialOverrides=new List<HeadMaterialOverride>();
        int headOverrideSeq;
        Cubemap ring;
        int skinCharaId;
        Color faceSkinBright = new Color(0.502f,0.502f,0.502f,1f);
        Color faceSkinDark   = new Color(0.425f,0.295f,0.282f,1f);
        Color bodySkinBright = new Color(0.502f,0.502f,0.502f,1f);
        Color bodySkinDark   = new Color(0.422f,0.290f,0.276f,1f);

        public void SetCharacterSkinProfile(int charaId, JObject charInfo)
        {
            skinCharaId = charaId;
            if (charInfo == null) return;
            Color ParseHex(string key, Color fallback)
            {
                string hex = (string)charInfo[key];
                return !string.IsNullOrEmpty(hex) && ColorUtility.TryParseHtmlString(hex, out Color c)
                    ? new Color(c.r, c.g, c.b, 1f) : fallback;
            }
            faceSkinBright = ParseHex("FaceSkinBrightCode", faceSkinBright);
            faceSkinDark   = ParseHex("FaceSkinDarkCode",   faceSkinDark);
            bodySkinBright = ParseHex("BodySkinBrightCode", bodySkinBright);
            bodySkinDark   = ParseHex("BodySkinDarkCode",   bodySkinDark);
        }
        // v2.19.1 directory entries, matched by the CAB name inside each UnityFS
        // header. Keys remain unambiguous even when multiple characters use M_face.
        readonly Dictionary<string,string> cabPaths=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase)
        {
            {"CAB-5d4c4180678f42d8882fe0162eeb91e6","2sh4m3y/dioramaground.png"},
            {"CAB-4723192895e882777820626ea2b8bfe0","63ktuca/acce_22162_18akzn_18_col.png"},
            {"CAB-0f1960f8a8c8f292c0260107f7006f92","63ktuca/acce_22162_18akzn_18_rmask.png"},
            {"CAB-3b9e915dc3fb087092f700e51f222641","63ktuca/acce_42162_18akzn_18_col.png"},
            {"CAB-5ea80a60619e368d32b426101917b48b","63ktuca/acce_42162_18akzn_18_rmask.png"},
            {"CAB-2016760a1867eeabbf2f272de81f1bba","akklqai/ob_10502_asagaopot.png"},
            {"CAB-a4623cac315151dd064ec31a0485bed8","cvhxcxi/black.png"},
            {"CAB-f0f69ee78712d14c11fbe5789542d171","cvhxcxi/bodyskin_skirt_rmask_c.png"},
            {"CAB-ebc18ea6568fac018f1ff07369575256","cvhxcxi/eye_sclera.png"},
            {"CAB-583f212690f58bac42abd6bbee045f92","cvhxcxi/face_cheek_01.png"},
            {"CAB-c8aa48825cd78d2a79fa77c6ef98e385","cvhxcxi/face_lmask.png"},
            {"CAB-7bace11eb00835c2b08ef42cfa1638e7","cvhxcxi/fo_rim1.tga"},
            {"CAB-e7b26856db0a59712f2a1cd1b178cb75","cvhxcxi/fo_rim2.tga"},
            {"CAB-c13914e0e017e40702eaa9969ae386f8","cvhxcxi/gray.png"},
            {"CAB-53835c9b08d2215ee7c0b543bd15a2c5","cvhxcxi/hair_linemask.png"},
            {"CAB-01320f194f668e7e9e84d92f0e0dedfb","cvhxcxi/hair_rimmask.png"},
            {"CAB-629f017affe8ba45769163fa207b36b9","cvhxcxi/hair_ring_a.png"},
            {"CAB-c46fdb34e2d2ed529f7dde6a59ea1f5e","cvhxcxi/hair_ring_b.png"},
            {"CAB-b98f3fd9dce5f8edb3c994ddd244eb23","cvhxcxi/hair_ringmask.png"},
            {"CAB-0805d823f77990592df107ae410b4cc4","cvhxcxi/parameyeirisarea_18.png"},
            {"CAB-86150c073694c6f8848f618ce25abc24","cvhxcxi/parameyeirisarea_18len.png"},
            {"CAB-a17a89fe4901aaf33c0fd3ef00cca794","cvhxcxi/parameyeiriseffect.png"},
            {"CAB-f0595cf5c8d5a31d409ada4b6daec378","cvhxcxi/white.png"},
            {"CAB-2c802d406efbffdb2123b4b3de14b502","fgr2cly/t_office_living_prop.png"},
            {"CAB-c3915901516338f394ea261697064566","fgr2cly/t_office_living_tv.png"},
            {"CAB-2ad2e6751eb27055165a7dae29e93026","fgr2cly/t_office_living.png"},
            {"CAB-f34e4e924a17283a73d056315c26b46e","fgr2cly/t_office_obj_shadow01.png"},
            {"CAB-483f9b65866bd484bcabbb1cf299a1a5","fgr2cly/t_office_pdesk.png"},
            {"CAB-0241a142cbf39197e48ec29450acc5aa","fgr2cly/t_office_window.png"},
            {"CAB-b6f823be6ed2f70adffcb33c179d5131","fo6copa/dress_2162_18akzn_00_spmap_01.png"},
            {"CAB-32f2c6d4115c39e811cb769bda13706f","fo6copa/dress_2162_18akzn_00_spmap_02.png"},
            {"CAB-12891c415ba85a56bd471dda79652574","fo6copa/dress_2163_18akzn_00_col_01.png"},
            {"CAB-b26b06a11247f16809b231afea1ea831","fo6copa/dress_2163_18akzn_00_col_02.png"},
            {"CAB-6b66374978f5269b06df2b73d71ecf67","fo6copa/dress_2163_18akzn_00_rmask.png"},
            {"CAB-c66fc07d6194d3b4f3226d760dbe60a8","fo6copa/dress_2163_18akzn_bs_b.png"},
            {"CAB-69314d8afc4f860c86a6f31c6dd059e7","je5keui/t_office_corridor.png"},
            {"CAB-91d37939227b937a082942dc6ac3c5c3","ml4ak5a/tx_lv_000_planedropshadow01.png"},
            {"CAB-73b9af49a042169c0b350cfeaaee2f96","rbo4cuq/ob_10500_flowerpot01.png"},
            {"CAB-22886da1dfd6ab5e974d63f8bd57a076","riji2sy/18_bodyskin_2163_col.png"},
            {"CAB-c50b3391cd271b205b561f15d4837f89","riji2sy/18_eye_col.png"},
            {"CAB-ab8c66ae22e88885e62c924f27504b6e","riji2sy/18_eye_high.png"},
            {"CAB-a552f18b194a5f03a6295b3c07812502","riji2sy/18_eye_plx.png"},
            {"CAB-1d9e09b6c0fad840187d3b5b5277cf5d","riji2sy/18_eyeparts_00_col.png"},
            {"CAB-2e2298b2a85b77d3b3761060112309ac","riji2sy/18_face_00_col.png"},
            {"CAB-f98f99280b7242242be8274d10109e08","riji2sy/18_face_2162_col.png"},
            {"CAB-ccf56363ae1231ea31eb8fda1a9570a9","riji2sy/18_face_rmask.png"},
            {"CAB-181286f543b0d71fa6769ea7d25fc539","riji2sy/18_face_sd.png"},
            {"CAB-ac35d56a787620bc1f89c7e903815887","riji2sy/18_hair_00_col.png"},
            {"CAB-6a97cdc484d2ff81f996ee44d2821e3c","riji2sy/18_hair_00_rnoise.png"},
            {"CAB-1e5c119dbdd57feb8b08ebac866661a4","riji2sy/18_hair_2162_col.png"},
            {"CAB-9cd773c5ee31ea94f7847080682c2751","xq66dmq/office_living_alpha_1.png"},
            {"CAB-717910561e820ba57f861791e607604e","xq66dmq/office_living_obj03.png"},
            {"CAB-7ff3d370454371be67dd39ecf5f61bad","xq66dmq/office_living_obj05.png"},
            {"CAB-471e2fe92fb1f6099bbe09eb37065e5e","xq66dmq/office_living_obj06.png"},
            {"CAB-4a3cfb8ef1080c7d8e700301f2acc3b9","xq66dmq/office_living_obj07.png"},
            {"CAB-f8c85887e387747ce4be57443dfa84e5","xq66dmq/office_living_obj08.png"},
            {"CAB-09fe5f44711615a72f2809444a9487ad","xq66dmq/office_living_obj09.png"},
            {"CAB-790179b0136836dddf7276f1405ea5a6","xq66dmq/office_living_obj10.png"},
            {"CAB-6a529e666fb47d8102914296b1c2b4dd","xq66dmq/office_living_obj11.png"},
            {"CAB-2bf29ab1bc72eace721ad546d8a8180c","xq66dmq/office_living_obj12.png"},
            {"CAB-7d911082216e92f36990fc9c73fe0f5b","xq66dmq/office_living_obj13.png"},
            {"CAB-8b92a04f53eb89a0ba60e6bd1e38a47f","xq66dmq/office_living_obj14_01.png"},
            {"CAB-c534d3d1ba41e93f8c19a6911f44880c","xq66dmq/office_living_obj14_02.png"},
            {"CAB-9d2a85ece75383be3573dbb4e31fa3fb","xq66dmq/office_living_obj15_alpha.png"},
            {"CAB-42583a926b13735719121f95eb6cfa20","xq66dmq/office_living_obj15.png"},
            {"CAB-015d51e1385e1bf0c97d623dc700a340","xq66dmq/t_office_corridor.png"},
            {"CAB-054b3cc4ded95c797dff6d892d2d1d07","xq66dmq/t_office_kitchen_02.png"},
            {"CAB-c5945d357efdcb1b653c426d9931f1c3","xq66dmq/t_office_kitchen.png"},
            {"CAB-9b9b9557c09dd7411585d15e70eb86db","xq66dmq/t_office_living_prop.png"},
            {"CAB-d3a8041679ce978d8ea149d8b6b7153b","xq66dmq/t_office_living_tv.png"},
            {"CAB-1971ca6f3dc0b3594dc83c223a138cba","xq66dmq/t_office_living.png"},
            {"CAB-3e7f83cda4aa20fd2c5ad93a7ec63ad6","xq66dmq/t_office_obj_shadow01.png"},
            {"CAB-d4e26f8e05feabe0734082b9bcbc074d","xq66dmq/t_office_obj02.png"},
            {"CAB-efcb19ff8dc4c60a3c3174a66741ae83","xq66dmq/t_office_obj03.png"},
            {"CAB-fe0d4ed4497d3f9ef39849e65d5cd53c","xq66dmq/t_office_obj04.png"},
            {"CAB-11e849994a63c392d5f4a3246cd84fe8","xq66dmq/t_office_sky_00_1.png"},
            {"CAB-1ef71b339d96742abb0d6453b53b4e40","xq66dmq/t_office_sky_00_2.png"},
            {"CAB-a5cd56021027cc3d5d3773fca493d745","xq66dmq/t_office_sky_00.png"},
            {"CAB-b7c89256634d8dbb9b8b84e4c1df3261","xq66dmq/t_office_sky_01.png"},
            {"CAB-9c989323db54644eabd447280c6732da","xq66dmq/t_office_sky_02_1.png"},
            {"CAB-68f58023b15af05ba91050bd973dabdf","xq66dmq/t_office_sky_02.png"},
            {"CAB-dfa30cd928f7f536d791b2638294b12c","xq66dmq/t_office_sky_06.png"},
            {"CAB-313f36656f965ce5280dad6fc4421164","xq66dmq/t_office_sky_07.png"},
            {"CAB-dfd276ae894a3d8f9b6a18f1c79e5867","xq66dmq/t_office_sky_08_1.png"},
            {"CAB-a73fb131bd14bc2c15913f57e218d36a","xq66dmq/t_office_sky_08_2.png"},
            {"CAB-abdeacef53e40e1c20e19b4e98bfcc2d","xq66dmq/t_office_sky_08.png"},
            {"CAB-263704024486dcf733dd3cee6ccdeef9","xq66dmq/t_office_sky_09.png"},
            {"CAB-73d2d742d068e1efa049d7820a67b2e0","xq66dmq/t_office_sky_10.png"},
            {"CAB-987e9e432da4f4dc58c48a82dc940edc","xq66dmq/t_office_sky_11_01.png"},
            {"CAB-f17924e1fc29f05491aad3ae8ac45523","xq66dmq/t_office_sky_11_02.png"},
            {"CAB-3f4587eb117a1056194e2eab5d7e63da","xq66dmq/t_office_sky_12.png"},
            {"CAB-ab0efb42e6b52682dd4b46434286d38c","xq66dmq/t_office_sky_13.png"},
            {"CAB-399a4173989eb466567a5c8028deab75","xq66dmq/t_office_sky_14.png"},
            {"CAB-b0f6cdfeac19cfb2bdfd9fe9daf65e02","xq66dmq/t_office_sky_15.png"},
            {"CAB-022f58a3f782451c16fbd64ed6e6befe","xq66dmq/t_office_sky_16.png"},
            {"CAB-26f9a0cd4c99493d517688ba9167d17e","xq66dmq/t_office_sky_18.png"},
            {"CAB-aa07671dabd28a84dbf0aa2a6c656906","xq66dmq/t_office_sky_19.png"},
            {"CAB-59cb88f7dd500266cae6b020957e7b58","xq66dmq/t_office_sky_20.png"},
            {"CAB-ad86d5b7f7e5f008b37e4aa04752aad8","xq66dmq/t_office_sky_21_02.png"},
            {"CAB-e038ac8a5edfc23ac06943e673a6afd1","xq66dmq/t_office_sky_21.png"},
            {"CAB-a0b4df838568ff25752dc40fdd93b714","xq66dmq/t_office_sky_hikouki.png"},
            {"CAB-bcd13b21ea55689db3a85d444f8a98ea","xq66dmq/t_office_window_autumn.png"},
            {"CAB-e9848327588ef425f997678d01d7bd1a","xq66dmq/t_office_window_spring.png"},
            {"CAB-52bbe18554c2311cd599b37973fb66f3","xq66dmq/t_office_window_summer.png"},
            {"CAB-5562e4ee4db19b213d37e2dca7f58b3d","xq66dmq/t_office_window_winter_snow.png"},
            {"CAB-c825b7f8da7312bc61037731f2c16a29","xq66dmq/t_office_window_winter.png"},
            {"CAB-9b3635ce4cc53c79bec52ccadeeb9b1c","xq66dmq/t_office_window.png"},
        };
        // External logical material paths and embedded material texture references
        // from the daytime scene. Its FBX carries only five diffuse connections.
        static readonly Dictionary<string,string> OfficeSlots=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase)
        {
            {"dioramaground","ecw7i7y/dioramaground.mat.json"},
            {"m_bgmodel_3350_corridor","T_office_Corridor.png"},
            {"m_bgmodel_3350_kicthen","T_office_Kitchen.png"},
            {"m_bgmodel_3350_kicthen_alpha","T_office_Kitchen.png"},
            {"m_bgmodel_3350_living","fgr2cly/t_office_living.png"},
            {"m_bgmodel_3350_living_armrest","fgr2cly/t_office_living.png"},
            {"m_bgmodel_3350_living_obj00","fgr2cly/t_office_obj_shadow01.png"},
            {"m_bgmodel_3350_living_sofa_fab","xq66dmq/t_office_living.png"},
            {"m_bgmodel_3350_living_tv","fgr2cly/t_office_living_tv.png"},
            {"m_bgmodel_3350_pdesk","fgr2cly/t_office_pdesk.png"},
            {"m_bgmodel_3350_prop","fgr2cly/t_office_living_prop.png"},
            {"m_bgmodel_3350_sky_01","T_office_Sky_01.png"},
            {"m_bgmodel_3350_window","fgr2cly/t_office_window.png"},
            {"m_bgmodel_3350_window_summer","T_office_Window_Summer.png"},
            {"m_office_corridor_fabric","y45ahli/m_office_corridor_fabric.mat.json"},
            {"m_office_hikouki","y45ahli/m_office_hikouki.mat.json"},
            {"m_office_kicthen_alpha","y45ahli/m_office_kicthen_alpha.mat.json"},
            {"m_office_kicthen_fabric","y45ahli/m_office_kicthen_fabric.mat.json"},
            {"m_office_living_door2_base","y45ahli/m_office_living_door2_base.mat.json"},
            {"m_office_living_door2_grass","y45ahli/m_office_living_door2_grass.mat.json"},
            {"m_office_living_door2_knob","y45ahli/m_office_living_door2_knob.mat.json"},
            {"m_office_living_door_base","y45ahli/m_office_living_door_base.mat.json"},
            {"m_office_living_door_grass","y45ahli/m_office_living_door_grass.mat.json"},
            {"m_office_living_door_knob","y45ahli/m_office_living_door_knob.mat.json"},
            {"m_office_living_floor","y45ahli/m_office_living_floor.mat.json"},
            {"m_office_living_floor_diorama","fybd5oi/m_office_living_floor_diorama.mat.json"},
            {"m_office_living_metal","y45ahli/m_office_living_metal.mat.json"},
            {"m_office_living_obj00","y45ahli/m_office_living_obj00.mat.json"},
            {"m_office_living_obj01","y45ahli/m_office_living_obj01.mat.json"},
            {"m_office_living_obj01_alpha","y45ahli/m_office_living_obj01_alpha.mat.json"},
            {"m_office_living_obj02","y45ahli/m_office_living_obj02.mat.json"},
            {"m_office_living_obj03","y45ahli/m_office_living_obj03.mat.json"},
            {"m_office_living_obj04","y45ahli/m_office_living_obj04.mat.json"},
            {"m_office_living_prop_paper","y45ahli/m_office_living_prop_paper.mat.json"},
            {"m_office_living_school_bag","y45ahli/m_office_living_school_bag.mat.json"},
            {"m_office_living_sofa_fab","y45ahli/m_office_living_sofa_fab.mat.json"},
            {"m_office_living_tv","y45ahli/m_office_living_tv.mat.json"},
            {"m_office_sky_00_1","y45ahli/m_office_sky_00_1.mat.json"},
            {"m_office_sky_00_2","y45ahli/m_office_sky_00_2.mat.json"},
            {"m_office_sky_02","y45ahli/m_office_sky_02.mat.json"},
            {"m_office_sky_04","y45ahli/m_office_sky_04.mat.json"},
            {"m_office_sky_04_1","y45ahli/m_office_sky_04_1.mat.json"},
            {"m_office_sky_06","y45ahli/m_office_sky_06.mat.json"},
            {"m_office_sky_08_1","y45ahli/m_office_sky_08_1.mat.json"},
            {"m_office_sky_08_2","y45ahli/m_office_sky_08_2.mat.json"},
            {"m_office_sky_09","y45ahli/m_office_sky_09.mat.json"},
            {"m_office_sky_10","y45ahli/m_office_sky_10.mat.json"},
            {"m_office_sky_11_01","y45ahli/m_office_sky_11_01.mat.json"},
            {"m_office_sky_11_02","y45ahli/m_office_sky_11_02.mat.json"},
            {"m_office_sky_12","y45ahli/m_office_sky_12.mat.json"},
            {"m_office_sky_13","y45ahli/m_office_sky_13.mat.json"},
            {"m_office_sky_20","y45ahli/m_office_sky_20.mat.json"},
            {"m_office_sky_21","y45ahli/m_office_sky_21.mat.json"},
            {"m_office_sky_21_02","y45ahli/m_office_sky_21_02.mat.json"},
            {"m_office_sky_fog","y45ahli/m_office_sky_fog.mat.json"},
            {"m_office_sky_heavyrain","y45ahli/m_office_sky_heavyrain.mat.json"},
            {"m_office_sky_nightheavyrain","y45ahli/m_office_sky_nightheavyrain.mat.json"},
            {"m_office_sky_snow","y45ahli/m_office_sky_snow.mat.json"},
            {"m_office_window","y45ahli/m_office_window.mat.json"},
            {"m_office_window_autumn","y45ahli/m_office_window_autumn.mat.json"},
            {"m_office_window_spring","y45ahli/m_office_window_spring.mat.json"},
            {"m_office_window_summer","y45ahli/m_office_window_summer.mat.json"},
            {"m_office_window_winter","y45ahli/m_office_window_winter.mat.json"},
            {"m_office_window_winter_snow","y45ahli/m_office_window_winter_snow.mat.json"},
            {"ob_10500_flowerpot01","clxfpda/ob_10500_flowerpot01.mat.json"},
            {"ob_10502_asagaopot_01","4x6wtai/ob_10502_asagaopot_01.mat.json"},
            {"ob_10502_asagaopot_02","4x6wtai/ob_10502_asagaopot_02.mat.json"},
            {"office_living_alpha_1","y45ahli/office_living_alpha_1.mat.json"},
            {"office_living_obj03","y45ahli/office_living_obj03.mat.json"},
            {"office_living_obj05","y45ahli/office_living_obj05.mat.json"},
            {"office_living_obj06","y45ahli/office_living_obj06.mat.json"},
            {"office_living_obj07","y45ahli/office_living_obj07.mat.json"},
            {"office_living_obj08","y45ahli/office_living_obj08.mat.json"},
            {"office_living_obj09","y45ahli/office_living_obj09.mat.json"},
            {"office_living_obj10","y45ahli/office_living_obj10.mat.json"},
            {"office_living_obj11","y45ahli/office_living_obj11.mat.json"},
            {"office_living_obj12","y45ahli/office_living_obj12.mat.json"},
            {"office_living_obj13","y45ahli/office_living_obj13.mat.json"},
            {"office_living_obj14_01","y45ahli/office_living_obj14_01.mat.json"},
            {"office_living_obj14_02","y45ahli/office_living_obj14_02.mat.json"},
            {"office_living_obj15","y45ahli/office_living_obj15.mat.json"},
            {"office_living_obj15_alpha","y45ahli/office_living_obj15_alpha.mat.json"},
        };
        static readonly string[] InactiveOfficeBranches={
            "BgModel_3350/Office_Living/Office_Living/Office_Living 1/school_bag",
            "BgModel_3350/Office_Living/Office_Living/Office_Living 1/shadow",
            "BgModel_3350/Office_Living/Office_Sky_Group/Sky_BrokenCloud_Group",
            "BgModel_3350/Office_Living/Office_Sky_Group/Sky_ClearSky_Group",
            "BgModel_3350/Office_Living/Office_Sky_Group/Sky_Dusk_Group",
            "BgModel_3350/Office_Living/Office_Sky_Group/Sky_FewCloud_Group",
            "BgModel_3350/Office_Living/Office_Sky_Group/Sky_HeavyRain_Group",
            "BgModel_3350/Office_Living/Office_Sky_Group/Sky_MorningCloud_Group",
            "BgModel_3350/Office_Living/Office_Sky_Group/Sky_MorningRain_Group",
            "BgModel_3350/Office_Living/Office_Sky_Group/Sky_Morning_Group",
            "BgModel_3350/Office_Living/Office_Sky_Group/Sky_NightCloudy_Group",
            "BgModel_3350/Office_Living/Office_Sky_Group/Sky_NightFine_Group",
            "BgModel_3350/Office_Living/Office_Sky_Group/Sky_NightHeaveyRain_Group",
            "BgModel_3350/Office_Living/Office_Sky_Group/Sky_NightRain_Group",
            "BgModel_3350/Office_Living/Office_Sky_Group/Sky_NightSnow_Group",
            "BgModel_3350/Office_Living/Office_Sky_Group/Sky_OvercastClouds_Group",
            "BgModel_3350/Office_Living/Office_Sky_Group/Sky_Rain_Group",
            "BgModel_3350/Office_Living/Office_Sky_Group/Sky_ScatteredClouds_Group/Hikouki",
            "BgModel_3350/Office_Living/Office_Sky_Group/Sky_Snow_Group",
            "BgModel_3350/Office_Living/Office_Window_Group/Window_Autumn_Group/Wood_Autumn_01",
            "BgModel_3350/Office_Living/Office_Window_Group/Window_Autumn_Group/Wood_Autumn_02",
            "BgModel_3350/Office_Living/Office_Window_Group/Window_Autumn_Group/Wood_Autumn_03",
            "BgModel_3350/Office_Living/Office_Window_Group/Window_Spring_Group/Wood_Spring_01",
            "BgModel_3350/Office_Living/Office_Window_Group/Window_Spring_Group/Wood_Spring_02",
            "BgModel_3350/Office_Living/Office_Window_Group/Window_Spring_Group/Wood_Spring_03",
            "BgModel_3350/Office_Living/Office_Window_Group/Window_Summer_Group/Wood_Summer_02",
            "BgModel_3350/Office_Living/Office_Window_Group/Window_Summer_Group/Wood_Summer_03",
            "BgModel_3350/Office_Living/Office_Window_Group/Window_Winter_Group/Wood_Winter_01",
            "BgModel_3350/Office_Living/Office_Window_Group/Window_Winter_Group/Wood_Winter_02",
            "BgModel_3350/Office_Living/Office_Window_Group/Window_Winter_Group/Wood_Winter_03",
            "BgModel_3350/Office_Living/Office_Window_Group/Window_Winter_Group/Wood_Winter_04",
            "BgModel_3350/Office_Living/Season_Objects/Ob_10502_AsagaoPot",
            "BgModel_3350/Office_Living/Season_Objects/Office_Living_obj01",
            "BgModel_3350/Office_Living/Season_Objects/Office_Living_obj02",
            "BgModel_3350/Office_Living/Season_Objects/Office_Living_obj03",
            "BgModel_3350/Office_Living/Season_Objects/Office_Living_obj04",
            "BgModel_3350/Office_Living/Season_Objects/Office_Living_obj05",
            "BgModel_3350/Office_Living/Season_Objects/Office_Living_obj06",
            "BgModel_3350/Office_Living/Season_Objects/Office_Living_obj07",
            "BgModel_3350/Office_Living/Season_Objects/Office_Living_obj08",
            "BgModel_3350/Office_Living/Season_Objects/Office_Living_obj09",
            "BgModel_3350/Office_Living/Season_Objects/Office_Living_obj10",
            "BgModel_3350/Office_Living/Season_Objects/Office_Living_obj11",
            "BgModel_3350/Office_Living/Season_Objects/Office_Living_obj12",
            "BgModel_3350/Office_Living/Season_Objects/Office_Living_obj13",
            "BgModel_3350/Office_Living/Season_Objects/Office_Living_obj14",
            "BgModel_3350/Office_Living/Season_Objects/Office_Living_obj15",
        };
        public void BindModule(GameObject module,string model,string sourceFolder)
        {
            var prefab=JObject.Parse(File.ReadAllText(Path.Combine(ByPath,model+".prefab.json")));
            var objects=(JArray)prefab["objects"];
            var names=objects.Where(o=>(string)o["type"]=="GameObject")
                .ToDictionary(o=>(long)o["path_id"],o=>o["data"]);
            var transforms=objects.Where(o=>(string)o["type"]=="Transform")
                .ToDictionary(o=>(long)o["path_id"],o=>o["data"]);
            var goToTransform=new Dictionary<long,long>();
            foreach (var kv in transforms)
                goToTransform[(long)kv.Value["m_GameObject"]["m_PathID"]]=kv.Key;
            string BuildPrefabRelPath(long goId)
            {
                if (!goToTransform.TryGetValue(goId, out long trId))
                    return (string)names[goId]["m_Name"];
                var stack=new List<string>();
                while (trId!=0 && transforms.TryGetValue(trId, out var td))
                {
                    long curGo=(long)td["m_GameObject"]["m_PathID"];
                    long father=(long)td["m_Father"]["m_PathID"];
                    if (father!=0) stack.Add((string)names[curGo]["m_Name"]);
                    trId=father;
                }
                stack.Reverse();
                return stack.Count>0 ? string.Join("/", stack) : (string)names[goId]["m_Name"];
            }
            string BuildUnityRelPath(Transform t)
            {
                var stack=new List<string>();
                for (var cur=t; cur && cur!=module.transform; cur=cur.parent) stack.Add(cur.name);
                stack.Reverse();
                return string.Join("/", stack);
            }
            var renderersByPath=new Dictionary<string,List<JToken>>(StringComparer.OrdinalIgnoreCase);
            var renderersByName=new Dictionary<string,List<JToken>>(StringComparer.OrdinalIgnoreCase);
            foreach (var o in objects)
            {
                string tp=(string)o["type"];
                if (tp!="SkinnedMeshRenderer" && tp!="MeshRenderer") continue;
                var d=o["data"];
                long goId=(long)d["m_GameObject"]["m_PathID"];
                string rName=(string)names[goId]["m_Name"];
                string rPath=BuildPrefabRelPath(goId);
                if (!renderersByPath.TryGetValue(rPath, out var pl)) { pl=new List<JToken>(); renderersByPath[rPath]=pl; }
                pl.Add(d);
                if (!renderersByName.TryGetValue(rName, out var nl)) { nl=new List<JToken>(); renderersByName[rName]=nl; }
                nl.Add(d);
            }
            var consumedPathIdx=new Dictionary<string,int>(StringComparer.OrdinalIgnoreCase);
            var consumedNameIdx=new Dictionary<string,int>(StringComparer.OrdinalIgnoreCase);
            var deps=(JObject)prefab["externals"];
            var textureDeps=JObject.Parse(File.ReadAllText(Path.Combine(sourceFolder,"_done.json")))["texture_deps"]?.Values<string>();
            if (textureDeps!=null) pendingDependencies.UnionWith(textureDeps);
            var inactive=new HashSet<string>(names.Values.Where(g=>!(bool)g["m_IsActive"]).Select(g=>(string)g["m_Name"]),
                StringComparer.OrdinalIgnoreCase);
            bool IsRendererInactive(Transform t)
            {
                for (var cur=t; cur && cur!=module.transform; cur=cur.parent)
                    if (inactive.Contains(cur.name)) return true;
                return false;
            }
            bool hairNeedsUV2=false, hairHasUV2=false;
            foreach (var r in module.GetComponentsInChildren<Renderer>(true))
            {
                JToken original=null;
                string relPath=BuildUnityRelPath(r.transform);
                string strippedName=Regex.Replace(r.name, @"\s+\d+$", "");
                string strippedPath=relPath.Contains("/")
                    ? relPath.Substring(0, relPath.LastIndexOf('/') + 1) + strippedName
                    : strippedName;
                if (renderersByPath.TryGetValue(relPath, out var pathList) && pathList.Count>0)
                {
                    consumedPathIdx.TryGetValue(relPath, out int idx);
                    original=pathList[Mathf.Min(idx, pathList.Count-1)];
                    consumedPathIdx[relPath]=idx+1;
                }
                else if (strippedPath!=relPath && renderersByPath.TryGetValue(strippedPath, out pathList) && pathList.Count>0)
                {
                    consumedPathIdx.TryGetValue(strippedPath, out int idx);
                    original=pathList[Mathf.Min(idx, pathList.Count-1)];
                    consumedPathIdx[strippedPath]=idx+1;
                }
                else if (renderersByName.TryGetValue(r.name, out var nameList) && nameList.Count>0)
                {
                    consumedNameIdx.TryGetValue(r.name, out int idx);
                    original=nameList[Mathf.Min(idx, nameList.Count-1)];
                    consumedNameIdx[r.name]=idx+1;
                }
                else if (strippedName!=r.name && renderersByName.TryGetValue(strippedName, out nameList) && nameList.Count>0)
                {
                    consumedNameIdx.TryGetValue(strippedName, out int idx);
                    original=nameList[Mathf.Min(idx, nameList.Count-1)];
                    consumedNameIdx[strippedName]=idx+1;
                }
                if (original==null) throw new InvalidDataException(model+" missing source renderer "+r.name);
                var slots=original["m_Materials"].Select(ptr=>(string)deps[((int)ptr["m_FileID"]).ToString()]).ToArray();
                bool isInactive=IsRendererInactive(r.transform);
                bool hasMissingOrEmbeddedMat=slots.Any(p=>string.IsNullOrEmpty(p) ||
                    !p.EndsWith(".mat",StringComparison.OrdinalIgnoreCase) ||
                    !File.Exists(Path.Combine(ByPath,p+".json")));
                if (hasMissingOrEmbeddedMat)
                {
                    // Guard legacy/disabled meshes referencing embedded FBX materials (e.g. m_head_14/ATAMA_shadow -> 4im5mmq/shadow_00.fbx)
                    // or embedded hair band materials (m_hair_23_011_00000/band) without crashing assembly.
                    if (isInactive || !(bool)original["m_Enabled"])
                    {
                        r.enabled=false;
                        r.gameObject.SetActive(false);
                        continue;
                    }
                    var existingSlots=r.sharedMaterials;
                    var resolvedSlots=new Material[slots.Length];
                    for (int si=0;si<slots.Length;si++)
                    {
                        string sp=slots[si];
                        if (!string.IsNullOrEmpty(sp) && sp.EndsWith(".mat",StringComparison.OrdinalIgnoreCase) &&
                            File.Exists(Path.Combine(ByPath,sp+".json")))
                            resolvedSlots[si]=MaterialFrom(sp+".json");
                        else
                        {
                            Debug.LogWarning($"[PRISM Assembler] {model}/{r.name} slot[{si}] references non-.mat or missing asset '{sp ?? "null"}'; keeping imported FBX material.");
                            resolvedSlots[si]=(existingSlots!=null && si<existingSlots.Length) ? existingSlots[si] : null;
                        }
                    }
                    r.sharedMaterials=resolvedSlots;
                }
                else
                {
                    r.sharedMaterials=slots.Select(p=>MaterialFrom(p+".json")).ToArray();
                }
                r.enabled=(bool)original["m_Enabled"];
                if (model.StartsWith("m_hair_") && r is SkinnedMeshRenderer skinned && slots.Any(s=>s!=null && s.Contains("/m_hair_")))
                {
                    hairNeedsUV2=true;
                    if (skinned.sharedMesh.HasVertexAttribute(VertexAttribute.TexCoord1)) hairHasUV2=true;
                }
            }
            if (hairNeedsUV2 && !hairHasUV2)
                throw new InvalidDataException(model+" lost all source UV2 streams.");
            foreach (var t in module.GetComponentsInChildren<Transform>(true))
            {
                if (t==module.transform) continue;
                if (inactive.Contains(t.name) || t.name.Equals("MaterialHolder", StringComparison.OrdinalIgnoreCase))
                    t.gameObject.SetActive(false);
            }
            ApplyDefaultSwitchModels(module, model, objects, names);
            if (model.StartsWith("m_acce", StringComparison.OrdinalIgnoreCase) ||
                model.StartsWith("m_hair", StringComparison.OrdinalIgnoreCase))
                CollectHeadMaterialOverrides(model, objects, names, deps);
            RestoreCloth(module,objects,names);
            clothModules.Add(new PrismClothPhysicsBakerEditor.ModuleJsonRecord
            {
                module = module,
                model = model,
                objects = objects,
                names = names
            });
        }

        public void CollectHeadMaterialOverridesOnly(string model, string sourceFolder)
        {
            string prefabPath = Path.Combine(ByPath, model + ".prefab.json");
            if (!File.Exists(prefabPath)) return;
            var prefab = JObject.Parse(File.ReadAllText(prefabPath));
            var objects = (JArray)prefab["objects"];
            var names = objects.Where(o => (string)o["type"] == "GameObject")
                .ToDictionary(o => (long)o["path_id"], o => o["data"]);
            var deps = (JObject)prefab["externals"];
            string donePath = string.IsNullOrEmpty(sourceFolder) ? null : Path.Combine(sourceFolder, "_done.json");
            if (!string.IsNullOrEmpty(donePath) && File.Exists(donePath))
            {
                var textureDeps = JObject.Parse(File.ReadAllText(donePath))["texture_deps"]?.Values<string>();
                if (textureDeps != null) pendingDependencies.UnionWith(textureDeps);
            }
            CollectHeadMaterialOverrides(model, objects, names, deps);
        }

        void ApplyDefaultSwitchModels(GameObject module, string model, JArray objects, Dictionary<long, JToken> names)
        {
            if (!module || objects == null || names == null) return;
            var objsById = new Dictionary<long, JToken>(objects.Count);
            foreach (var o in objects) objsById[(long)o["path_id"]] = o;

            string ResolveGoName(long pid)
            {
                if (pid == 0) return null;
                if (names.TryGetValue(pid, out var go)) return (string)go["m_Name"];
                if (objsById.TryGetValue(pid, out var comp))
                {
                    long goId = (long?)comp?["data"]?["m_GameObject"]?["m_PathID"] ?? 0L;
                    if (goId != 0 && names.TryGetValue(goId, out var cgo)) return (string)cgo["m_Name"];
                }
                return null;
            }

            foreach (var o in objects)
            {
                if ((string)o["type"] != "MonoBehaviour") continue;
                var d = o["data"];
                var units = d?["switchUnitData"] as JArray;
                if (units == null || units.Count < 2) continue;

                string switchId = (string)d["switchID"] ?? "";
                // Preserve locked IsWearableLive indoor RoomShoes vs outdoor shoes mutual exclusion.
                if (switchId.Equals("Shoes", StringComparison.OrdinalIgnoreCase)) continue;

                var unitNameSets = new List<HashSet<string>>(units.Count);
                bool touchesRoomShoes = false;
                for (int ui = 0; ui < units.Count; ui++)
                {
                    var set = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                    var listMesh = units[ui]?["listMesh"] as JArray;
                    if (listMesh != null)
                    {
                        foreach (var ptr in listMesh)
                        {
                            long pid = (long?)ptr?["m_PathID"] ?? 0L;
                            string nm = ResolveGoName(pid);
                            if (string.IsNullOrEmpty(nm)) continue;
                            set.Add(nm);
                            if (nm.Equals("RoomShoes", StringComparison.OrdinalIgnoreCase)) touchesRoomShoes = true;
                        }
                    }
                    unitNameSets.Add(set);
                }
                if (touchesRoomShoes) continue;

                // Official PRISM.SwitchModel.Awake() -> DoSwitch(0): enable unit[0], disable all other variant meshes.
                var activeNames = unitNameSets[0];
                var hideNames = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                for (int ui = 1; ui < unitNameSets.Count; ui++)
                {
                    foreach (var nm in unitNameSets[ui])
                        if (!activeNames.Contains(nm)) hideNames.Add(nm);
                }
                if (activeNames.Count == 0 && hideNames.Count == 0) continue;

                int hiddenCount = 0, shownCount = 0;
                foreach (var t in module.GetComponentsInChildren<Transform>(true))
                {
                    if (t == module.transform) continue;
                    if (hideNames.Contains(t.name))
                    {
                        t.gameObject.SetActive(false);
                        hiddenCount++;
                    }
                    else if (activeNames.Contains(t.name))
                    {
                        t.gameObject.SetActive(true);
                        shownCount++;
                    }
                }
                Debug.Log($"[PRISM SwitchModel] {model} id='{switchId}' units={units.Count} default=0 (shown={shownCount}, hidden={hiddenCount})");
            }
        }

        void CollectHeadMaterialOverrides(string model, JArray objects, Dictionary<long, JToken> names, JObject deps)
        {
            if (objects == null || deps == null) return;
            var scripts = PrismCharacterAssemblerEditor.GetMonoScripts();
            var objsById = new Dictionary<long, JToken>(objects.Count);
            foreach (var o in objects) objsById[(long)o["path_id"]] = o;

            foreach (var o in objects)
            {
                if ((string)o["type"] != "MonoBehaviour") continue;
                var d = o["data"];
                long sid = (long?)d?["m_Script"]?["m_PathID"] ?? 0L;
                if (!scripts.TryGetValue(sid, out var cls)) continue;

                // P2-1: AccessoryMetaComponent (1,006 contact lenses + 1,016 makeup + masks) & HairMetaComponent (868 dyed-eyebrow hairstyles)
                bool isAcceMeta = cls.EndsWith("AccessoryMetaComponent", StringComparison.Ordinal);
                bool isHairMeta = cls.EndsWith("HairMetaComponent", StringComparison.Ordinal);
                if (isAcceMeta || isHairMeta)
                {
                    var holderList = d["materialHolderMeshRenderers"] as JArray;
                    if (holderList != null)
                    {
                        foreach (var ptr in holderList)
                        {
                            long rPid = (long?)ptr?["m_PathID"] ?? 0L;
                            if (rPid == 0 || !objsById.TryGetValue(rPid, out var rObj)) continue;
                            var rData = rObj["data"];
                            long goId = (long?)rData?["m_GameObject"]?["m_PathID"] ?? 0L;
                            if (!names.TryGetValue(goId, out var goData)) continue;
                            string targetId = (string)goData["m_Name"];
                            var matPtrs = rData["m_Materials"] as JArray;
                            if (matPtrs == null || matPtrs.Count == 0) continue;
                            var logicalMats = matPtrs
                                .Select(p => (string)deps[((int)p["m_FileID"]).ToString()])
                                .Where(s => !string.IsNullOrEmpty(s) && s.EndsWith(".mat", StringComparison.OrdinalIgnoreCase))
                                .ToArray();
                            if (logicalMats.Length == 0) continue;
                            headMaterialOverrides.Add(new HeadMaterialOverride
                            {
                                sourceModel = model,
                                targetId = targetId,
                                applyOrder = isHairMeta ? -10 : 0,
                                sequenceIndex = headOverrideSeq++,
                                logicalMats = logicalMats
                            });
                        }
                    }
                }
                // P2-2: PRISM.MaterialHolderComponent.applyMaterialDataList (45 eyepatches/masks hiding eye/eyelash/eyebrow)
                else if (cls.EndsWith("MaterialHolderComponent", StringComparison.Ordinal))
                {
                    var applyList = d["applyMaterialDataList"] as JArray;
                    if (applyList != null)
                    {
                        foreach (var item in applyList)
                        {
                            string targetId = (string)item["id"];
                            if (string.IsNullOrEmpty(targetId)) continue;
                            int order = (int?)item["applyOrder"] ?? 0;
                            var matPtrs = item["materials"] as JArray;
                            if (matPtrs == null || matPtrs.Count == 0) continue;
                            var logicalMats = matPtrs
                                .Select(p => (string)deps[((int)p["m_FileID"]).ToString()])
                                .Where(s => !string.IsNullOrEmpty(s) && s.EndsWith(".mat", StringComparison.OrdinalIgnoreCase))
                                .ToArray();
                            if (logicalMats.Length == 0) continue;
                            headMaterialOverrides.Add(new HeadMaterialOverride
                            {
                                sourceModel = model,
                                targetId = targetId,
                                applyOrder = order,
                                sequenceIndex = headOverrideSeq++,
                                logicalMats = logicalMats
                            });
                        }
                    }
                }
            }
        }

        Material CloneEyeMaterialWithIrisUV(Material sourceMat, string logicalMat, Vector4 targetIrisUV, string eyeTag)
        {
            string relMatPath = Path.ChangeExtension(logicalMat, null);
            string baseNoExt = relMatPath.EndsWith(".mat", StringComparison.OrdinalIgnoreCase)
                ? relMatPath.Substring(0, relMatPath.Length - 4) : relMatPath;
            string suffix = skinCharaId > 0 ? $"_{eyeTag}_c{skinCharaId:00}.mat" : $"_{eyeTag}.mat";
            string cacheKey = $"{logicalMat}#{eyeTag}#c{skinCharaId:00}#{targetIrisUV.x:F5},{targetIrisUV.y:F5},{targetIrisUV.z:F5},{targetIrisUV.w:F5}";
            if (materials.TryGetValue(cacheKey, out var cached)) return cached;
            Material cloned = new Material(sourceMat) { name = sourceMat.name + "_" + eyeTag };
            try
            {
                if (cloned.HasProperty("_IrisUV"))
                    cloned.SetVector("_IrisUV", targetIrisUV);
                var result = Persist(cloned, Out + "/Materials/" + baseNoExt + suffix);
                materials[cacheKey] = result;
                return result;
            }
            finally { if (cloned && !AssetDatabase.Contains(cloned)) Object.DestroyImmediate(cloned); }
        }

        public int ApplyHeadMaterialOverrides(GameObject head)
        {
            if (!head || headMaterialOverrides.Count == 0) return 0;
            var headRenderers = head.GetComponentsInChildren<Renderer>(true);
            // Snapshot original material names & original _IrisUV before any override mutates slots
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
                string tid = targetId.ToLowerInvariant();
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
                        case "m_eyebrow_l":
                        case "m_eyebrow_off_l": return rn == "eyebrow_l";
                        case "m_eyebrow_r":
                        case "m_eyebrow_off_r": return rn == "eyebrow_r";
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
            foreach (var ov in headMaterialOverrides.OrderBy(x => x.applyOrder).ThenBy(x => x.sequenceIndex))
            {
                var targets = ResolveTargets(ov.targetId, ov.logicalMats[0]);
                if (targets.Count == 0) continue;
                foreach (var target in targets)
                {
                    bool isRightEye = target.name.Equals("eyesclera_R", StringComparison.OrdinalIgnoreCase);
                    bool isLeftEye = target.name.Equals("eyesclera_L", StringComparison.OrdinalIgnoreCase);
                    var newMats = new Material[ov.logicalMats.Length];
                    for (int i = 0; i < ov.logicalMats.Length; i++)
                    {
                        string matJson = ov.logicalMats[i] + ".json";
                        if (!File.Exists(Path.Combine(ByPath, matJson))) continue;
                        var mat = MaterialFrom(matJson);
                        // Protect per-eye _IrisUV offset (984/998 contact lenses share m_eye_l_*.mat for both L & R eyes,
                        // and cross-character heterochromia must preserve the host character's exact eye UV calibration).
                        if (mat && mat.HasProperty("_IrisUV"))
                        {
                            if (isRightEye && hasRightIrisUV)
                                mat = CloneEyeMaterialWithIrisUV(mat, ov.logicalMats[i], origRightIrisUV, "eyeR");
                            else if (isLeftEye && hasLeftIrisUV && Vector4.Distance(mat.GetVector("_IrisUV"), origLeftIrisUV) > 1e-4f)
                                mat = CloneEyeMaterialWithIrisUV(mat, ov.logicalMats[i], origLeftIrisUV, "eyeL");
                        }
                        newMats[i] = mat;
                    }
                    if (newMats.All(m => m != null))
                    {
                        target.sharedMaterials = newMats;
                        applied++;
                    }
                }
            }
            return applied;
        }

        public PrismClothAndColliderDriver AttachPrismClothDriver(GameObject characterRoot, GameObject bodyModule, GameObject headModule, float bodyShape)
        {
            return PrismClothPhysicsBakerEditor.BakeClothDriver(characterRoot, bodyModule, headModule, clothModules, bodyShape);
        }

        public static float PlaneDropShadowAlpha = 0.28f;

        public Material MaterialFrom(string logical)
        {
            string lowerLogical=logical.ToLowerInvariant();
            string lowerFile=Path.GetFileName(lowerLogical);
            bool isFaceLogical=lowerFile=="m_face.mat.json" || lowerFile=="m_faceline.mat.json" || lowerFile.StartsWith("m_face_");
            bool isSkinOrFaceLogical=skinCharaId>0 && (isFaceLogical ||
                (lowerLogical.Contains("_skin_") && !lowerLogical.Contains("_bloom")));
            string cacheKey=isSkinOrFaceLogical ? $"{logical}#c{skinCharaId:00}" : logical;
            if (materials.TryGetValue(cacheKey,out var existing)) return existing;
            JObject j=JObject.Parse(File.ReadAllText(Path.Combine(ByPath,logical)));
            string name=(string)j["name"], lower=name.ToLowerInvariant();
            bool isFaceMat=lower=="m_face" || lower=="m_faceline" || lower.StartsWith("m_face_");
            bool isBodySkinMat=lower.Contains("_skin_") && !lower.Contains("_bloom");
            if (skinCharaId>0 && (isFaceMat || isBodySkinMat))
            {
                cacheKey=$"{logical}#c{skinCharaId:00}";
                if (materials.TryGetValue(cacheKey,out existing)) return existing;
            }
            string family=Path.GetFileName((string)j["shader"]).ToLowerInvariant() switch
            {
                "cab-b93429175466ee6ae523acc6a020df9c"=>"CharacterOutline",
                "cab-5c815abc49f48d44e8dd532e3cee44e6"=>"Hair",
                "cab-175e75dcb80f7c90f6d3a06c5b6d9d58"=>"EyeBall",
                "cab-d5188c944c4dc926ffd7612229c87f07"=>"FakeShadow",
                "cab-638ec824f9166b920c29ce14cf9826ba"=>"HoleMouth",
                "cab-56139d9729cb3b1abe0767527f34e4c4"=>"TextureAddScrollCustom",      // vogr01..06
                "cab-4f44a886355f774188874437befdc1b7"=>"TextureAddScrollLightAdjust", // cscn01 透明流光
                "cab-bb97489ab1bc3f12740623dcb893e84f"=>"UnlitTransparent",            // nonedr 透明配饰
                "cab-c6520ec03d3de12bad2f3eb903255259"=>"CharacterUnlit",              // 眉毛/睫毛/丝带/镂空
                "cab-ab4ab8ce25dfaa682dbdbb672000cea0"=>"CharacterUnlitBloom",         // 透明发光材质
                "cab-341c028b912e26d446f7f371c12d2821"=>"MaskedRigid",                 // m_mouth_inner 纯 Unlit + Stencil
                "cab-9a5ce73daa4af3a08539825437dbf3fc"=>"NormalTextureMaskBlend",      // 腮红/面绘正片叠底 + Stencil
                "cab-74eb907c3278b7753e2852be9c90e251"=>"HairBloom",                   // 发饰发光
                "cab-6e831491471c0cd59fd78f63bebd5366" when lower=="planedropshadow"=>"PlaneDropShadow",
                _=>throw new InvalidDataException("Unsupported character shader at "+logical+": "+j["shader"])
            };
            Material mat=NewMaterial("PRISM/"+family,name);
            try
            {
                foreach (var p in ((JObject)j["colors"]).Properties())
                {
                    float[] v=p.Value.Values<float>().ToArray();
                    if (mat.HasProperty(p.Name)) mat.SetVector(p.Name,new Vector4(v[0],v[1],v[2],v[3]));
                }
                foreach (var p in ((JObject)j["floats"]).Properties())
                    if (mat.HasProperty(p.Name)) mat.SetFloat(p.Name,(float)p.Value);
                foreach (var p in ((JObject)j["textures"]).Properties())
                {
                    if (p.Value.Type==JTokenType.Null || !mat.HasProperty(p.Name)) continue;
                    // Wolf-ear accessory uses ring A with a strictly black multiplier.
                    // A zero contribution needs no GPU cube allocation.
                    if (p.Name=="_AngelRingTex" && mat.GetColor("_AngelRingColor").maxColorComponent==0) continue;
                    mat.SetTexture(p.Name,p.Name=="_AngelRingTex" ? (Texture)RingCube((string)p.Value) :
                        TextureFrom(Resolve((string)p.Value),p.Name=="_BumpMap",p.Name));
                }
                mat.renderQueue=(int)j["renderQueue"];
                if ((float?)j["floats"]["_SPECULAR"]>0) mat.EnableKeyword("_SPECULAR_ON");
                if (isFaceMat || isBodySkinMat)
                {
                    if (mat.HasProperty("_DarkColor") && mat.HasProperty("_BrightColor"))
                    {
                        Vector4 dark=mat.GetVector("_DarkColor");
                        bool isNeutralDark=Mathf.Abs(dark.x-0.5f)<0.003f && Mathf.Abs(dark.y-0.5f)<0.003f && Mathf.Abs(dark.z-0.5f)<0.003f;
                        if (isFaceMat)
                        {
                            if (isNeutralDark) mat.SetColor("_DarkColor", faceSkinDark);
                            mat.SetColor("_BrightColor", faceSkinBright);
                        }
                        else if (isBodySkinMat)
                        {
                            if (isNeutralDark) mat.SetColor("_DarkColor", bodySkinDark);
                            mat.SetColor("_BrightColor", bodySkinBright);
                        }
                    }
                }
                // Official CharacterUnlit handles eyebrows/eyelashes natively without Toon/Outline/GreaterDepth.
                // Retain _PrismBrow=1 only so PrismSelfShadowCaster/DepthOnly skip brow cards cleanly.
                if (lower=="m_eyebrow" || lower.StartsWith("m_eyebrow_") || lower.StartsWith("m_eyelash"))
                {
                    if (mat.HasProperty("_PrismBrow")) mat.SetFloat("_PrismBrow",1);
                    if (family=="CharacterOutline") mat.SetShaderPassEnabled("LB_Outline02",false);
                }
                // Official NormalTextureMaskBlend uses _StencilRef as both Ref and ReadMask:
                // - Glasses lenses (_StencilRef=0) need _StencilReadMask=0 so they pass over face (Stencil=1) & background (0).
                // - Cheek blush / facepaint (_StencilRef=1) keeps _StencilReadMask=1 so it stays restricted to face.
                if (family=="NormalTextureMaskBlend" && !((JObject)j["floats"]).ContainsKey("_StencilReadMask") && mat.HasProperty("_StencilReadMask"))
                {
                    mat.SetFloat("_StencilReadMask", mat.GetFloat("_StencilRef"));
                }
                mat.SetShaderPassEnabled("GreaterDepth",false);
                if (family=="PlaneDropShadow")
                {
                    // Fix P0-1 & P0-4: Keep URP/Unlit Transparent at queue 3002 (after rug q=3000, ZTest=LEqual & ZWrite=Off)
                    // so the official radial tx_lv_000_planedropshadow01.png sits cleanly on top of the rug and strictly behind shoes,
                    // using near-official opacity (official alpha=0.2549; default 0.28f in [0.26..0.30]).
                    Texture dropTex = mat.GetTexture("_MainTex");
                    Object.DestroyImmediate(mat);
                    mat = NewMaterial("Universal Render Pipeline/Unlit", name);
                    if (dropTex) mat.SetTexture("_BaseMap", dropTex);
                    mat.SetColor("_BaseColor", new Color(0.04717f, 0.0465f, 0.0465f, PlaneDropShadowAlpha));
                    mat.SetFloat("_Surface", 1f);
                    mat.SetFloat("_Blend", 0f);
                    mat.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
                    mat.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
                    mat.SetFloat("_ZWrite", 0f);
                    mat.SetFloat("_Cull", 0f);
                    mat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                    mat.SetOverrideTag("RenderType", "Transparent");
                    mat.SetFloat("_QueueOffset", 2f);
                    mat.renderQueue = 3002;
                }
                string relMatPath=Path.ChangeExtension(logical,null);
                if (skinCharaId>0 && (isFaceMat || isBodySkinMat) && relMatPath.EndsWith(".mat",StringComparison.OrdinalIgnoreCase))
                    relMatPath=relMatPath.Substring(0,relMatPath.Length-4)+$"_c{skinCharaId:00}.mat";
                var result=Persist(mat,Out+"/Materials/"+relMatPath);
                materials[cacheKey]=result; return result;
            }
            finally { if (mat && !AssetDatabase.Contains(mat)) Object.DestroyImmediate(mat); }
        }
        static Material NewMaterial(string shader,string name)
        {
            var s=Shader.Find(shader);
            if (!s || ShaderUtil.ShaderHasError(s)) throw new InvalidOperationException("Missing or invalid shader "+shader);
            return new Material(s){name=name};
        }
        static Material Persist(Material mat,string path)
        {
            PrismCharacterAssemblerEditor.Folder(Path.GetDirectoryName(path).Replace('\\','/'));
            var existing=AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!existing) { AssetDatabase.CreateAsset(mat,path); return mat; }
            EditorUtility.CopySerialized(mat,existing); EditorUtility.SetDirty(existing);
            Object.DestroyImmediate(mat); return existing;
        }
        readonly HashSet<string> pendingDependencies=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        string Resolve(string reference)
        {
            if (!reference.StartsWith("archive:",StringComparison.OrdinalIgnoreCase)) return reference;
            string cab=Path.GetFileName(reference);
            if (!cabPaths.TryGetValue(cab,out var path))
            {
                DiscoverDependencies();
                if (!cabPaths.TryGetValue(cab,out path)) throw new InvalidDataException("Unresolved texture "+reference);
            }
            return path;
        }
        internal static bool IsNonColorDataTexture(string assetOrLogicalPath, bool normal, string shaderProp)
        {
            if (normal) return true;
            if (!string.IsNullOrEmpty(shaderProp))
            {
                switch (shaderProp)
                {
                    case "_OutlineTex":
                    case "_ShadeTex":
                    case "_MaskTex":
                    case "_RimEffectTex":
                    case "_SpecularMap":
                    case "_NoiseTex":
                    case "_BumpMap":
                    case "_ParallaxMap":
                        return true;
                }
            }
            string fn=Path.GetFileNameWithoutExtension(assetOrLogicalPath ?? "").ToLowerInvariant();
            return fn.Contains("_lmask") || fn.Contains("_ol") || fn.Contains("linemask") || fn.Contains("_ot_")
                || fn.EndsWith("_sd") || fn.Contains("_sd_") || fn.EndsWith("_bs_b") || fn.Contains("_bs_b_")
                || fn.EndsWith("_st") || fn.Contains("_st_")
                || fn.Contains("_msk") || fn.Contains("_mask") || fn.Contains("_rmask") || fn.Contains("rimmask") || fn.Contains("ringmask")
                || fn.Contains("_spmap") || fn.Contains("_spec")
                || fn.Contains("_rnoise") || fn.Contains("_noise")
                || fn.EndsWith("_plx") || fn.Contains("_plx_");
        }
        internal static bool NeedsUncompressedDataTexture(string assetOrLogicalPath, string shaderProp)
        {
            if (shaderProp=="_ShadeTex" || shaderProp=="_OutlineTex") return true;
            string fn=Path.GetFileNameWithoutExtension(assetOrLogicalPath ?? "").ToLowerInvariant();
            return fn.EndsWith("_sd") || fn.Contains("_sd_") || fn.EndsWith("_bs_b") || fn.Contains("_bs_b_")
                || fn.EndsWith("_st") || fn.Contains("_st_")
                || fn.Contains("_lmask") || fn.Contains("_ol") || fn.Contains("linemask") || fn.Contains("_ot_");
        }
        Texture2D TextureFrom(string logical,bool normal=false,string shaderProp=null)
        {
            string source=Path.Combine(ByPath,logical);
            if (!File.Exists(source)) source=Path.ChangeExtension(source,".png");
            return ImportTexture(source,Path.ChangeExtension(logical,Path.GetExtension(source)),normal,shaderProp);
        }
        Texture2D ImportTexture(string source,string logical,bool normal=false,string shaderProp=null)
        {
            string dest=Out+"/Textures/"+(normal ? "Normals/" : "")+logical.Replace('\\','/');
            bool isData=IsNonColorDataTexture(logical, normal, shaderProp);
            bool uncompressed=NeedsUncompressedDataTexture(logical, shaderProp);
            bool hasCached=textures.TryGetValue(dest,out var cached);
            if (!hasCached) PrismCharacterAssemblerEditor.WriteAsset(dest,File.ReadAllBytes(source));
            var importer=(TextureImporter)AssetImporter.GetAtPath(dest);
            bool dirty=false;
            if (normal && importer.textureType!=TextureImporterType.NormalMap)
            {
                importer.textureType=TextureImporterType.NormalMap; dirty=true;
            }
            if (!normal && importer.anisoLevel<16)
            {
                importer.anisoLevel=16; dirty=true;
            }
            if (isData && importer.sRGBTexture)
            {
                importer.sRGBTexture=false; dirty=true;
            }
            if (uncompressed && importer.textureCompression!=TextureImporterCompression.Uncompressed)
            {
                importer.textureCompression=TextureImporterCompression.Uncompressed; dirty=true;
            }
            if (dirty) importer.SaveAndReimport();
            if (hasCached && !dirty && cached) return cached;
            var t=AssetDatabase.LoadAssetAtPath<Texture2D>(dest);
            if (!t) throw new InvalidDataException("Texture import failed: "+source);
            textures[dest]=t; return t;
        }
        public static (int srgbFixed, int uncompressedFixed) ReimportAllExistingDataTextures()
        {
            var dataProps=new HashSet<string>(StringComparer.Ordinal)
            {
                "_OutlineTex","_ShadeTex","_MaskTex","_RimEffectTex","_SpecularMap","_NoiseTex","_BumpMap","_ParallaxMap"
            };
            var uncompProps=new HashSet<string>(StringComparer.Ordinal)
            {
                "_ShadeTex","_OutlineTex"
            };
            var forceDataPaths=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            var forceUncompPaths=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (string guid in AssetDatabase.FindAssets("t:Material", new[]{Out+"/Materials"}))
            {
                string mp=AssetDatabase.GUIDToAssetPath(guid);
                var mat=AssetDatabase.LoadAssetAtPath<Material>(mp);
                if (!mat) continue;
                foreach (string prop in dataProps)
                {
                    if (!mat.HasProperty(prop)) continue;
                    var tex=mat.GetTexture(prop) as Texture2D;
                    if (!tex) continue;
                    string tp=AssetDatabase.GetAssetPath(tex);
                    if (string.IsNullOrEmpty(tp) || !tp.StartsWith(Out+"/Textures/", StringComparison.OrdinalIgnoreCase)) continue;
                    forceDataPaths.Add(tp);
                    if (uncompProps.Contains(prop)) forceUncompPaths.Add(tp);
                }
            }
            int srgbFixed=0, uncompFixed=0;
            AssetDatabase.StartAssetEditing();
            try
            {
                foreach (string guid in AssetDatabase.FindAssets("t:Texture2D", new[]{Out+"/Textures"}))
                {
                    string tp=AssetDatabase.GUIDToAssetPath(guid);
                    if (tp.StartsWith(Out+"/Textures/Office/", StringComparison.OrdinalIgnoreCase)) continue;
                    var imp=AssetImporter.GetAtPath(tp) as TextureImporter;
                    if (!imp) continue;
                    bool isNorm=imp.textureType==TextureImporterType.NormalMap;
                    bool wantData=forceDataPaths.Contains(tp) || IsNonColorDataTexture(tp, isNorm, null);
                    bool wantUncomp=forceUncompPaths.Contains(tp) || NeedsUncompressedDataTexture(tp, null);
                    bool dirty=false;
                    if (wantData && imp.sRGBTexture)
                    {
                        imp.sRGBTexture=false; dirty=true; srgbFixed++;
                    }
                    if (wantUncomp && imp.textureCompression!=TextureImporterCompression.Uncompressed)
                    {
                        imp.textureCompression=TextureImporterCompression.Uncompressed; dirty=true; uncompFixed++;
                    }
                    if (!isNorm && imp.anisoLevel<16)
                    {
                        imp.anisoLevel=16; dirty=true;
                    }
                    if (dirty) imp.SaveAndReimport();
                }
            }
            finally
            {
                AssetDatabase.StopAssetEditing();
                AssetDatabase.Refresh();
            }
            Debug.Log($"[PRISM DataTex] Reimported existing data textures: srgbFixed={srgbFixed}, uncompressedFixed={uncompFixed}");
            return (srgbFixed, uncompFixed);
        }
        internal Texture2D NamedMakeup(string file,int charaId)
        {
            if (charaId==18) return TextureFrom("riji2sy/"+file);
            string path=Directory.EnumerateFiles(ByPath,file,SearchOption.AllDirectories).Single();
            return TextureFrom(Path.GetRelativePath(ByPath,path));
        }
        static readonly Dictionary<string,string> RingBundleHashes=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase)
        {
            {"hair_ring_a","V2SQOUBVMWRUGRCFWZO3WFW3LE"},
            {"hair_ring_b","OF7GYYWV23EVJ2V47RJVNTRIA4"},
            {"hair_ring_c","TGSDCXZX3QXTGUJ2KOHYMCRRQU"},
            {"hair_ring_d","WR4C3MV7SKSJFLNLHV7MOFPG54"},
            {"hair_ring_e","7GXAM4DAO2IBTXXFM5VKFQZ6UE"},
        };
        public void EnsureAllHairRingCubemaps()
        {
            foreach (var stem in new[]{"hair_ring_a","hair_ring_b","hair_ring_c","hair_ring_d","hair_ring_e"})
                RingCube(stem);
            AssetDatabase.SaveAssets();
        }
        Cubemap RingCube(string reference)
        {
            string stem=Path.GetFileNameWithoutExtension(Resolve(reference));
            if (ring && ring.name==stem && (stem=="hair_ring_b" || ring.graphicsFormat==UnityEngine.Experimental.Rendering.GraphicsFormat.R8G8B8A8_SRGB))
                return ring;
            if (stem=="hair_ring_b")
                return ring=PrismCharacterAssemblerEditor.Need<Cubemap>("Assets/_PRISM/Character/HairRingB.asset");
            string folder=Out+"/Textures/Cubemaps"; PrismCharacterAssemblerEditor.Folder(folder);
            string asset=folder+"/"+stem+".asset";
            var existing=AssetDatabase.LoadAssetAtPath<Cubemap>(asset);
            if (existing && existing.graphicsFormat==UnityEngine.Experimental.Rendering.GraphicsFormat.R8G8B8A8_SRGB)
                return ring=existing;
            string[] suffix={"px","nx","py","ny","pz","nz"};
            Cubemap created=null;
            try
            {
                bool hasPngs=File.Exists(Path.Combine(ByPath,"cvhxcxi",stem+"_px.png")) || File.Exists(Path.Combine(Shared,stem+"_px.png"));
                if (!hasPngs && RingBundleHashes.TryGetValue(stem,out var hash))
                {
                    string bp=Path.Combine(@"D:\SCSPDownloader\SCSPDownloader\.scsp-cache",hash);
                    byte[] hdr=new byte[64];
                    using (var fs=File.OpenRead(bp)) fs.Read(hdr,0,hdr.Length);
                    int off=Encoding.ASCII.GetString(hdr).IndexOf("UnityFS\0",StringComparison.Ordinal);
                    var ab=AssetBundle.LoadFromFile(bp,0u,(ulong)off);
                    Shader blitShader=null; Material blitMat=null; RenderTexture rt=null; Texture2D tex=null;
                    var prevActive=RenderTexture.active;
                    try
                    {
                        var srcCube=ab.LoadAllAssets<Cubemap>().FirstOrDefault() ?? throw new InvalidDataException("Missing Cubemap in "+bp);
                        int sz=srcCube.width;
                        blitShader=ShaderUtil.CreateShaderAsset(@"Shader ""Hidden/PrismExtractCubeFace"" {
Properties { _Cube (""Cube"", CUBE) = """" {} _Face (""Face"", Int) = 0 }
SubShader { Pass { Cull Off ZWrite Off ZTest Always
CGPROGRAM
#pragma vertex vert_img
#pragma fragment frag
#include ""UnityCG.cginc""
samplerCUBE _Cube; int _Face;
fixed4 frag(v2f_img i) : SV_Target {
    float u = i.uv.x * 2.0 - 1.0;
    float w = i.uv.y * 2.0 - 1.0;
    float3 d = float3(0,0,1);
    if (_Face == 0) d = float3( 1,  w, -u);
    else if (_Face == 1) d = float3(-1,  w,  u);
    else if (_Face == 2) d = float3( u,  1, -w);
    else if (_Face == 3) d = float3( u, -1,  w);
    else if (_Face == 4) d = float3( u,  w,  1);
    else                 d = float3(-u,  w, -1);
    return texCUBElod(_Cube, float4(normalize(d), 0));
}
ENDCG } } }");
                        blitMat=new Material(blitShader); blitMat.SetTexture("_Cube",srcCube);
                        var rtDesc=new RenderTextureDescriptor(sz,sz,UnityEngine.Experimental.Rendering.GraphicsFormat.R8G8B8A8_UNorm,0){sRGB=false};
                        rt=new RenderTexture(rtDesc); rt.Create();
                        tex=new Texture2D(sz,sz,TextureFormat.RGBA32,false,true);
                        created=new Cubemap(sz,UnityEngine.Experimental.Rendering.GraphicsFormat.R8G8B8A8_SRGB,
                            UnityEngine.Experimental.Rendering.TextureCreationFlags.MipChain)
                            {name=stem,wrapMode=TextureWrapMode.Clamp,filterMode=FilterMode.Trilinear};
                        for (int f=0;f<6;f++)
                        {
                            blitMat.SetInt("_Face",f);
                            Graphics.Blit(null,rt,blitMat);
                            RenderTexture.active=rt;
                            tex.ReadPixels(new Rect(0,0,sz,sz),0,0); tex.Apply(false,false);
                            var src=tex.GetPixels32(); var dst=new Color32[src.Length];
                            for (int y=0;y<sz;y++) Array.Copy(src,(sz-1-y)*sz,dst,y*sz,sz);
                            created.SetPixelData(dst,0,(CubemapFace)f);
                        }
                        created.Apply(true,false);
                    }
                    finally
                    {
                        RenderTexture.active=prevActive;
                        if (rt) { rt.Release(); Object.DestroyImmediate(rt); }
                        if (tex) Object.DestroyImmediate(tex);
                        if (blitMat) Object.DestroyImmediate(blitMat);
                        if (blitShader) Object.DestroyImmediate(blitShader);
                        if (ab) ab.Unload(true);
                    }
                }
                else
                {
                    for (int i=0;i<6;i++)
                    {
                        string file=stem+"_"+suffix[i]+".png";
                        string path=Path.Combine(ByPath,"cvhxcxi",file);
                        if (!File.Exists(path)) path=Path.Combine(Shared,file);
                        var tex=new Texture2D(2,2,TextureFormat.RGBA32,false,true);
                        try
                        {
                            if (!ImageConversion.LoadImage(tex,File.ReadAllBytes(path)) || tex.width!=tex.height ||
                                (created && created.width!=tex.width)) throw new InvalidDataException("Invalid cubemap face: "+path);
                            if (!created) created=new Cubemap(tex.width,UnityEngine.Experimental.Rendering.GraphicsFormat.R8G8B8A8_SRGB,
                                UnityEngine.Experimental.Rendering.TextureCreationFlags.MipChain)
                                {name=stem,wrapMode=TextureWrapMode.Clamp,filterMode=FilterMode.Trilinear};
                            int w=tex.width, h=tex.height;
                            var src=tex.GetPixels32();
                            var dst=new Color32[src.Length];
                            for (int y=0;y<h;y++) Array.Copy(src,(h-1-y)*w,dst,y*w,w);
                            created.SetPixelData(dst,0,(CubemapFace)i);
                        }
                        finally { Object.DestroyImmediate(tex); }
                    }
                    created.Apply(true,false);
                }
                ring=AssetDatabase.LoadAssetAtPath<Cubemap>(asset);
                if (ring) { EditorUtility.CopySerialized(created,ring); EditorUtility.SetDirty(ring); }
                else { AssetDatabase.CreateAsset(created,asset); ring=created; }
                return ring;
            }
            finally { if (created && !AssetDatabase.Contains(created)) Object.DestroyImmediate(created); }
        }

        // Non-benchmark costumes resolve just their declared dependencies. Stream the
        // catalog once per import batch; never index the entire extracted directory.
        static Dictionary<string,string> catalog;
        void DiscoverDependencies()
        {
            if (pendingDependencies.Count==0) return;
            if (catalog==null)
            {
                const string index=@"D:\SCSPDownloader\SCSPDownloader\official-current-index.json";
                using var file=File.OpenText(index);
                using var reader=new JsonTextReader(file);
                var entries=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
                while (reader.Read() && !(reader.TokenType==JsonToken.PropertyName && (string)reader.Value=="entries")) {}
                if (!reader.Read() || reader.TokenType!=JsonToken.StartArray) throw new InvalidDataException(index);
                while (reader.Read() && reader.TokenType==JsonToken.StartObject)
                {
                    var row=JObject.Load(reader);
                    string path=(string)row["name"], bundle=(string)row["file"];
                    if (path!=null && bundle!=null && Regex.IsMatch(path,@"\.(png|tga|psd|jpg|dds)$",RegexOptions.IgnoreCase))
                        entries[path]=bundle;
                }
                catalog=entries;
            }
            foreach (string path in pendingDependencies)
            {
                if (!catalog.TryGetValue(path,out var bundle)) continue;
                string dmmRoot=System.Environment.GetEnvironmentVariable("SCSP_DMM_DIR") ?? "";
            string file=string.IsNullOrEmpty(dmmRoot) ? "" : Path.Combine(dmmRoot,bundle.Substring(0,2),bundle);
                if (!File.Exists(file)) file=Path.Combine(@"D:\SCSPDownloader\SCSPDownloader\.scsp-cache",bundle);
                if (File.Exists(file)) cabPaths[BundleCab(file)]=path;
            }
            pendingDependencies.Clear();
        }
        internal static string BundleCab(string file)
        {
            using var reader=new BinaryReader(File.OpenRead(file));
            byte[] prefix=reader.ReadBytes(64);
            int start=Encoding.ASCII.GetString(prefix).IndexOf("UnityFS\0",StringComparison.Ordinal);
            if (start<0) throw new InvalidDataException("Missing UnityFS header: "+file);
            var stream=reader.BaseStream;
            stream.Position=start+11;
            void SkipString() { while (reader.ReadByte()!=0) {} }
            SkipString(); SkipString(); stream.Position+=8;
            int Big32() => (reader.ReadByte()<<24)|(reader.ReadByte()<<16)|(reader.ReadByte()<<8)|reader.ReadByte();
            int packed=Big32(),length=Big32(),flags=Big32();
            if (length<=0 || length>16*1024*1024 || packed<=0 || packed>stream.Length)
                throw new InvalidDataException("Invalid block directory: "+file);
            stream.Position=(flags&128)!=0 ? stream.Length-packed : start+((stream.Position-start+15)/16)*16;
            byte[] input=reader.ReadBytes(packed), data;
            switch (flags&63)
            {
                case 0: data=input; break;
                case 2: case 3:
                    data=new byte[length];
                    int i=0,o=0;
                    int Run(int n)
                    {
                        if (n==15) { int v; do { v=input[i++]; n=checked(n+v); } while(v==255); }
                        return n;
                    }
                    while (i<input.Length)
                    {
                        int token=input[i++],literals=Run(token>>4);
                        Buffer.BlockCopy(input,i,data,o,literals); i+=literals; o+=literals;
                        if (i==input.Length) break;
                        int offset=input[i++]|(input[i++]<<8), count=4+Run(token&15);
                        if (offset==0 || offset>o || count>length-o) throw new InvalidDataException("Invalid LZ4 directory: "+file);
                        for (int n=0;n<count;n++,o++) data[o]=data[o-offset];
                    }
                    if (o!=length) throw new InvalidDataException("Truncated LZ4 directory: "+file);
                    break;
                default: throw new InvalidDataException("Unsupported UnityFS directory codec: "+file);
            }
            var match=Regex.Match(Encoding.ASCII.GetString(data),@"CAB-[a-fA-F0-9]{32}");
            if (!match.Success) throw new InvalidDataException("No CAB identifier: "+file);
            return match.Value;
        }

        // Imported FBX files contain meshes and transforms only. The optional cloth
        // package owns its serialized component types; render-only projects do not need it.
        static void RestoreCloth(GameObject module,JArray objects,Dictionary<long,JToken> names)
        {
            var available=TypeCache.GetTypesDerivedFrom<MonoBehaviour>().Where(t=>t.Namespace=="MagicaCloth2" && !t.IsAbstract)
                .ToDictionary(t=>t.FullName,t=>t);
            if (available.Count==0) return;
            var scripts=JObject.Parse(File.ReadAllText(Path.Combine(ByPath,"remote_monoscript.bundle.json")))["objects"]
                .Where(o=>(string)o["type"]=="MonoScript").ToDictionary(o=>(long)o["path_id"],
                    o=>(string)o["data"]["m_Namespace"]+"."+(string)o["data"]["m_ClassName"]);
            var nodes=module.GetComponentsInChildren<Transform>(true).ToLookup(t=>t.name,StringComparer.OrdinalIgnoreCase);
            var resolved=new Dictionary<long,Object>();
            foreach (var item in names)
            {
                var candidates=nodes[(string)item.Value["m_Name"]].ToArray();
                if (candidates.Length==1) resolved[item.Key]=candidates[0].gameObject;
            }
            var transforms=objects.Where(o=>(string)o["type"]=="Transform").ToDictionary(o=>(long)o["path_id"],o=>o["data"]);
            Transform SourceTransform(long id)
            {
                if (id==0) return module.transform;
                if (resolved.TryGetValue(id,out var existing)) return (Transform)existing;
                var d=transforms[id]; long go=(long)d["m_GameObject"]["m_PathID"];
                if (!resolved.TryGetValue(go,out var obj))
                {
                    string name=(string)names[go]["m_Name"];
                    var t=new GameObject(name).transform;
                    t.SetParent(SourceTransform((long)d["m_Father"]["m_PathID"]),false);
                    Vector3 V(JToken v) => new Vector3((float)v["x"],(float)v["y"],(float)v["z"]);
                    t.localPosition=V(d["m_LocalPosition"]); t.localScale=V(d["m_LocalScale"]);
                    var q=d["m_LocalRotation"];
                    t.localRotation=new Quaternion((float)q["x"],(float)q["y"],(float)q["z"],(float)q["w"]);
                    obj=resolved[go]=t.gameObject;
                }
                return (Transform)(resolved[id]=((GameObject)obj).transform);
            }
            foreach (var id in transforms.Keys) SourceTransform(id);
            var restored=new List<(MonoBehaviour component,JObject source)>();
            foreach (var o in objects)
            {
                string kind=(string)o["type"]; var d=(JObject)o["data"];
                if (kind=="GameObject" || kind=="Transform" || d["m_GameObject"]==null) continue;
                if (!resolved.TryGetValue((long)d["m_GameObject"]["m_PathID"],out var owner)) continue;
                var go=(GameObject)owner; Component component=null;
                if (kind=="MonoBehaviour")
                {
                    if (!scripts.TryGetValue((long)d["m_Script"]["m_PathID"],out var type) ||
                        !available.TryGetValue(type,out var concrete)) continue;
                    var behaviour=(MonoBehaviour)go.AddComponent(concrete);
                    behaviour.enabled=false;
                    restored.Add((behaviour,d)); component=behaviour;
                }
                else if (kind=="SkinnedMeshRenderer") component=go.GetComponent<SkinnedMeshRenderer>();
                else if (kind=="MeshRenderer") component=go.GetComponent<MeshRenderer>();
                if (component) resolved[(long)o["path_id"]]=component;
            }
            foreach (var (component,source) in restored)
            {
                var data=(JObject)source.DeepClone();
                data.Remove("m_Script"); data.Remove("m_GameObject"); data.Remove("m_Name"); data.Remove("m_Enabled");
                if (data["serializeData2"] is JObject secondary)
                {
                    // Imported topology needs fresh native build data from the plugin.
                    secondary.Remove("preBuildData"); secondary.Remove("initData");
                }
                var refs=new List<(string path,long id)>();
                void StripPointers(JToken node,string path)
                {
                    if (node is JObject pointer && pointer["m_PathID"]!=null && pointer["m_FileID"]!=null)
                    {
                        if ((int)pointer["m_FileID"]==0) refs.Add((path,(long)pointer["m_PathID"]));
                        node.Replace(JValue.CreateNull());
                    }
                    else if (node is JObject obj)
                        foreach (var p in obj.Properties().ToArray()) StripPointers(p.Value,path.Length==0?p.Name:path+"."+p.Name);
                    else if (node is JArray array)
                        for (int i=0;i<array.Count;i++) StripPointers(array[i],path+".Array.data["+i+"]");
                }
                StripPointers(data,"");
                EditorJsonUtility.FromJsonOverwrite(data.ToString(Formatting.None),component);
                var serialized=new SerializedObject(component);
                foreach (var (path,id) in refs)
                {
                    var property=serialized.FindProperty(path);
                    if (property!=null && property.propertyType==SerializedPropertyType.ObjectReference &&
                        resolved.TryGetValue(id,out var target)) property.objectReferenceValue=target;
                }
                serialized.ApplyModifiedPropertiesWithoutUndo();
                component.enabled=(bool)source["m_Enabled"];
            }
        }
        internal void BindOffice(GameObject office,string sourceFolder)
        {
            foreach (string path in InactiveOfficeBranches)
            {
                var branch=office.transform.Find(path) ?? office.transform.Find("DioramaBackground_0001_0101/"+path);
                if (!branch)
                {
                    // Some FBX importers retain an extra model container above the source root.
                    var sourceRoot=office.GetComponentsInChildren<Transform>(true).FirstOrDefault(t=>
                        t!=office.transform && t.name.Equals("DioramaBackground_0001_0101",StringComparison.OrdinalIgnoreCase) && t.Find(path));
                    if (sourceRoot) branch=sourceRoot.Find(path);
                }
                if (!branch) throw new InvalidDataException("Missing office scene branch "+path);
                branch.gameObject.SetActive(false);
            }
            // Hide the diorama placement walkable-area grid (MoveRange / DioramaGround) in viewing/photo mode.
            foreach (var t in office.GetComponentsInChildren<Transform>(true))
                if (t.name.Equals("MoveRange",StringComparison.OrdinalIgnoreCase))
                    t.gameObject.SetActive(false);
            foreach (var r in office.GetComponentsInChildren<MeshRenderer>(true))
            {
                var slots=r.sharedMaterials;
                for (int i=0;i<slots.Length;i++)
                {
                    if (!slots[i]) throw new InvalidDataException(r.name+" missing office material identity.");
                    string name=slots[i].name;
                    if (!materials.TryGetValue("office/"+name,out var mat))
                    {
                        if (!OfficeSlots.TryGetValue(name,out var path)) throw new InvalidDataException("Unknown office material "+name);
                        JObject j=null;
                        if (path.EndsWith(".json"))
                        {
                            j=JObject.Parse(File.ReadAllText(Path.Combine(ByPath,path)));
                            string reference=(string)j["textures"]["_MainTex"] ?? (string)j["textures"]["_BaseMap"];
                            path=Resolve(reference);
                        }
                        var tex=path.Contains("/") ? TextureFrom(path) : ImportTexture(Path.Combine(sourceFolder,path),"Office/"+path);
                        mat=NewMaterial("Universal Render Pipeline/Unlit",name);
                        mat.SetTexture("_BaseMap",tex);
                        var color=(JArray)j?["colors"]?["_Color"];
                        if (color!=null) mat.SetColor("_BaseColor",new Color((float)color[0],(float)color[1],(float)color[2],(float)color[3]));
                        float src=(float?)j?["floats"]?["_BlendSrcFactor"] ?? (float?)j?["floats"]?["_SrcBlend"] ?? 1;
                        float dst=(float?)j?["floats"]?["_BlendDstFactor"] ?? (float?)j?["floats"]?["_DstBlend"] ?? 0;
                        bool isWindowAlpha=name.IndexOf("window",StringComparison.OrdinalIgnoreCase)>=0;
                        bool isShadowDecal=name.EndsWith("obj00",StringComparison.OrdinalIgnoreCase) || path.IndexOf("shadow",StringComparison.OrdinalIgnoreCase)>=0;
                        bool isSkyCloud=name.Equals("M_office_Sky_04_1",StringComparison.OrdinalIgnoreCase) ||
                                        name.Equals("M_office_Sky_08_2",StringComparison.OrdinalIgnoreCase) ||
                                        name.Equals("M_office_Sky_11_02",StringComparison.OrdinalIgnoreCase);
                        string officeShaderCab=j?["shader"]!=null ? Path.GetFileName((string)j["shader"]).ToLowerInvariant() : "";
                        bool isAlphaTest=officeShaderCab=="cab-4a06ea775b70af85e0050c53941ea69c" ||
                                         name.Equals("m_office_living_obj01",StringComparison.OrdinalIgnoreCase) ||
                                         name.Equals("m_office_living_obj04",StringComparison.OrdinalIgnoreCase) ||
                                         name.Equals("ob_10502_asagaopot_01",StringComparison.OrdinalIgnoreCase);
                        if (name.EndsWith("_alpha",StringComparison.OrdinalIgnoreCase) || isWindowAlpha || isShadowDecal || isSkyCloud) { src=5; dst=10; }
                        mat.SetFloat("_Cull",(float?)j?["floats"]?["_Cull"] ?? 2);
                        if (dst!=0 || src!=1)
                        {
                            mat.SetFloat("_Surface",1); mat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                            mat.SetOverrideTag("RenderType","Transparent"); mat.SetFloat("_SrcBlend",src); mat.SetFloat("_DstBlend",dst);
                            mat.SetFloat("_ZWrite",(isWindowAlpha || isShadowDecal || isSkyCloud) ? 0 : ((float?)j?["floats"]?["_ZWrite"] ?? 0)); mat.renderQueue=isSkyCloud ? 2900 : 3000;
                        }
                        else if (isAlphaTest)
                        {
                            mat.SetFloat("_AlphaClip",1f);
                            mat.SetFloat("_Cutoff",(float?)j?["floats"]?["_Cutoff"] ?? 0.5f);
                            mat.EnableKeyword("_ALPHATEST_ON");
                            mat.SetOverrideTag("RenderType","TransparentCutout");
                            mat.renderQueue=(int)RenderQueue.AlphaTest;
                        }
                        if ((int?)j?["renderQueue"]>=0 && !isWindowAlpha && !isShadowDecal && !isSkyCloud) mat.renderQueue=(int)j["renderQueue"];
                        mat=Persist(mat,Out+"/OfficeMaterials/"+name+".mat");
                        materials["office/"+name]=mat;
                    }
                    slots[i]=mat;
                }
                r.sharedMaterials=slots;
            }
        }
    }
    // Handles edits to the pack without waiting for a script/domain reload.
    sealed class PrismCompanionImporter : AssetPostprocessor
    {
        static void OnPostprocessAllAssets(string[] imported,string[] deleted,string[] moved,string[] oldPaths)
        {
            if (imported.Concat(moved).Any(p=>p.EndsWith("/PRISM_FakeShadow_And_DropShadow.shader",StringComparison.Ordinal)))
                EditorApplication.delayCall+=PrismCharacterAssemblerEditor.EnsureCompanions;
        }
    }
}
