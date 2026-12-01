using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;
using Object = UnityEngine.Object;

namespace Prism283.Editor
{
    public static class PrismDramaCatalogExporter
    {
        const string Cache = @"D:\SCSPDownloader\SCSPDownloader\.scsp-cache";
        const string Index = @"D:\SCSPDownloader\SCSPDownloader\official-current-index.json";
        const string ScenePath = "Assets/_PRISM/Generated/Fuyuko18AKZN_Office0010.unity";
        const string Characters = "Assets/_PRISM/Generated/Characters/";
        static readonly string Root = Path.GetFullPath(Application.dataPath + "/../..");
        static readonly string Catalog = Path.Combine(Root, "docs/drama_catalog_v1");
        static readonly string Audit = Path.Combine(Root, "_review_packs/drama_step1_eye_audit");
        static readonly string[] Prefabs = {
            Characters + "m_dress_0021_18pl01_00_m_hair_18_001_00000.prefab",
            Characters + "m_dress_0896_jrsyrd_00_m_hair_20_001_00000_2100400.prefab"
        };
        static readonly int[] Character = {18, 20}, Costume = {718001, 20032};
        static JObject input;
        static string Hex(byte[] bytes) => BitConverter.ToString(bytes).Replace("-", "").ToLowerInvariant();
        static string HashFile(string path)
        {
            using var hash = SHA256.Create();
            using var file = File.OpenRead(path);
            return Hex(hash.ComputeHash(file));
        }
        static void Begin()
        {
            input = JObject.Parse(File.ReadAllText(Path.Combine(Catalog,"official_inputs.json")));
            if ((string)input["sourceIndexDigest"] != HashFile(Index)) throw new IOException("Index changed. Rebuild official_inputs.json.");
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            Directory.CreateDirectory(Audit);
        }
        static void Save(string file, JObject data)
        {
            data["sourceIndexDigest"] = input["sourceIndexDigest"];
            data["inputSnapshot"] = input["snapshot"];
            data["unityVersion"] = Application.unityVersion;
            data["sceneDependency"] = AssetDatabase.GetAssetDependencyHash(ScenePath).ToString();
            data["prefabDependencies"] = JArray.FromObject(Prefabs.Select(p => AssetDatabase.GetAssetDependencyHash(p).ToString()));
            using var hash = SHA256.Create();
            data["snapshot"] = "sha256_" + Hex(hash.ComputeHash(Encoding.UTF8.GetBytes(data.ToString(Formatting.None))));
            File.WriteAllText(Path.Combine(Catalog,file),data.ToString(Formatting.Indented),new UTF8Encoding(false));
        }
        static object Gate(string name, params object[] args)
        {
            var method = typeof(PrismGateC1VerifierEditor).GetMethod(name,BindingFlags.NonPublic | BindingFlags.Static)
                ?? throw new MissingMethodException(name);
            return method.Invoke(null,args);
        }
        static GameObject Spawn(int i)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(Prefabs[i]);
            if (!prefab) throw new IOException(Prefabs[i]);
            // Initialize serialized weights before the ExecuteAlways driver's first OnEnable.
            var holder = new GameObject("Step1 initialization");
            holder.SetActive(false);
            GameObject actor;
            try
            {
                actor = Object.Instantiate(prefab, holder.transform, false);
                foreach (var renderer in actor.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    if (!renderer.sharedMesh) continue;
                    var serialized = new SerializedObject(renderer);
                    var weights = serialized.FindProperty("m_BlendShapeWeights");
                    int count = renderer.sharedMesh.blendShapeCount;
                    if (weights.arraySize >= count) continue;
                    int previous = weights.arraySize;
                    weights.arraySize = count;
                    for (int j = previous; j < count; j++) weights.GetArrayElementAtIndex(j).floatValue = 0;
                    serialized.ApplyModifiedPropertiesWithoutUndo();
                }
                actor.transform.SetParent(null, false);
            }
            finally { Object.DestroyImmediate(holder); }
            actor.transform.SetPositionAndRotation(Vector3.zero,Quaternion.identity);
            return actor;
        }
        static float[] V(Vector3 v) => new[]{v.x,v.y,v.z};
        static float[] Q(Quaternion q) => new[]{q.x,q.y,q.z,q.w};
        static string Relative(Transform t,Transform root) => AnimationUtility.CalculateTransformPath(t,root);
        static JObject Box(Bounds b) => JObject.FromObject(new { min=V(b.min), max=V(b.max) });
        static Transform Eye(Transform[] bones, string side) => bones.Single(t => t.name=="EYE_"+side && t.gameObject.activeInHierarchy);
        static string[] Channels(string key)
        {
            if (key.StartsWith("EyeBrow"))
                return new[]{"eyebrow_L_"+key.Substring(7).ToLowerInvariant(),"eyebrow_R_"+key.Substring(7).ToLowerInvariant()};
            if (key.StartsWith("EyeL") || key.StartsWith("EyeR"))
                return new[]{"eye_"+key[3]+"_"+key.Substring(4).ToLowerInvariant()};
            if (key.StartsWith("Mouth_")) return new[]{key.Substring(6)};
            if (key.StartsWith("Mouth")) return new[]{"mouth_"+(key=="MouthSurprise"?"surp":key.Substring(5).ToLowerInvariant())};
            return Array.Empty<string>();
        }
        static Dictionary<string,float> Preset(string id)
        {
            var weights = new Dictionary<string,float>();
            foreach (var field in ((JObject)input["presets"][id]["raw"]).Properties())
            {
                if (!(field.Value is JObject curve) || !(curve["m_Curve"] is JArray keys) || keys.Count==0) continue;
                foreach(var name in Channels(field.Name)) weights.Add(name,(float)keys.Last["value"]);
            }
            return weights;
        }
        static JObject Rig(GameObject actor,int i)
        {
            var root = actor.transform;
            var bones = actor.GetComponentsInChildren<Transform>(true);
            object Describe(Transform t) => new {path=Relative(t,root),parent=Relative(t.parent,root),
                positionM=V(t.position),localPosition=V(t.localPosition),localRotation=Q(t.localRotation),
                right=V(t.right),up=V(t.up),forward=V(t.forward),active=t.gameObject.activeInHierarchy};
            bool IsChain(Transform t) => new[]{"HAIR_","Skirt_","Necktie_"}.Any(p=>t.name.StartsWith(p,StringComparison.Ordinal));
            var skin = actor.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            var bindings = skin.Where(s=>s.sharedMesh).SelectMany(s=> Enumerable.Range(0,s.sharedMesh.blendShapeCount)
                .Select(n=>s.sharedMesh.GetBlendShapeName(n).Split('.').Last())).Distinct().OrderBy(s=>s).ToArray();
            object DescribeEyeRenderer(string side)
            {
                var smr = skin.Single(s => s.name.Equals("eyesclera_" + side, StringComparison.OrdinalIgnoreCase));
                var mat = smr.sharedMaterial;
                var b = mat.GetVector("_IrisUV");
                var uvs = smr.sharedMesh.uv;
                var irisTex = mat.GetTexture("_IrisTex");
                return new {
                    side, path = Relative(smr.transform, root), material = mat.name,
                    baseIrisUV = new[] { b.x, b.y, b.z, b.w },
                    uvRange = new { uMin = uvs.Min(v => v.x), uMax = uvs.Max(v => v.x), vMin = uvs.Min(v => v.y), vMax = uvs.Max(v => v.y) },
                    irisWrapMode = irisTex ? irisTex.wrapMode.ToString() : "null"
                };
            }
            var eyeLookAtDriver = new {
                mode = "materialIrisUV",
                boneRotationForbidden = true,
                reason = "Rotating EYE_L/EYE_R bones causes Z-clipping notch and dark outer crescent on eyesclera_L/R; PRISM/EyeBall shifts _IrisTex and _HighLightTex via _IrisUV on stationary sclera.",
                renderers = new[] { DescribeEyeRenderer("L"), DescribeEyeRenderer("R") },
                calibration = new { yawDegToDu = 0.00625f, pitchDegToDv = 0.00643f, maxYawDeg = 12f, maxPitchDeg = 7f, maxAbsDu = 0.075f, maxAbsDv = 0.045f, highlightScale = 1.0f, runtimeNote = "Modify cloned Material instance (_IrisUV is in UnityPerMaterial CBUFFER so URP SRP Batcher ignores MaterialPropertyBlock overrides)." }
            };
            return JObject.FromObject(new {character=Character[i],costume=Costume[i],prefab=Prefabs[i],
                rootScale=V(root.lossyScale),eyes=new[]{Describe(Eye(bones,"L")),Describe(Eye(bones,"R"))},
                eyeLookAtDriver,
                colliders=bones.Where(t=>t.name.IndexOf("_Collider",StringComparison.OrdinalIgnoreCase)>=0).Select(Describe),
                secondaryNodes=bones.Where(IsChain).Select(Describe), blendShapeChannels=bindings});
        }
        // Keep a baked vertex set per foot. The ankle pivot is not the shoe sole.
        sealed class Sole : IDisposable
        {
            sealed class Part
            {
                public SkinnedMeshRenderer skin;
                public int[][] ids;
                public Mesh baked=new Mesh();
                public List<Vector3> vertices=new List<Vector3>();
            }
            readonly List<Part> parts=new List<Part>();
            public Sole(GameObject actor)
            {
                foreach(var s in actor.GetComponentsInChildren<SkinnedMeshRenderer>())
                {
                    if(!s.enabled || !s.sharedMesh || !s.bones.Any(b=>b && (b.name=="LeftFoot" || b.name=="RightFoot"))) continue;
                    var sides=s.bones.Select(b=>!b?-1:b.name=="LeftFoot" || b.name.StartsWith("LeftToe")?0:
                        b.name=="RightFoot" || b.name.StartsWith("RightToe")?1:-1).ToArray();
                    var ids=new[]{new List<int>(),new List<int>()};
                    var weights=s.sharedMesh.boneWeights;
                    for(int n=0;n<weights.Length;n++)
                    {
                        int side=sides[weights[n].boneIndex0];
                        if(side>=0 && weights[n].weight0>=0.5f) ids[side].Add(n);
                    }
                    if(ids.Any(v=>v.Count>0)) parts.Add(new Part{skin=s,ids=ids.Select(v=>v.ToArray()).ToArray()});
                }
                if(parts.Count==0) throw new InvalidDataException("No foot-weighted geometry");
            }
            public float[] Height()
            {
                var y=new[]{float.PositiveInfinity,float.PositiveInfinity};
                foreach(var part in parts)
                {
                    part.skin.BakeMesh(part.baked);
                    part.baked.GetVertices(part.vertices);
                    var matrix=part.skin.localToWorldMatrix;
                    for(int i=0;i<2;i++) foreach(int n in part.ids[i])
                        y[i]=Mathf.Min(y[i],matrix.MultiplyPoint3x4(part.vertices[n]).y);
                }
                if(y.Any(float.IsInfinity)) throw new InvalidDataException("Missing bilateral sole samples");
                return y;
            }
            public void Dispose(){foreach(var p in parts) Object.DestroyImmediate(p.baked);}
        }

        static AssetBundle OpenBundle(JToken row)
        {
            string path=Path.Combine(Cache,(string)row["hash"]);
            if(HashFile(path)!=(string)row["sha256"]) throw new IOException("Changed bundle "+path);
            using var file=File.OpenRead(path); var bytes=new byte[64];
            int count=file.Read(bytes,0,bytes.Length);
            int offset=Encoding.ASCII.GetString(bytes,0,count).IndexOf("UnityFS\0",StringComparison.Ordinal);
            if(offset<0) throw new InvalidDataException(path);
            return AssetBundle.LoadFromFile(path,0u,(ulong)offset) ?? throw new IOException(path);
        }
        static float Planar(Vector3 p) => Mathf.Sqrt(p.x*p.x+p.z*p.z);
        static readonly string[] CheckBones={"Hips","Spine","Neck","LeftArm","RightArm","LeftForeArm","RightForeArm",
            "LeftHand","RightHand","LeftUpLeg","RightUpLeg","LeftLeg","RightLeg","LeftFoot","RightFoot"};
        static JObject Measure(AnimationClip clip, int rig, string key)
        {
            var actor=Spawn(rig);
            PlayableGraph graph=default; Avatar avatar=null;
            try
            {
                var dress=actor.transform.GetChild(0);
                var animator=dress.GetComponent<Animator>();
                avatar=(Avatar)Gate("BuildPrismHumanoidAvatar",dress.gameObject);
                if(!avatar || !avatar.isHuman || !avatar.isValid) throw new InvalidDataException("Invalid avatar "+rig);
                animator.avatar=avatar; animator.applyRootMotion=true; animator.cullingMode=AnimatorCullingMode.AlwaysAnimate;
                var bones=dress.GetComponentsInChildren<Transform>().ToLookup(t=>t.name);
                var hips=bones["Hips"].Single();
                var points=CheckBones.Select(k=>bones[k].Single()).ToArray();
                var hands=new[]{bones["LeftHand"].Single(),bones["RightHand"].Single()};
                var handPoints=hands.Concat(hands.SelectMany(t=>t.Cast<Transform>().Where(c=>c.name.Contains("Hand")))).ToArray();
                using var sole=new Sole(actor);
                graph=PlayableGraph.Create("Step1 sample "+key);
                graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                var output=AnimationPlayableOutput.Create(graph,"body",animator);
                // Use the original runtime bundle's humanoid muscle stream. Editing importer
                // settings on a cloned runtime clip can rebuild it without the source curves.
                var playable=AnimationClipPlayable.Create(graph,clip);
                playable.SetApplyFootIK(false);
                output.SetSourcePlayable(playable); graph.Play(); graph.Evaluate(0);
                int frames=Mathf.RoundToInt(clip.length*60);
                Vector3 origin=hips.position, previous=origin, animStart=dress.position, animPrev=animStart;
                float initialDressHeading=dress.eulerAngles.y;
                // The imported Hips axes can be pre-rotated. Track the rest-world forward expressed in bone space.
                Vector3 axis=hips.InverseTransformDirection(actor.transform.forward);
                float previousYaw=0,yawSum=0,path=0,animPath=0,reach=0,bodyReach=0;
                float animYaw=0,prevAnimHeading=dress.eulerAngles.y;
                float[] low={float.PositiveInfinity,float.PositiveInfinity},high={float.NegativeInfinity,float.NegativeInfinity};
                var trace=new List<float[]>(); JObject first=null,last=null; float elapsed=0;
                var firstRotations=points.Select(t=>t.localRotation).ToArray();
                float maxPoseChange=0;
                for(int n=0;n<=frames;n++)
                {
                    float time=n==frames?clip.length:n/60f;
                    if(n>0)
                    {
                        // Sample the left limit at a loop seam. Keep the trace timestamp at the boundary.
                        float sample=clip.isLooping && n==frames?time-0.00001f:time;
                        playable.SetTime(elapsed);
                        graph.Evaluate(sample-elapsed);
                    }
                    elapsed=time;
                    for(int j=0;j<points.Length;j++)
                        maxPoseChange=Mathf.Max(maxPoseChange,Quaternion.Angle(points[j].localRotation,firstRotations[j]));
                    var hp=hips.position; var f=hips.TransformDirection(axis);
                    float yaw=Mathf.Atan2(f.x,f.z)*Mathf.Rad2Deg;
                    if(n>0) yawSum+=Mathf.DeltaAngle(previousYaw,yaw);
                    float aYaw=dress.eulerAngles.y; animYaw+=Mathf.DeltaAngle(prevAnimHeading,aYaw); prevAnimHeading=aYaw;
                    path+=Planar(hp-previous); animPath+=Planar(dress.position-animPrev);
                    previous=hp; previousYaw=yaw; animPrev=dress.position;
                    Vector3 pelvisAxis=new Vector3(hp.x,0,hp.z);
                    float frameReach=handPoints.Max(t=>Planar(t.position-pelvisAxis));
                    float rootReach=handPoints.Max(t=>Planar(t.position-dress.position));
                    reach=Mathf.Max(reach,rootReach); bodyReach=Mathf.Max(bodyReach,frameReach);
                    var heights=sole.Height();
                    for(int j=0;j<2;j++){low[j]=Mathf.Min(low[j],heights[j]); high[j]=Mathf.Max(high[j],heights[j]);}
                    trace.Add(new[]{time,hp.x,hp.z,yawSum,dress.position.x,dress.position.z,animYaw,rootReach,frameReach,heights[0],heights[1]});
                    if(n==0 || n==frames)
                    {
                        var pose=JObject.FromObject(new {hips=V(hp),relativeHipsY=hp.y-dress.position.y,
                            localRotations=points.Select(t=>Q(t.localRotation)),footPositions=points.Skip(points.Length-2).Select(t=>V(t.position))});
                        if(n==0) first=pose; else last=pose;
                    }
                }
                var delta=hips.position-origin;
                if ((key.Contains("walk") || key.Contains("wavehands") || key.Contains("turn")) &&
                    maxPoseChange<0.01f && path<0.0001f && animPath<0.0001f)
                    throw new InvalidDataException($"No sampled movement: {key} / {Character[rig]}. No action catalog can be signed.");
                var ad=dress.position-animStart;
                bool hasAnimator=trace.Any(v=>Planar(new Vector3(v[4]-animStart.x,0,v[5]-animStart.z))>0.025f || Mathf.Abs(v[6])>3f);
                bool hipsTravel=trace.Any(v=>Planar(new Vector3(v[1]-origin.x,0,v[2]-origin.z))>0.20f || Mathf.Abs(v[3])>25f);
                string source=hasAnimator?"animatorRoot":hipsTravel?"hipsCurve":"inPlace";
                string rel="samples/"+Character[rig]+"_"+key+".json.gz";
                string dest=Path.Combine(Catalog,rel); Directory.CreateDirectory(Path.GetDirectoryName(dest));
                using(var file=File.Create(dest))
                using(var gz=new System.IO.Compression.GZipStream(file,System.IO.Compression.CompressionLevel.Optimal))
                using(var writer=new StreamWriter(gz,new UTF8Encoding(false))) writer.Write(JsonConvert.SerializeObject(trace));
                Vector3 sourceDelta=source=="animatorRoot"?ad:source=="hipsCurve"?delta:Vector3.zero;
                float sourceYaw=source=="animatorRoot"?animYaw:source=="hipsCurve"?yawSum:0;
                return JObject.FromObject(new {character=Character[rig],costume=Costume[rig],rootMotion=new{source,
                    dxM=sourceDelta.x,dzM=sourceDelta.z,yawDeg=sourceYaw},
                    animatorRoot=new{first=V(animStart),last=V(dress.position),dxM=ad.x,dzM=ad.z,initialYawDeg=initialDressHeading,yawDeg=animYaw,pathXZ_M=animPath},hips=new{first=V(origin),last=V(hips.position),
                    dxM=delta.x,dzM=delta.z,yawDeg=yawSum,pathXZ_M=path},maxArmReachXZ_M=reach,maxPelvisRelativeReachXZ_M=bodyReach,
                    feetMinY_M=low,feetMaxOfLowestY_M=high,entryPose=first,exitPose=last,trace=rel,traceSha256=HashFile(dest)});
            }
            finally{if(graph.IsValid()) graph.Destroy(); if(avatar) Object.DestroyImmediate(avatar); Object.DestroyImmediate(actor);}
        }
        static float PoseGap(JToken from,JToken to)
        {
            Quaternion Rot(JToken a)=>new Quaternion((float)a[0],(float)a[1],(float)a[2],(float)a[3]);
            return from["localRotations"].Zip(to["localRotations"],(a,b)=>Quaternion.Angle(Rot(a),Rot(b))).Max();
        }
        public static void BatchActions()
        {
            Begin();
            var clips=new JObject(); var packs=new JArray();
            foreach(var p in ((JObject)input["clips"]).Properties())
            {
                var bundle=OpenBundle(p.Value);
                try
                {
                    var clip=bundle.LoadAllAssets<AnimationClip>().Single(c=>c.name.Equals(p.Name,StringComparison.OrdinalIgnoreCase));
                    var rigs=new JArray();
                    for(int i=0;i<2;i++) rigs.Add(Measure(clip,i,p.Name));
                    clips[p.Name]=JObject.FromObject(new {hash=(string)p.Value["hash"],name=(string)p.Value["name"],
                        lengthSec=clip.length, durationFrames60=Mathf.RoundToInt(clip.length*60),isLooping=clip.isLooping,
                        isHuman=clip.isHumanMotion,sourceSampleRate=clip.frameRate,rigMeasurements=rigs});
                }
                finally{bundle.Unload(true);}
            }
            foreach(var p in ((JObject)input["chainParts"]).Properties())
            {
                var parts=p.Value.Values<string>().Select(s=>p.Name+"_"+s).ToArray();
                for(int i=0;i<2;i++)
                {
                    var waits=clips.Properties().Where(v=>v.Name.Contains("wait")).Select(v=>v.Name);
                    JToken Pose(string clip,string endpoint)=>clips[clip]["rigMeasurements"][i][endpoint];
                    var wait=waits.OrderBy(k=>PoseGap(Pose(parts[2],"exitPose"),Pose(k,"entryPose"))).First();
                    var pair=new[]{(parts[0],parts[1]),(parts[1],parts[1]),(parts[1],parts[2]),(parts[2],wait)};
                    var edges=new JArray();
                    foreach(var (a,b) in pair)
                    {
                        var x=Pose(a,"exitPose"); var y=Pose(b,"entryPose");
                        float gap=PoseGap(x,y),dy=Mathf.Abs((float)x["relativeHipsY"]-(float)y["relativeHipsY"]);
                        edges.Add(JObject.FromObject(new {from=a,to=b,maxBoneAngleDeg=gap,hipsHeightDeltaM=dy,
                            endpointCompatible=gap<=15f && dy<=0.06f && (a!=b || (bool)clips[a]["isLooping"])}));
                    }
                    packs.Add(JObject.FromObject(new {key=p.Name,character=Character[i],segments=parts,wait,edges,
                        endpointCompatible=edges.All(e=>(bool)e["endpointCompatible"])}));
                }
            }
            foreach(var p in clips.Properties().Where(p=>!packs.Any(k=>k["segments"].Values<string>().Contains(p.Name))))
                packs.Add(JObject.FromObject(new {key=p.Name,segments=new[]{p.Name},kind=(bool)p.Value["isLooping"]?"idle":"oneShot"}));
            Save("actions_v1.catalog.json",new JObject{["clips"]=clips,["actions"]=packs,["endpointBones"]=JArray.FromObject(CheckBones),
                ["traceColumns"]=JArray.FromObject("timeSec hipsX hipsZ hipsYawDeg animatorX animatorZ animatorYawDeg rootArmReachM pelvisArmReachM leftSoleY rightSoleY".Split(' '))});
            Debug.Log("[Drama Step 1] ACTIONS_COMPLETE");
        }
        // Clip each world triangle to the standing height slab, then measure exact XZ clearance
        // to the clipped polygon. A room-wide mesh AABB by itself encloses empty indoor space.
        sealed class Surface
        {
            public string path;
            public Bounds bounds;
            public Vector3[] vertex;
            public int[] tri;
            public MeshCollider collider;
        }
        static List<Vector3> ClipY(List<Vector3> polygon,float y,bool above)
        {
            var result=new List<Vector3>();
            for(int i=0;i<polygon.Count;i++)
            {
                var a=polygon[i]; var b=polygon[(i+1)%polygon.Count];
                bool keepA=above?a.y>=y:a.y<=y, keepB=above?b.y>=y:b.y<=y;
                if(keepA) result.Add(a);
                if(keepA!=keepB) result.Add(Vector3.LerpUnclamped(a,b,(y-a.y)/(b.y-a.y)));
            }
            return result;
        }
        static Vector2 XZ(Vector3 v)=>new Vector2(v.x,v.z);
        static float PolygonDistance(Vector2 p,Vector2[] polygon)
        {
            float best=float.PositiveInfinity; bool inside=false;
            for(int i=0;i<polygon.Length;i++)
            {
                var a=polygon[i]; var b=polygon[(i+1)%polygon.Length]; var ab=b-a;
                var disp=p-a; float f=ab.sqrMagnitude>0?Mathf.Clamp01(Vector2.Dot(disp,ab)/ab.sqrMagnitude):0;
                best=Mathf.Min(best,(disp-f*ab).sqrMagnitude);
                if((a.y>p.y)!=(b.y>p.y) && p.x<a.x+(p.y-a.y)*ab.x/ab.y) inside=!inside;
            }
            return inside?0:Mathf.Sqrt(best);
        }
        sealed class Footprint
        {
            public Vector2[] poly; public float x0,x1,z0,z1; public string owner;
            public bool Within(Vector2 p,float d)=>p.x>=x0-d && p.x<=x1+d && p.y>=z0-d && p.y<=z1+d;
        }
        sealed class Mark
        {
            public Vector3 p; public float clearance; public string nearest;
        }
        public static void BatchScene()
        {
            Begin();
            var office=GameObject.Find("dioramabackground_0001_0101");
            if(!office) throw new InvalidDataException("Office root missing");
            var all=new JArray(); var surfaces=new List<Surface>(); var groups=new Dictionary<string,Bounds>();
            foreach(var r in office.GetComponentsInChildren<MeshRenderer>(true).OrderBy(r=>Relative(r.transform,office.transform)))
            {
                var mf=r.GetComponent<MeshFilter>();
                if(!mf || !mf.sharedMesh) throw new InvalidDataException("Missing mesh "+r.name);
                var mesh=mf.sharedMesh; var path=Relative(r.transform,office.transform);
                var active=r.enabled && r.gameObject.activeInHierarchy;
                // Renderer.bounds of an inactive branch can be empty. Transform local bounds explicitly.
                var local=mesh.bounds;
                var b=new Bounds(r.transform.TransformPoint(local.center),Vector3.zero);
                foreach(int x in new[]{-1,1}) foreach(int y in new[]{-1,1}) foreach(int z in new[]{-1,1})
                    b.Encapsulate(r.transform.TransformPoint(local.center+Vector3.Scale(local.extents,new Vector3(x,y,z))));
                all.Add(new JObject{["path"]=path,["mesh"]=mesh.name,["active"]=active,["bounds"]=Box(active?r.bounds:b)});
                if(!active) continue;
                for(var t=r.transform;t!=office.transform;t=t.parent)
                {
                    string group=Relative(t,office.transform);
                    if(groups.TryGetValue(group,out var old)){old.Encapsulate(r.bounds);groups[group]=old;}
                    else groups[group]=r.bounds;
                }
                var col=r.gameObject.AddComponent<MeshCollider>(); col.sharedMesh=mesh;
                surfaces.Add(new Surface{path=path,bounds=r.bounds,vertex=mesh.vertices.Select(r.transform.TransformPoint).ToArray(),
                    tri=mesh.triangles,collider=col});
            }
            var floor=surfaces.Single(s=>s.path.EndsWith("/Office_Living 1/floor",StringComparison.Ordinal));
            var rows=new JObject(); foreach(var g in groups) rows[g.Key]=Box(g.Value);
            var scene=new JObject{["id"]=office.name,["floor"]=new JObject{["key"]="Office_Living_floor",["path"]=floor.path,["bounds"]=Box(floor.bounds)},
                ["renderers"]=all,["activeGroupBounds"]=rows,["anchors"]=new JArray(),["cameras"]=new JArray()};
            Save("scene_office_0001_0101.catalog.json",(JObject)scene.DeepClone());
            Physics.SyncTransforms();
            bool backfaces=Physics.queriesHitBackfaces;
            Physics.queriesHitBackfaces=true;
            try
            {
                var fc=floor.bounds.center;
                var top=new Ray(new Vector3(fc.x,floor.bounds.max.y+0.30f,fc.z),Vector3.down);
                if(!floor.collider.Raycast(top,out var hit,2f)) throw new InvalidDataException("Living floor center unsupported");
                float ground=hit.point.y;
                var footprints=new List<Footprint>();
                foreach(var s in surfaces.Where(s=>s!=floor && s.bounds.max.y>=ground+0.035f && s.bounds.min.y<=ground+1.85f))
                    for(int i=0;i<s.tri.Length;i+=3)
                    {
                        var polygon=new List<Vector3>{s.vertex[s.tri[i]],s.vertex[s.tri[i+1]],s.vertex[s.tri[i+2]]};
                        var slab=ClipY(ClipY(polygon,ground+0.035f,true),ground+1.85f,false);
                        if(slab.Count<2) continue;
                        var pt=slab.Select(XZ).ToArray();
                        footprints.Add(new Footprint{owner=s.path,poly=pt,x0=pt.Min(v=>v.x),x1=pt.Max(v=>v.x),
                            z0=pt.Min(v=>v.y),z1=pt.Max(v=>v.y)});
                    }
                bool Supports(Vector3 p)
                {
                    for(int j=0;j<9;j++)
                    {
                        float a=j*Mathf.PI/4; var offset=j==8?Vector3.zero:new Vector3(Mathf.Cos(a),0,Mathf.Sin(a))*0.34f;
                        if(!floor.collider.Raycast(new Ray(p+offset+Vector3.up*.15f,Vector3.down),out var h,.23f) ||
                            Mathf.Abs(h.point.y-ground)>.025f) return false;
                    }
                    return true;
                }
                var marks=new List<Mark>();
                for(float x=floor.bounds.min.x+.34f;x<floor.bounds.max.x-.34f;x+=.16f)
                for(float z=floor.bounds.min.z+.34f;z<floor.bounds.max.z-.34f;z+=.16f)
                {
                    var p=new Vector3(x,ground,z);
                    if(!Supports(p)) continue;
                    var v=XZ(p);float d=float.PositiveInfinity;string owner="";
                    foreach(var f in footprints)
                    {
                        if(!f.Within(v,d)) continue;
                        float gap=PolygonDistance(v,f.poly);
                        if(gap<d){d=gap;owner=f.owner;}
                        if(d<.36f) break;
                    }
                    if(d>=.36f && !float.IsInfinity(d)) marks.Add(new Mark{p=p,clearance=d,nearest=owner});
                }
                var sorted=marks.OrderByDescending(m=>m.clearance).ToArray();
                var cam=Camera.main; cam.aspect=16f/9; cam.fieldOfView=39f;
                bool Visible(Vector3 from,Vector3 point)
                {
                    var vec=point-from; var ray=new Ray(from,vec.normalized);
                    return surfaces.All(s=>!s.bounds.IntersectRay(ray) || !s.collider.Raycast(ray,out _,vec.magnitude));
                }
                foreach(var a in sorted)
                foreach(var b in sorted.Where(m=>(m.p-a.p).magnitude>=1.3f && (m.p-a.p).magnitude<=1.8f))
                {
                    var mid=(a.p+b.p)*.5f;
                    var side=Vector3.Cross(Vector3.up,(b.p-a.p).normalized);
                    foreach(var normal in new[]{side,-side})
                    foreach(var distance in new[]{1.95f,2.25f,2.55f})
                    {
                        var pos=mid+normal*distance+Vector3.up*1.43f;
                        var target=mid+Vector3.up*1.15f;
                        if(!floor.bounds.Contains(new Vector3(pos.x,floor.bounds.center.y,pos.z))) continue;
                        cam.transform.position=pos;cam.transform.LookAt(target);
                        var targets=new[]{a,b}.SelectMany(m=>new[]{m.p+Vector3.up*.88f,m.p+Vector3.up*1.63f,
                            m.p+Vector3.up*1.44f+cam.transform.right*.10f,m.p+Vector3.up*1.44f-cam.transform.right*.10f}).ToArray();
                        bool safe=targets.All(v=>{var uv=cam.WorldToViewportPoint(v);return uv.z>0 && uv.x>.05f &&
                            uv.x<.95f && uv.y>.04f && uv.y<.96f && Visible(pos,v);});
                        if(!safe) continue;
                        int index=0;
                        foreach(var mark in new[]{a,b})
                        {
                            var other=index==0?b:a;
                            ((JArray)scene["anchors"]).Add(JObject.FromObject(new {key=index++==0?"greet_mark":"listener_mark",
                                feet=V(mark.p),facing=V((other.p-mark.p).normalized),minObstacleClearanceM=mark.clearance,
                                nearest=mark.nearest,standRadiusM=.34f,waveEnvelopeRadiusM=.70f,
                                allowsWaveEnvelope=mark.clearance>=.75f && Vector3.Distance(a.p,b.p)>=1.45f}));
                        }
                        ((JArray)scene["cameras"]).Add(JObject.FromObject(new {key="living_two_shot",position=V(pos),aim=V(target),
                            fovY=cam.fieldOfView,aspect=cam.aspect,clearRays=targets.Select(V),propsHidden=Array.Empty<string>()}));
                        // Also certify iconic window-backdrop front camera (Office_pdesk visually hidden; physical collision stays active)
                        var winPos=new Vector3(0.56f,ground+1.16f,2.72f);
                        var winAim=new Vector3(0.56f,ground+0.94f,0.20f);
                        cam.transform.position=winPos; cam.transform.LookAt(winAim); cam.fieldOfView=43f;
                        bool VisibleWithout(Vector3 from,Vector3 point,string skipGroup)
                        {
                            var vec=point-from; var ray=new Ray(from,vec.normalized);
                            return surfaces.All(s=>s.path.Contains(skipGroup) || !s.bounds.IntersectRay(ray) || !s.collider.Raycast(ray,out _,vec.magnitude));
                        }
                        var winTargets=new[]{a,b}.SelectMany(m=>new[]{m.p+Vector3.up*.88f,m.p+Vector3.up*1.63f,
                            m.p+Vector3.up*1.44f+cam.transform.right*.10f,m.p+Vector3.up*1.44f-cam.transform.right*.10f}).ToArray();
                        bool winSafe=winTargets.All(v=>{var uv=cam.WorldToViewportPoint(v);return uv.z>0 && uv.x>.03f &&
                            uv.x<.97f && uv.y>.03f && uv.y<.97f && VisibleWithout(winPos,v,"/Office_pdesk/");});
                        if(winSafe)
                            ((JArray)scene["cameras"]).Add(JObject.FromObject(new {key="living_window_front",position=V(winPos),aim=V(winAim),
                                fovY=cam.fieldOfView,aspect=cam.aspect,clearRays=winTargets.Select(V),propsHidden=new[]{"Office_pdesk"}}));
                        scene["toggleableProps"]=JArray.FromObject(new[]{"Office_pdesk"});
                        scene["scenePoints"]=JArray.FromObject(new[]{
                            new {key="window_center", position=new[]{0.35f, ground+1.55f, -3.05f}},
                            new {key="sofa_center",   position=new[]{0.10f, ground+0.90f, -1.60f}},
                            new {key="fridge_side",   position=new[]{-1.80f, ground+1.35f, -1.80f}},
                            new {key="room_center",   position=new[]{0.56f, ground+1.30f,  0.45f}},
                            new {key="camera_front",  position=V(winPos)}
                        });
                        scene["lightingPresets"]=JObject.FromObject(new {
                            morning=new[]{"office_day"}, day=new[]{"office_day"},
                            dusk=new[]{"office_evening"}, night=new[]{"office_night_on","office_night_off"}
                        });
                        Save("scene_office_0001_0101.catalog.json",scene);
                        Debug.Log("[Drama Step 1] SCENE_COMPLETE");return;
                    }
                }
                throw new InvalidDataException("No mutually visible safe pair; raw bounds exported.");
            }
            finally{Physics.queriesHitBackfaces=backfaces;foreach(var s in surfaces) Object.DestroyImmediate(s.collider);}
        }

        public static void BatchAll()
        {
            BatchEyeAndRig();
            BatchActions();
            BatchScene();
        }
        public static void BatchEyeAndRig()
        {
            Begin();
            var bench=Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            var cam=Camera.main;
            if (!bench || !cam) throw new InvalidOperationException("Missing benchmark actor or camera");
            var anchor=bench.transform.position;
            var facing=bench.transform.rotation;
            bench.gameObject.SetActive(false);
            var rigs=new JArray();
            for (int i=0;i<2;i++)
            {
                var actor=Spawn(i);
                try
                {
                    var driver=actor.GetComponent<PrismExpressionAndMouthDriver>();
                    driver.RefreshParts();
                    Gate("SyncConstraintsAndSkin",actor);
                    rigs.Add(Rig(actor,i));
                    actor.transform.SetPositionAndRotation(anchor,facing);
                    var bones=actor.GetComponentsInChildren<Transform>(true);
                    var eyes=new[]{Eye(bones,"L"),Eye(bones,"R")};
                    var eyeSmrs=new[]{
                        actor.GetComponentsInChildren<SkinnedMeshRenderer>(true).Single(s=>s.name.Equals("eyesclera_L",StringComparison.OrdinalIgnoreCase)),
                        actor.GetComponentsInChildren<SkinnedMeshRenderer>(true).Single(s=>s.name.Equals("eyesclera_R",StringComparison.OrdinalIgnoreCase))
                    };
                    var origEyeMats=eyeSmrs.Select(s=>s.sharedMaterial).ToArray();
                    var instEyeMats=origEyeMats.Select(m=>new Material(m)).ToArray();
                    for(int j=0;j<2;j++) eyeSmrs[j].sharedMaterial=instEyeMats[j];
                    var baseIris=origEyeMats.Select(m=>m.GetVector("_IrisUV")).ToArray();
                    try
                    {
                        Gate("SyncConstraintsAndSkin",actor);
                        Vector3 center=(eyes[0].position+eyes[1].position)*0.5f;
                        Gate("AimCamera",cam,center+actor.transform.forward*0.64f,center,26f);
                        var shots=new (string key, string preset, float yawDeg, float pitchDeg)[]{
                            ("Preset_Reset_00",       "Preset_Reset_00",       0f,   0f),
                            ("Preset_LittleSmile_25", "Preset_LittleSmile_25", 0f,   0f),
                            ("Preset_Smile_00",       "Preset_Smile_00",       0f,   0f),
                            ("LookAt_plus10",         "Preset_Reset_00",      10f,   0f),
                            ("LookAt_minus10",        "Preset_Reset_00",     -10f,   0f),
                            ("LookAt_up6",            "Preset_Reset_00",       0f,  -6f),
                            ("LookAt_down6",          "Preset_Reset_00",       0f,   6f),
                        };
                        foreach(var shot in shots)
                        {
                            driver.SetWink(0,0);
                            driver.SetVowels(0,0,0,0,0);
                            driver.SetExpression(Preset(shot.preset),true);
                            Gate("PumpDriver",driver,6);
                            Gate("SyncConstraintsAndSkin",actor);
                            float du=Mathf.Clamp( 0.00625f*shot.yawDeg,-0.075f,0.075f);
                            float dv=Mathf.Clamp( 0.00643f*shot.pitchDeg,-0.045f,0.045f);
                            var delta=new Vector4(du,dv,du,dv);
                            for(int j=0;j<2;j++) instEyeMats[j].SetVector("_IrisUV",baseIris[j]+delta);
                            Gate("CaptureToDir",cam,960,800,Audit,Character[i]+"_"+shot.key+".png");
                        }
                    }
                    finally
                    {
                        for(int j=0;j<2;j++){ eyeSmrs[j].sharedMaterial=origEyeMats[j]; Object.DestroyImmediate(instEyeMats[j]); }
                    }
                }
                finally { Object.DestroyImmediate(actor); }
            }
            var presets=(JObject)input["presets"].DeepClone();
            foreach(var p in presets.Properties()) p.Value["terminalDriverWeights"]=JObject.FromObject(Preset(p.Name));
            var keys=presets.Properties().SelectMany(p=>((JObject)p.Value["raw"]).Properties()).Select(p=>p.Name).Distinct();
            var mapping=new JObject();
            foreach(string k in keys.Where(k=>Channels(k).Length>0)) mapping[k]=JArray.FromObject(Channels(k));
            Save("face_and_rig_v1.catalog.json",new JObject {["rigs"]=rigs,["faceacts"]=input["faceacts"],
                ["faceactSource"]=input["faceactSource"],["presets"]=presets,["driverChannelMap"]=mapping,
                ["faceactTargets"]=JObject.FromObject(new {neckVertical="neck pitch",neckHorizontal="neck yaw",neckRoll="neck roll",
                    eyeClose=new[]{"eye_L_close","eye_R_close"},eyeCloseSmile=new[]{"eye_L_smile","eye_R_smile"},
                    eyeLookAt="_IrisUV on cloned eye Material instance (eyesclera_L/R; EYE_L/R bones remain at rest; SRP Batcher ignores MPB on UnityPerMaterial)",
                    faceAnim="referenced preset",LipSyncRate="speech gain metadata"})});
            Debug.Log("[Drama Step 1] EYE_RIG_COMPLETE");
        }

        public static void BatchStep2CameraPreview()
        {
            Begin();
            string outDir = Path.Combine(Root, "_review_packs/drama_step2_audit");
            Directory.CreateDirectory(outDir);
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            if (bench) bench.gameObject.SetActive(false);
            var cam = Camera.main;
            var office = GameObject.Find("DioramaBackground_0001_0101");
            if (!cam || !office) throw new InvalidOperationException("Missing main camera or DioramaBackground_0001_0101");

            var sceneDoc = JObject.Parse(File.ReadAllText(Path.Combine(Catalog, "scene_office_0001_0101.catalog.json")));
            float ground = (float)sceneDoc["floor"]["bounds"]["max"][1];
            JToken CamCfg(string key) => ((JArray)sceneDoc["cameras"]).Single(c => (string)c["key"] == key);
            Vector3 Vec(JToken t) => new Vector3((float)t[0], (float)t[1], (float)t[2]);

            Transform pdesk = office.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Office_pdesk");
            bool pdeskOrig = pdesk && pdesk.gameObject.activeSelf;

            var bundles = new List<AssetBundle>();
            var clips = new Dictionary<string, AnimationClip>();
            AnimationClip LoadClip(string name)
            {
                var b = OpenBundle(input["clips"][name]);
                bundles.Add(b);
                var c = b.LoadAllAssets<AnimationClip>().Single(x => x.name.Equals(name, StringComparison.OrdinalIgnoreCase));
                clips[name] = c;
                return c;
            }

            GameObject fuyuko = null, toru = null;
            var graphs = new List<PlayableGraph>();
            var avatars = new List<Avatar>();
            try
            {
                var clipWaitFu = LoadClip("chara_initial_wait06_lp");
                var clipWaitTo = LoadClip("motion20_wait_a_lp");
                var clipWave = LoadClip("chara_initial_wavehands01_lp");
                var clipWalk = LoadClip("motion91_walkstop");

                fuyuko = Spawn(0);
                toru = Spawn(1);

                (Animator anim, Transform dress, Transform hips, PrismExpressionAndMouthDriver drv) SetupActor(GameObject go)
                {
                    var drv = go.GetComponent<PrismExpressionAndMouthDriver>();
                    drv.RefreshParts();
                    var dress = go.transform.GetChild(0);
                    var anim = dress.GetComponent<Animator>();
                    var av = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                    avatars.Add(av);
                    anim.avatar = av;
                    anim.applyRootMotion = false;
                    anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;
                    var hips = dress.GetComponentsInChildren<Transform>(true).First(t => t.name == "Hips");
                    return (anim, dress, hips, drv);
                }

                var fu = SetupActor(fuyuko);
                var to = SetupActor(toru);

                void PoseActor(GameObject go, (Animator anim, Transform dress, Transform hips, PrismExpressionAndMouthDriver drv) ctx,
                    Vector3 feetPos, float yawDeg, AnimationClip clip, float timeSec, string presetKey)
                {
                    ctx.dress.localPosition = Vector3.zero;
                    ctx.dress.localRotation = Quaternion.identity;
                    go.transform.SetPositionAndRotation(feetPos, Quaternion.Euler(0f, yawDeg, 0f));

                    var g = PlayableGraph.Create("Step2Preview_" + go.name);
                    g.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                    var output = AnimationPlayableOutput.Create(g, "body", ctx.anim);
                    var playable = AnimationClipPlayable.Create(g, clip);
                    playable.SetApplyFootIK(false);
                    output.SetSourcePlayable(playable);
                    g.Play();
                    playable.SetTime(timeSec);
                    g.Evaluate(0f);

                    // Keep actor visually anchored at target feetPos XZ (cancel clip Hips XZ offset cleanly for static pose preview)
                    Vector3 hipsDelta = ctx.hips.position - feetPos;
                    go.transform.position = new Vector3(feetPos.x - hipsDelta.x, feetPos.y, feetPos.z - hipsDelta.z);

                    ctx.drv.SetWink(0f, 0f);
                    ctx.drv.SetVowels(0f, 0f, 0f, 0f, 0f);
                    ctx.drv.SetExpression(Preset(presetKey), true);
                    Gate("PumpDriver", ctx.drv, 6);
                    Gate("SyncConstraintsAndSkin", go);
                    g.Destroy();
                }

                void CaptureShot(string camKey, string fileName)
                {
                    var cfg = CamCfg(camKey);
                    var hidden = ((JArray)cfg["propsHidden"]).Values<string>().ToHashSet();
                    if (pdesk) pdesk.gameObject.SetActive(!hidden.Contains("Office_pdesk"));
                    Gate("AimCamera", cam, Vec(cfg["position"]), Vec(cfg["aim"]), (float)cfg["fovY"]);
                    Gate("CaptureToDir", cam, 1920, 1080, outDir, fileName);
                }

                // Shot 1: sample_standing @ living_window_front (Fuyuko waving at greet_mark, Toru listening at listener_mark)
                PoseActor(fuyuko, fu, new Vector3(-0.318065226f, ground, 0.413979471f), 84.8f, clipWave, 0.45f, "Preset_Smile_00");
                PoseActor(toru,   to, new Vector3( 1.44193459f,  ground, 0.5739795f),  -95.2f, clipWaitTo, 1.00f, "Preset_Reset_00");
                CaptureShot("living_window_front", "unity_shot1_standing_window_front.png");

                // Shot 4: exact same standing pose from original living_two_shot camera (Office_pdesk visible)
                CaptureShot("living_two_shot", "unity_shot4_standing_two_shot_ref.png");

                // Shot 2: sample_walkin START f=0 @ living_window_front (Toru mid-stride entering from west, Fuyuko waiting)
                PoseActor(toru,   to, new Vector3(-0.82f, ground, 0.24f), 76.6f, clipWalk, 27f / 60f, "Preset_Reset_00");
                PoseActor(fuyuko, fu, new Vector3( 1.44193459f, ground, 0.5739795f), -95.2f, clipWaitFu, 0.60f, "Preset_Reset_00");
                CaptureShot("living_window_front", "unity_shot2_walkin_start_window_front.png");

                // Shot 3: sample_walkin ARRIVED f=240 @ living_window_front (Toru arrived at greet_stop, Fuyuko waving & smiling)
                PoseActor(toru,   to, new Vector3( 0.02f, ground, 0.44f), 84.8f, clipWaitTo, 0.80f, "Preset_Smile_00");
                PoseActor(fuyuko, fu, new Vector3( 1.44193459f, ground, 0.5739795f), -95.2f, clipWave, 0.50f, "Preset_Smile_00");
                CaptureShot("living_window_front", "unity_shot3_walkin_arrived_window_front.png");

                Debug.Log("[Drama Step 2] CAMERA_PREVIEW_COMPLETE");
            }
            finally
            {
                if (pdesk) pdesk.gameObject.SetActive(pdeskOrig);
                foreach (var g in graphs) if (g.IsValid()) g.Destroy();
                if (fuyuko) Object.DestroyImmediate(fuyuko);
                if (toru) Object.DestroyImmediate(toru);
                foreach (var av in avatars) if (av) Object.DestroyImmediate(av);
                foreach (var b in bundles) if (b) b.Unload(true);
            }
        }

        // =========================================================================
        // M2 INCREMENTAL MOTION & ADMOT BATCH SAMPLER (isolated; zero changes to BatchActions/Step4!)
        // Supports: manifest-driven incremental append, checkpoint resume, bundle SHA-256 verification,
        // reused Fuyuko_18 rig/Avatar/Sole, family seam error computation, and 123 sitwait admot verification.
        // =========================================================================
        static AssetBundle OpenCacheBundleByHash(string hash, out string sha256)
        {
            string path = Path.Combine(Cache, hash);
            if (!File.Exists(path)) throw new FileNotFoundException("Missing cache file: " + path);
            sha256 = HashFile(path);
            using var file = File.OpenRead(path);
            var bytes = new byte[128];
            int count = file.Read(bytes, 0, bytes.Length);
            int offset = Encoding.ASCII.GetString(bytes, 0, count).IndexOf("UnityFS\0", StringComparison.Ordinal);
            if (offset < 0) throw new InvalidDataException("No UnityFS header in " + path);
            return AssetBundle.LoadFromFile(path, 0u, (ulong)offset)
                ?? throw new IOException("AssetBundle.LoadFromFile failed: " + path);
        }

        public static void BatchExportM2IncrementalCatalog()
        {
            BatchExportIncrementalCatalog(Catalog, "m2", false);
        }

        public static void BatchExportG35IncrementalCatalog()
        {
            BatchExportIncrementalCatalog(Path.Combine(Catalog, "g35_vivid"), "g35", true);
        }

        static void BatchExportIncrementalCatalog(string directory, string prefix, bool requireExactClip)
        {
            string manifestPath = Path.Combine(directory, prefix + "_unity_sample_manifest.json");
            string outPath = Path.Combine(directory, prefix + "_unity_physics_samples.json");
            if (!File.Exists(manifestPath))
                throw new FileNotFoundException("Missing M2 manifest: " + manifestPath);

            var manifest = JObject.Parse(File.ReadAllText(manifestPath, Encoding.UTF8));
            int checkpointEvery = manifest["checkpointInterval"] != null ? (int)manifest["checkpointInterval"] : 30;

            // Load existing checkpoint if present for true incremental resume
            JObject doc;
            if (File.Exists(outPath))
            {
                doc = JObject.Parse(File.ReadAllText(outPath, Encoding.UTF8));
                if (doc["clips"] == null) doc["clips"] = new JObject();
                if (doc["admotSitwait"] == null) doc["admotSitwait"] = new JObject();
                if (doc["familySeams"] == null) doc["familySeams"] = new JObject();
            }
            else
            {
                doc = new JObject
                {
                    ["schemaVersion"] = "m2_unity_samples_1.0",
                    ["unityVersion"] = Application.unityVersion,
                    ["referenceCharaId"] = 18,
                    ["clips"] = new JObject(),
                    ["admotSitwait"] = new JObject(),
                    ["familySeams"] = new JObject(),
                };
            }

            var clipsObj = (JObject)doc["clips"];
            var admotObj = (JObject)doc["admotSitwait"];
            var seamsObj = (JObject)doc["familySeams"];

            void FlushCheckpoint()
            {
                doc["updatedAt"] = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss");
                doc["unityVersion"] = Application.unityVersion;
                File.WriteAllText(outPath, doc.ToString(Formatting.Indented), new UTF8Encoding(false));
            }

            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var bench = Object.FindFirstObjectByType<PrismExpressionAndMouthDriver>();
            if (bench) bench.gameObject.SetActive(false);

            GameObject actor = null;
            Avatar avatar = null;
            Sole sole = null;
            int sampledNow = 0, resumedClips = 0, failedClips = 0;
            int admotOk = 0, admotResumed = 0, admotFail = 0;

            try
            {
                actor = Spawn(0); // Reference actor: Fuyuko_18 (163cm, 18pl01)
                var dress = actor.transform.GetChild(0);
                var animator = dress.GetComponent<Animator>();
                avatar = (Avatar)Gate("BuildPrismHumanoidAvatar", dress.gameObject);
                if (!avatar || !avatar.isHuman || !avatar.isValid)
                    throw new InvalidDataException("Invalid reference Fuyuko Humanoid Avatar");
                animator.avatar = avatar;
                animator.applyRootMotion = true;
                animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;

                var boneLookup = dress.GetComponentsInChildren<Transform>(true).ToLookup(t => t.name);
                var hips = boneLookup["Hips"].First();
                var points = CheckBones.Select(k => boneLookup[k].First()).ToArray();
                var hands = new[] { boneLookup["LeftHand"].First(), boneLookup["RightHand"].First() };
                var handPoints = hands.Concat(hands.SelectMany(t => t.Cast<Transform>().Where(c => c.name.Contains("Hand")))).ToArray();
                sole = new Sole(actor);

                // Record rest bind-pose transforms so every clip starts from an identical clean state
                var allDressBones = dress.GetComponentsInChildren<Transform>(true);
                var restLocPos = allDressBones.Select(t => t.localPosition).ToArray();
                var restLocRot = allDressBones.Select(t => t.localRotation).ToArray();

                void ResetActorPose()
                {
                    actor.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
                    for (int bi = 0; bi < allDressBones.Length; bi++)
                    {
                        allDressBones[bi].localPosition = restLocPos[bi];
                        allDressBones[bi].localRotation = restLocRot[bi];
                    }
                }

                // 1. Incremental batch Humanoid clip physics sampling
                var clipList = (JArray)manifest["clips"];
                int totalTargetClips = clipList.Count;
                for (int idx = 0; idx < totalTargetClips; idx++)
                {
                    var item = (JObject)clipList[idx];
                    string clipName = (string)item["clip"];
                    string hash = (string)item["hash"];
                    string cKey = clipName.ToLowerInvariant();
                    string cachePath = Path.Combine(Cache, hash);

                    if (!File.Exists(cachePath))
                    {
                        clipsObj[cKey] = JObject.FromObject(new { clip = clipName, hash, status = "MISSING_CACHE" });
                        failedClips++;
                        continue;
                    }

                    string fileSha = HashFile(cachePath);
                    var existing = clipsObj[cKey] as JObject;
                    if (existing != null
                        && (string)existing["status"] == "OK"
                        && (string)existing["hash"] == hash
                        && (string)existing["bundleSha256"] == fileSha
                        && existing["entryPose"] != null && existing["exitPose"] != null)
                    {
                        resumedClips++;
                        continue;
                    }

                    AssetBundle bundle = null;
                    PlayableGraph graph = default;
                    try
                    {
                        bundle = OpenCacheBundleByHash(hash, out _);
                        var allClips = bundle.LoadAllAssets<AnimationClip>();
                        var clip = allClips.FirstOrDefault(c => c.name.Equals(clipName, StringComparison.OrdinalIgnoreCase));
                        if (!clip && !requireExactClip) clip = allClips.FirstOrDefault();
                        if (!clip && requireExactClip && allClips.Length == 1)
                        {
                            // The indexed bundle hash identifies the phase, even when
                            // the sole AnimationClip object uses the unqualified name.
                            string stem = clipName.ToLowerInvariant();
                            int separator = stem.LastIndexOf('_');
                            string suffix = separator < 0 ? "" : stem.Substring(separator + 1);
                            string expectedAlias = stem switch
                            {
                                "motion04_wait_a_lp" or "motion13_wait_a_lp" or
                                "motion16_wait_a_lp" or "motion18_wait_a_lp" => "chara_initial_wait06_lp",
                                _ when suffix is "in" or "lp" or "loop" or "out" => stem.Substring(0, separator),
                                _ => null,
                            };
                            if (allClips[0].name.Equals(expectedAlias, StringComparison.OrdinalIgnoreCase))
                                clip = allClips[0];
                        }
                        if (!clip) throw new InvalidDataException($"AnimationClip '{clipName}' missing in {hash}: " +
                            string.Join(", ", allClips.Select(c => c.name)));

                        ResetActorPose();
                        graph = PlayableGraph.Create("M2Sample_" + clipName);
                        graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                        var output = AnimationPlayableOutput.Create(graph, "body", animator);
                        var playable = AnimationClipPlayable.Create(graph, clip);
                        playable.SetApplyFootIK(false);
                        output.SetSourcePlayable(playable);
                        graph.Play();
                        graph.Evaluate(0f);

                        int frames = Math.Max(1, Mathf.RoundToInt(clip.length * 60f));
                        // Sample step: 1 frame for short clips (<=90f), 2 frames for medium (<=300f), 3 frames for long (>300f) — always hitting 0 & frames!
                        int step = frames <= 90 ? 1 : (frames <= 300 ? 2 : 3);

                        Vector3 origin = hips.position, previous = origin;
                        Vector3 animStart = dress.position, animPrev = animStart;
                        Vector3 axis = hips.InverseTransformDirection(actor.transform.forward);
                        float prevYaw = 0f, yawSum = 0f, pathXZ = 0f, animPathXZ = 0f;
                        float animYaw = 0f, prevAnimHeading = dress.eulerAngles.y;
                        float maxArmReach = 0f, maxPelvisReach = 0f, maxPoseChange = 0f;
                        float minSoleL = float.PositiveInfinity, minSoleR = float.PositiveInfinity;
                        bool hasAnimatorMove = false, hasHipsTravel = false;

                        var firstRots = points.Select(t => t.localRotation).ToArray();
                        JObject entryPose = null, exitPose = null;
                        float elapsed = 0f;

                        for (int n = 0; n <= frames; n += step)
                        {
                            int curN = n;
                            if (curN > frames) curN = frames;
                            float time = curN == frames ? clip.length : (curN / 60f);
                            if (curN > 0)
                            {
                                float sampleT = (clip.isLooping && curN == frames) ? Mathf.Max(0f, time - 0.00001f) : time;
                                playable.SetTime(elapsed);
                                graph.Evaluate(Mathf.Max(0f, sampleT - elapsed));
                            }
                            elapsed = time;

                            for (int j = 0; j < points.Length; j++)
                                maxPoseChange = Mathf.Max(maxPoseChange, Quaternion.Angle(points[j].localRotation, firstRots[j]));

                            Vector3 hp = hips.position;
                            Vector3 fDir = hips.TransformDirection(axis);
                            float yaw = Mathf.Atan2(fDir.x, fDir.z) * Mathf.Rad2Deg;
                            if (curN > 0) yawSum += Mathf.DeltaAngle(prevYaw, yaw);
                            float aYaw = dress.eulerAngles.y;
                            animYaw += Mathf.DeltaAngle(prevAnimHeading, aYaw);
                            prevAnimHeading = aYaw;

                            pathXZ += Planar(hp - previous);
                            animPathXZ += Planar(dress.position - animPrev);
                            previous = hp;
                            prevYaw = yaw;
                            animPrev = dress.position;

                            if (Planar(new Vector3(dress.position.x - animStart.x, 0f, dress.position.z - animStart.z)) > 0.025f || Mathf.Abs(animYaw) > 3f)
                                hasAnimatorMove = true;
                            if (Planar(new Vector3(hp.x - origin.x, 0f, hp.z - origin.z)) > 0.20f || Mathf.Abs(yawSum) > 25f)
                                hasHipsTravel = true;

                            Vector3 pelvisXZ = new Vector3(hp.x, 0f, hp.z);
                            float pelvR = handPoints.Max(t => Planar(t.position - pelvisXZ));
                            float rootR = handPoints.Max(t => Planar(t.position - dress.position));
                            if (rootR > maxArmReach) maxArmReach = rootR;
                            if (pelvR > maxPelvisReach) maxPelvisReach = pelvR;

                            var sh = sole.Height();
                            if (sh[0] < minSoleL) minSoleL = sh[0];
                            if (sh[1] < minSoleR) minSoleR = sh[1];

                            if (curN == 0 || curN == frames)
                            {
                                var pose = JObject.FromObject(new
                                {
                                    hips = V(hp),
                                    relativeHipsY = Math.Round(hp.y - dress.position.y, 4),
                                    localRotations = points.Select(t => Q(t.localRotation)),
                                });
                                if (curN == 0) entryPose = pose;
                                if (curN == frames) exitPose = pose;
                            }

                            if (curN < frames && curN + step > frames)
                                n = frames - step; // Ensure exact last frame is always sampled
                        }

                        Vector3 hipsDelta = hips.position - origin;
                        Vector3 animDelta = dress.position - animStart;
                        string rmSource = hasAnimatorMove ? "animatorRoot" : (hasHipsTravel ? "hipsCurve" : "inPlace");
                        float loopGapDeg = (entryPose != null && exitPose != null) ? PoseGap(exitPose, entryPose) : 0f;
                        float loopDyM = (entryPose != null && exitPose != null)
                            ? Mathf.Abs((float)exitPose["relativeHipsY"] - (float)entryPose["relativeHipsY"]) : 0f;

                        clipsObj[cKey] = JObject.FromObject(new
                        {
                            clip = clipName,
                            assetClipName = clip.name,
                            hash,
                            bundleSha256 = fileSha,
                            status = "OK",
                            lengthSec = Math.Round(clip.length, 4),
                            durationFrames60 = frames,
                            isLooping = clip.isLooping,
                            isHuman = clip.isHumanMotion,
                            sourceSampleRate = Math.Round(clip.frameRate, 2),
                            physicsMetrics = new
                            {
                                rootMotionSource = rmSource,
                                hipsDxM = Math.Round(hipsDelta.x, 4),
                                hipsDzM = Math.Round(hipsDelta.z, 4),
                                hipsYawDeg = Math.Round(yawSum, 2),
                                hipsPathXZ_M = Math.Round(pathXZ, 4),
                                animatorDxM = Math.Round(animDelta.x, 4),
                                animatorDzM = Math.Round(animDelta.z, 4),
                                animatorYawDeg = Math.Round(animYaw, 2),
                                maxArmReachXZ_M = Math.Round(maxArmReach, 4),
                                maxPelvisReachXZ_M = Math.Round(maxPelvisReach, 4),
                                minSoleLeftY_M = Math.Round(minSoleL, 4),
                                minSoleRightY_M = Math.Round(minSoleR, 4),
                                maxPoseChangeDeg = Math.Round(maxPoseChange, 2),
                                loopSeamAngleDeg = Math.Round(loopGapDeg, 2),
                                loopSeamHipsDyM = Math.Round(loopDyM, 4),
                            },
                            entryPose,
                            exitPose,
                        });
                        sampledNow++;
                        if (sampledNow % checkpointEvery == 0)
                        {
                            FlushCheckpoint();
                            Debug.Log($"[M2 Sampler] Checkpoint saved: {sampledNow} newly sampled, {resumedClips} resumed ({idx + 1}/{totalTargetClips})");
                        }
                    }
                    catch (Exception ex)
                    {
                        clipsObj[cKey] = JObject.FromObject(new { clip = clipName, hash, status = "ERROR", error = ex.Message });
                        failedClips++;
                        Debug.LogWarning($"[M2 Sampler] Clip failed {clipName} ({hash}): {ex.Message}");
                    }
                    finally
                    {
                        if (graph.IsValid()) graph.Destroy();
                        if (bundle) bundle.Unload(true);
                    }
                }

                // 2. Compute family cross-clip seam errors (in->lp, lp->lp, lp->out, out->best_wait_idle)
                var idleKeys = new[]
                {
                    "chara_initial_wait01_lp", "chara_initial_wait02_lp", "chara_initial_wait03_lp",
                    "chara_initial_wait04_lp", "chara_initial_wait05_lp", "chara_initial_wait06_lp",
                    "chara_initial_sitwait01_lp", "chara_initial_sitwait02_lp", "chara_initial_sitwait03_lp",
                    "chara_initial_sitwait04_lp", "chara_initial_sitwait05_lp", "chara_initial_sitwait06_lp",
                }.Where(k => clipsObj[k] != null && (string)clipsObj[k]["status"] == "OK").ToArray();

                JToken GetPose(string cname, string endKey)
                {
                    var row = clipsObj[cname.ToLowerInvariant()] as JObject;
                    return (row != null && (string)row["status"] == "OK") ? row[endKey] : null;
                }

                foreach (JObject fs in (JArray)manifest["familySeams"])
                {
                    string fid = (string)fs["familyId"];
                    string posture = (string)fs["posture"];
                    var parts = (JObject)fs["parts"];
                    var sm = new JObject();
                    bool allOk = true;

                    string cIn = (string)parts["in"];
                    string cLp = (string)parts["lp"];
                    string cOut = (string)parts["out"];

                    if (!string.IsNullOrEmpty(cIn) && !string.IsNullOrEmpty(cLp))
                    {
                        var a = GetPose(cIn, "exitPose");
                        var b = GetPose(cLp, "entryPose");
                        if (a != null && b != null)
                        {
                            float g = PoseGap(a, b);
                            float dy = Mathf.Abs((float)a["relativeHipsY"] - (float)b["relativeHipsY"]);
                            sm["inToLpAngleDeg"] = Math.Round(g, 2);
                            sm["inToLpHipsDyM"] = Math.Round(dy, 4);
                            if (g > 20f || dy > 0.08f) allOk = false;
                        }
                    }
                    if (!string.IsNullOrEmpty(cLp))
                    {
                        var a = GetPose(cLp, "exitPose");
                        var b = GetPose(cLp, "entryPose");
                        if (a != null && b != null)
                        {
                            float g = PoseGap(a, b);
                            float dy = Mathf.Abs((float)a["relativeHipsY"] - (float)b["relativeHipsY"]);
                            sm["lpLoopAngleDeg"] = Math.Round(g, 2);
                            sm["lpLoopHipsDyM"] = Math.Round(dy, 4);
                            if (g > 20f || dy > 0.08f) allOk = false;
                        }
                    }
                    if (!string.IsNullOrEmpty(cLp) && !string.IsNullOrEmpty(cOut))
                    {
                        var a = GetPose(cLp, "exitPose");
                        var b = GetPose(cOut, "entryPose");
                        if (a != null && b != null)
                        {
                            float g = PoseGap(a, b);
                            float dy = Mathf.Abs((float)a["relativeHipsY"] - (float)b["relativeHipsY"]);
                            sm["lpToOutAngleDeg"] = Math.Round(g, 2);
                            sm["lpToOutHipsDyM"] = Math.Round(dy, 4);
                            if (g > 20f || dy > 0.08f) allOk = false;
                        }
                    }
                    if (!string.IsNullOrEmpty(cOut) && idleKeys.Length > 0)
                    {
                        var a = GetPose(cOut, "exitPose");
                        if (a != null)
                        {
                            var pool = posture == "sit"
                                ? idleKeys.Where(k => k.Contains("sitwait")).ToArray()
                                : idleKeys.Where(k => !k.Contains("sitwait")).ToArray();
                            if (pool.Length == 0) pool = idleKeys;
                            string bestIdle = pool[0];
                            float bestG = float.MaxValue, bestDy = 0f;
                            foreach (var ik in pool)
                            {
                                var b = GetPose(ik, "entryPose");
                                if (b == null) continue;
                                float g = PoseGap(a, b);
                                if (g < bestG)
                                {
                                    bestG = g;
                                    bestIdle = ik;
                                    bestDy = Mathf.Abs((float)a["relativeHipsY"] - (float)b["relativeHipsY"]);
                                }
                            }
                            if (bestG < float.MaxValue)
                            {
                                sm["matchedIdleClip"] = bestIdle;
                                sm["outToIdleAngleDeg"] = Math.Round(bestG, 2);
                                sm["outToIdleHipsDyM"] = Math.Round(bestDy, 4);
                                if (bestG > 25f || bestDy > 0.08f) allOk = false;
                            }
                        }
                    }
                    if (sm.HasValues)
                    {
                        sm["endpointCompatible"] = allOk;
                        seamsObj[fid] = sm;
                    }
                }

                // 3. Verify all 123 sitwait admot_dress_* local cache bundles & Generic Skirt_* curve counts
                foreach (JObject adm in (JArray)manifest["admotSitwait"])
                {
                    string aClip = (string)adm["clip"];
                    string aHash = (string)adm["hash"];
                    string aKey = aClip.ToLowerInvariant();
                    string aPath = Path.Combine(Cache, aHash);

                    if (!File.Exists(aPath))
                    {
                        admotObj[aKey] = JObject.FromObject(new { clip = aClip, hash = aHash, ok = false, error = "MISSING_CACHE" });
                        admotFail++;
                        continue;
                    }
                    string aSha = HashFile(aPath);
                    var exAdm = admotObj[aKey] as JObject;
                    if (exAdm != null && (bool?)exAdm["ok"] == true && (string)exAdm["hash"] == aHash && (string)exAdm["bundleSha256"] == aSha)
                    {
                        admotResumed++;
                        admotOk++;
                        continue;
                    }

                    AssetBundle ab = null;
                    try
                    {
                        ab = OpenCacheBundleByHash(aHash, out _);
                        var ac = ab.LoadAllAssets<AnimationClip>().FirstOrDefault();
                        if (!ac) throw new InvalidDataException("No AnimationClip in admot bundle " + aHash);
                        var bindings = AnimationUtility.GetCurveBindings(ac);
                        int skirtCurves = bindings.Count(b => b.path.IndexOf("Skirt", StringComparison.OrdinalIgnoreCase) >= 0);
                        admotObj[aKey] = JObject.FromObject(new
                        {
                            clip = aClip,
                            hash = aHash,
                            bundleSha256 = aSha,
                            ok = true,
                            durationSec = Math.Round(ac.length, 4),
                            totalCurveBindings = bindings.Length,
                            skirtCurveCount = skirtCurves,
                        });
                        admotOk++;
                    }
                    catch (Exception ex)
                    {
                        admotObj[aKey] = JObject.FromObject(new { clip = aClip, hash = aHash, ok = false, error = ex.Message });
                        admotFail++;
                        Debug.LogWarning($"[M2 Sampler] Admot verify failed {aClip} ({aHash}): {ex.Message}");
                    }
                    finally
                    {
                        if (ab) ab.Unload(true);
                    }
                }

                FlushCheckpoint();
                Debug.Log($"[M2 Sampler] M2_CATALOG_EXPORT_COMPLETE | clips: sampled={sampledNow} resumed={resumedClips} failed={failedClips} (total={totalTargetClips}) | admot: ok={admotOk} (resumed={admotResumed}) failed={admotFail}");
            }
            finally
            {
                sole?.Dispose();
                if (avatar) Object.DestroyImmediate(avatar);
                if (actor) Object.DestroyImmediate(actor);
            }
        }
    }
}
