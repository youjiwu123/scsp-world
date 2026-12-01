using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Prism283.GamePack
{
    [Serializable]
    public sealed class PrismPoseAnchor
    {
        public string id;
        public string displayName;
        public bool isSeated;
        public Vector3 position;
        public float yaw;
        public float floorY;
        public float seatCushionTopY;
        public float seatBaseHeightRef = 0.39f;
        public Vector3 defaultCameraOffset = new Vector3(0.45f, 1.38f, 1.85f);
        public float defaultLookHeight = 1.08f;

        /// <summary>
        /// Computes actor Root world position adjusted for idol heightScale when sitting on a real chair/sofa cushion.
        /// </summary>
        public Vector3 ResolveActorPosition(float heightScale, float offsetX = 0f, float offsetZ = 0f)
        {
            float y = position.y;
            if (isSeated && seatCushionTopY > 0.05f)
            {
                // Official sitwait mocap places thighs/hips near seatBaseHeightRef * heightScale above Root.y.
                // Adjust Root.y slightly so shorter or taller idols still rest cleanly on the physical cushion.
                float delta = seatCushionTopY - seatBaseHeightRef * Mathf.Clamp(heightScale, 0.85f, 1.20f);
                y = floorY + Mathf.Clamp(delta, -0.10f, 0.14f);
            }
            Quaternion rot = Quaternion.Euler(0f, yaw, 0f);
            Vector3 localOff = rot * new Vector3(offsetX, 0f, offsetZ);
            return new Vector3(position.x + localOff.x, y, position.z + localOff.z);
        }
    }

    [Serializable]
    public sealed class PrismWorldLocation
    {
        public string id;
        public string displayName;
        public string zoneTag;
        public bool isAvailable;
        public bool lockedPlaceholder;
        public bool keepActiveWhenUnselected = true;
        public string unavailableReason = "待 G4 接入";
        public GameObject sceneRoot;
        public Vector3 boundsMin = new Vector3(-3.2f, 0.30f, -3.2f);
        public Vector3 boundsMax = new Vector3(3.2f, 2.60f, 3.2f);
        public Vector3 defaultCameraPosition = new Vector3(1.15f, 1.45f, 0.55f);
        public float defaultCameraYaw = -125f;
        public float defaultCameraPitch = 6f;
        public string defaultAnchorId;
        public List<PrismPoseAnchor> anchors = new List<PrismPoseAnchor>();

        public bool CheckAvailable()
        {
            if (lockedPlaceholder)
            {
                isAvailable = false;
                return false;
            }
            if (isAvailable) return true;
            // G4 hot-plug support: if a Blender exterior/room prefab is dropped into sceneRoot later,
            // it unlocks automatically without any UI code changes.
            if (sceneRoot && sceneRoot.GetComponentsInChildren<Renderer>(true).Length > 0)
            {
                isAvailable = true;
                return true;
            }
            return false;
        }
    }

    /// <summary>
    /// Standard 283 World teleport &amp; pose-anchor registry.
    /// Ships with 0010 2F Office active + standard G4 hot-plug slots (Meeting Room, 1F North Gate,
    /// 1F SW Porch, Street Corner, Rooftop RF) so G4 exterior integration unlocks with zero UI edits.
    /// </summary>
    public sealed class PrismWorldLocationRegistry : MonoBehaviour
    {
        public List<PrismWorldLocation> locations = new List<PrismWorldLocation>();

        public PrismWorldLocation ActiveLocation { get; private set; }
        public PrismPoseAnchor ActiveAnchor { get; private set; }

        public event Action<PrismWorldLocation> OnLocationChanged;

        public void Initialize()
        {
            foreach (var loc in locations) loc.CheckAvailable();
            if (ActiveLocation == null)
            {
                var first = locations.FirstOrDefault(l => l.CheckAvailable()) ?? locations.FirstOrDefault();
                if (first != null) SelectLocation(first.id);
            }
        }

        public bool SelectLocation(string locationId)
        {
            var target = locations.FirstOrDefault(l => string.Equals(l.id, locationId, StringComparison.OrdinalIgnoreCase));
            if (target == null || !target.CheckAvailable()) return false;

            foreach (var loc in locations)
            {
                if (loc.sceneRoot && !loc.keepActiveWhenUnselected)
                    loc.sceneRoot.SetActive(loc == target);
                else if (loc.sceneRoot && loc == target && !loc.sceneRoot.activeSelf)
                    loc.sceneRoot.SetActive(true);
            }

            ActiveLocation = target;
            ActiveAnchor = GetAnchor(target.defaultAnchorId) ?? target.anchors.FirstOrDefault();
            OnLocationChanged?.Invoke(ActiveLocation);
            return true;
        }

        public PrismPoseAnchor GetAnchor(string anchorId)
        {
            if (ActiveLocation == null || ActiveLocation.anchors == null) return null;
            if (string.IsNullOrEmpty(anchorId)) return ActiveLocation.anchors.FirstOrDefault();
            return ActiveLocation.anchors.FirstOrDefault(a => string.Equals(a.id, anchorId, StringComparison.OrdinalIgnoreCase));
        }

        public void SetActiveAnchor(PrismPoseAnchor anchor)
        {
            if (anchor != null) ActiveAnchor = anchor;
        }
    }
}
