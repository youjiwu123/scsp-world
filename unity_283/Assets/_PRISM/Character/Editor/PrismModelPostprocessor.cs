using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Prism283.Editor
{
    public sealed class PrismModelPostprocessor : AssetPostprocessor
    {
        internal const string Models = "Assets/_PRISM/ImportedModels/";
        bool IsCharacter => assetPath.StartsWith(Models,StringComparison.OrdinalIgnoreCase) &&
            !assetPath.StartsWith(Models+"Office/",StringComparison.OrdinalIgnoreCase) &&
            assetPath.EndsWith(".fbx",StringComparison.OrdinalIgnoreCase);
        public override uint GetVersion() => 2;

        void OnPreprocessModel()
        {
            if (!assetPath.StartsWith(Models,StringComparison.OrdinalIgnoreCase)) return;
            var mi=(ModelImporter)assetImporter;
            mi.useFileScale=false;
            mi.globalScale=1f;
            mi.materialLocation=ModelImporterMaterialLocation.InPrefab;
            mi.materialName=ModelImporterMaterialName.BasedOnMaterialName;
            mi.importCameras=false;
            mi.importLights=false;
            if (!IsCharacter) return;
            mi.importBlendShapes=true;
            mi.importNormals=ModelImporterNormals.Import;
            mi.importBlendShapeNormals=ModelImporterNormals.None;
            mi.importTangents=ModelImporterTangents.None;
            mi.generateSecondaryUV=false;
            mi.swapUVChannels=false;
            mi.weldVertices=false;
            mi.meshCompression=ModelImporterMeshCompression.Off;
            mi.optimizeGameObjects=false;
            mi.materialImportMode=ModelImporterMaterialImportMode.ImportStandard;
        }
        void OnPostprocessModel(GameObject root)
        {
            if (!IsCharacter) return;
            var seen=new HashSet<Mesh>();
            foreach (var r in root.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                if (r.sharedMesh && seen.Add(r.sharedMesh)) Bake(r.sharedMesh);
            foreach (var f in root.GetComponentsInChildren<MeshFilter>(true))
                if (f.sharedMesh && seen.Add(f.sharedMesh)) Bake(f.sharedMesh);
        }
        static void Bake(Mesh mesh)
        {
            var p=mesh.vertices;
            var n=mesh.normals;
            if (n.Length!=p.Length)
            {
                // Unlit stencil/eye/mouth submeshes (eyesclera, mouth_hole, eye_hole, mouth_inner, hairshadow)
                // ship without an FBX LayerElementNormal stream; generate fallback normals only for those submeshes.
                mesh.RecalculateNormals();
                n=mesh.normals;
            }
            // Hemisphere-aware normal welding: weld coincident UV/material seams ONLY when their
            // normals agree (dot > 0.1), preventing opposite-facing double-layer cloth linings
            // (e.g. m_dress_0680_27syou_00 left-leg slit & side lacing) from flipping tangentOS.
            var byPos=new Dictionary<Vector3,List<int>>(p.Length);
            for (int i=0;i<p.Length;i++)
            {
                if (!byPos.TryGetValue(p[i],out var list)) { list=new List<int>(2); byPos[p[i]]=list; }
                list.Add(i);
            }
            var acc=new Vector3[p.Length];
            var indices=new List<int>();
            for (int sub=0;sub<mesh.subMeshCount;sub++)
            {
                if (mesh.GetTopology(sub)!=MeshTopology.Triangles) continue;
                mesh.GetTriangles(indices,sub);
                for (int i=0;i<indices.Count;i+=3)
                {
                    int i0=indices[i], i1=indices[i+1], i2=indices[i+2];
                    Vector3 a=p[i0], b=p[i1], c=p[i2];
                    Vector3 cross=Vector3.Cross(b-a,c-a);
                    float area=cross.magnitude;
                    if (area<=1e-20f) continue;
                    Vector3 normal=cross/area;
                    Add(i0,b-a,c-a); Add(i1,c-b,a-b); Add(i2,a-c,b-c);
                    void Add(int vi,Vector3 e0,Vector3 e1)
                    {
                        float weight=Mathf.Atan2(area,Vector3.Dot(e0,e1));
                        var peers=byPos[p[vi]];
                        for (int k=0;k<peers.Count;k++)
                        {
                            int peer=peers[k];
                            if (Vector3.Dot(n[peer],normal)>0.1f)
                                acc[peer]+=normal*weight;
                        }
                    }
                }
            }
            var tangents=new Vector4[p.Length];
            for (int i=0;i<p.Length;i++)
            {
                Vector3 smooth=acc[i].sqrMagnitude>1e-12f ? acc[i].normalized : n[i];
                if (Vector3.Dot(smooth,n[i])<0f) smooth=n[i];
                tangents[i]=new Vector4(smooth.x,smooth.y,smooth.z,1);
            }
            mesh.tangents=tangents;
        }

        // AssetStudio puts UV1 under NormalMapUV on layer 0. Promote the original
        // doubles/indices byte-for-byte into a standard diffuse UV element on layer 1.
        // FBX node end offsets are absolute. Only imported copies are rewritten.
        internal static byte[] NormalizeHairUV(byte[] source)
        {
            using var reader=new BinaryReader(new MemoryStream(source),Encoding.UTF8);
            if (Encoding.ASCII.GetString(reader.ReadBytes(18))!="Kaydara FBX Binary")
                throw new InvalidDataException("Expected binary FBX for hair UV import.");
            reader.BaseStream.Position=23;
            bool wide=reader.ReadUInt32()>=7500;
            int header=wide ? 25 : 13;
            using var output=new MemoryStream(source.Length);
            using var writer=new BinaryWriter(output,Encoding.UTF8,true);
            writer.Write(source,0,27);
            bool changed=false;
            long Number() => wide ? checked((long)reader.ReadUInt64()) : reader.ReadUInt32();
            void Put(long value) { if (wide) writer.Write((ulong)value); else writer.Write(checked((uint)value)); }
            void WriteNode(string name,long count,byte[] props,Action children=null)
            {
                long start=output.Position;
                Put(0); Put(count); Put(props.Length);
                byte[] bytes=Encoding.ASCII.GetBytes(name);
                writer.Write((byte)bytes.Length); writer.Write(bytes); writer.Write(props);
                if (children!=null) { children(); writer.Write(new byte[header]); }
                long end=output.Position;
                output.Position=start; Put(end); output.Position=end;
            }
            byte[] IntProp(int value) => new[]{(byte)'I'}.Concat(BitConverter.GetBytes(value)).ToArray();
            byte[] StringProp(string value)
            {
                var bytes=Encoding.ASCII.GetBytes(value);
                return new[]{(byte)'S'}.Concat(BitConverter.GetBytes(bytes.Length)).Concat(bytes).ToArray();
            }
            Node Read()
            {
                long end=Number(),count=Number(),size=Number();
                int len=reader.ReadByte();
                if (end==0) return null;
                if (end>source.Length || end<reader.BaseStream.Position+len+size)
                    throw new InvalidDataException("Invalid FBX node offsets.");
                var node=new Node { name=Encoding.ASCII.GetString(reader.ReadBytes(len)),count=count,
                    props=reader.ReadBytes(checked((int)size)) };
                if (reader.BaseStream.Position<end)
                {
                    node.children=new List<Node>();
                    Node child;
                    while (reader.BaseStream.Position<end && (child=Read())!=null) node.children.Add(child);
                }
                if (end!=reader.BaseStream.Position) throw new InvalidDataException("Invalid FBX node length.");
                return node;
            }
            void Emit(Node node)
            {
                if (node.name=="Geometry" && node.children!=null)
                {
                    var legacy=node.children.SingleOrDefault(c=>c.name=="LayerElementNormalMapUV");
                    if (legacy!=null && node.children.Count(c=>c.name=="LayerElementUV")==1)
                    {
                        legacy.name="LayerElementUV"; legacy.props=IntProp(1);
                        foreach (var layer in node.children.Where(c=>c.name=="Layer"))
                            layer.children.RemoveAll(e=>e.name=="LayerElement" && e.children.Any(t=>
                                t.name=="Type" && t.props.SequenceEqual(StringProp("LayerElementNormalMapUV"))));
                        var second=node.children.FirstOrDefault(c=>c.name=="Layer" && c.props.SequenceEqual(IntProp(1)));
                        if (second==null)
                        {
                            second=new Node { name="Layer",count=1,props=IntProp(1),children=new List<Node>{
                                new Node { name="Version",count=1,props=IntProp(100) } } };
                            node.children.Add(second);
                        }
                        second.children.Add(new Node { name="LayerElement",children=new List<Node>{
                            new Node { name="Type",count=1,props=StringProp("LayerElementUV") },
                            new Node { name="TypedIndex",count=1,props=IntProp(1) } } });
                        changed=true;
                    }
                }
                WriteNode(node.name,node.count,node.props,node.children==null ? null : ()=>
                { foreach (var child in node.children) Emit(child); });
            }
            Node root;
            while ((root=Read())!=null) Emit(root);
            if (!changed) return source;
            writer.Write(new byte[header]);
            // Keep the footer IDs/version. The FBX footer aligns the version block
            // after its first 16-byte ID and the following zero padding.
            int tail=checked((int)reader.BaseStream.Position);
            int trailerLength=source.Length-tail;
            if (trailerLength<160) throw new InvalidDataException("Truncated binary FBX footer.");
            writer.Write(source,tail,16);
            int fixedTail=4+4+120+16;
            int padding=(int)((16-output.Position%16)%16);
            writer.Write(new byte[padding]);
            writer.Write(source,source.Length-fixedTail,fixedTail);
            return output.ToArray();
        }
        sealed class Node
        {
            internal string name;
            internal long count;
            internal byte[] props=Array.Empty<byte>();
            internal List<Node> children;
        }
    }
}
