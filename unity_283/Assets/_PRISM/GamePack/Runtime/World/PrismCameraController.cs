using System;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Prism283.GamePack
{
    public enum PrismCameraMode { Roam, Photo }
    public enum PrismFramingPreset { Wide, FullBody, HalfBody, CloseUp, Reset }

    /// <summary>
    /// Dual-mode camera controller (Roam + Photo Composition) built for Unity New Input System.
    /// Cursor remains free for UI interaction; hold RMB to look, WASD (+Shift) to move, wheel to dolly,
    /// Q/E to elevate in Photo mode, with room bounds and SphereCast collision prevention.
    /// </summary>
    public sealed class PrismCameraController : MonoBehaviour
    {
        public Camera targetCamera;
        public PrismCameraMode mode = PrismCameraMode.Roam;
        public float walkSpeed = 1.85f;
        public float sprintMultiplier = 2.15f;
        public float elevateSpeed = 1.25f;
        public float lookSensitivity = 0.18f;
        public float panSensitivity = 0.0045f;
        public float wheelDollySpeed = 0.22f;
        public float collisionRadius = 0.16f;
        public LayerMask collisionMask = ~0;

        public Vector3 boundsMin = new Vector3(-3.2f, 0.32f, -3.2f);
        public Vector3 boundsMax = new Vector3(3.2f, 2.55f, 3.2f);

        public float Yaw { get; private set; }
        public float Pitch { get; private set; }
        public float Roll { get; private set; }
        public float FieldOfView => targetCamera ? targetCamera.fieldOfView : 42f;

        bool draggingLook;
        bool draggingPan;
        Vector3 defaultPos;
        float defaultYaw;
        float defaultPitch;

        public event Action OnCameraChanged;

        void Awake()
        {
            if (!targetCamera) targetCamera = GetComponent<Camera>() ?? Camera.main;
            SyncEulerFromTransform();
            SaveDefaultView();
        }

        public void SaveDefaultView()
        {
            if (!targetCamera) return;
            defaultPos = targetCamera.transform.position;
            defaultYaw = Yaw;
            defaultPitch = Pitch;
        }

        public void SetBounds(Vector3 min, Vector3 max)
        {
            boundsMin = min;
            boundsMax = max;
            ClampCurrentPosition();
        }

        public void SetMode(PrismCameraMode nextMode)
        {
            if (mode == nextMode) return;
            mode = nextMode;
            if (mode == PrismCameraMode.Roam && Mathf.Abs(Roll) > 0.01f)
            {
                Roll = 0f;
                ApplyRotation();
            }
            OnCameraChanged?.Invoke();
        }

        public void SetFieldOfView(float fov)
        {
            if (!targetCamera) return;
            targetCamera.fieldOfView = Mathf.Clamp(fov, 20f, 75f);
            OnCameraChanged?.Invoke();
        }

        public void SetRoll(float rollDegrees)
        {
            Roll = Mathf.Clamp(rollDegrees, -45f, 45f);
            ApplyRotation();
            OnCameraChanged?.Invoke();
        }

        public void SetPose(Vector3 position, float yaw, float pitch, float roll = 0f, float fov = -1f)
        {
            if (!targetCamera) return;
            targetCamera.transform.position = ClampToBounds(position);
            Yaw = yaw;
            Pitch = Mathf.Clamp(pitch, -78f, 80f);
            Roll = Mathf.Clamp(roll, -45f, 45f);
            ApplyRotation();
            if (fov > 1f) targetCamera.fieldOfView = Mathf.Clamp(fov, 20f, 75f);
            OnCameraChanged?.Invoke();
        }

        public void LookAt(Vector3 position, Vector3 targetPoint, float fov = 42f, float roll = 0f, bool preventWallOcclusion = false)
        {
            Vector3 clampedPos = ClampToBounds(position);
            if (preventWallOcclusion)
                clampedPos = ResolveSafeCameraPosition(targetPoint, clampedPos);
            Vector3 dir = targetPoint - clampedPos;
            if (dir.sqrMagnitude < 1e-5f) dir = Vector3.forward;
            var q = Quaternion.LookRotation(dir.normalized, Vector3.up);
            Vector3 e = q.eulerAngles;
            float pitch = e.x > 180f ? e.x - 360f : e.x;
            SetPose(clampedPos, e.y, pitch, roll, fov);
        }

        Vector3 ResolveSafeCameraPosition(Vector3 focusPoint, Vector3 desiredPos)
        {
            Vector3 toCam = desiredPos - focusPoint;
            float dist = toCam.magnitude;
            if (dist > 0.25f)
            {
                Vector3 dir = toCam / dist;
                // Keep camera outside solid building walls/hollow blockers on preset teleports
                if (Physics.SphereCast(focusPoint, collisionRadius * 0.85f, dir, out RaycastHit hit, dist, collisionMask, QueryTriggerInteraction.Ignore))
                {
                    float safeDist = Mathf.Max(0.45f, hit.distance - 0.08f);
                    desiredPos = ClampToBounds(focusPoint + dir * safeDist);
                }
            }
            return DepenetratePosition(desiredPos);
        }

        public void ApplyFramingPreset(PrismFramingPreset preset, PrismRuntimeActor actor, PrismPoseAnchor anchor)
        {
            if (!targetCamera) return;
            if (preset == PrismFramingPreset.Reset)
            {
                SetPose(defaultPos, defaultYaw, defaultPitch, 0f, 42f);
                return;
            }

            Vector3 rootPos = actor != null && actor.Root ? actor.Root.transform.position : (anchor != null ? anchor.position : Vector3.zero);
            Vector3 fwd = actor != null && actor.Root ? actor.Root.transform.forward : Vector3.forward;
            Vector3 right = actor != null && actor.Root ? actor.Root.transform.right : Vector3.right;
            fwd.y = 0f;
            if (fwd.sqrMagnitude < 1e-4f) fwd = Vector3.forward;
            fwd.Normalize();
            right.y = 0f;
            if (right.sqrMagnitude < 1e-4f) right = Vector3.right;
            right.Normalize();

            Transform headBone = actor != null && actor.Head
                ? FindHeadTransform(actor.Head.transform) ?? actor.Root.transform
                : null;
            float headY = headBone ? headBone.position.y + 0.08f : rootPos.y + 1.48f;
            Vector3 headPos = headBone ? new Vector3(headBone.position.x, headY, headBone.position.z) : rootPos + Vector3.up * 1.48f;
            float feetY = anchor != null ? anchor.floorY : rootPos.y;
            float bodySpan = Mathf.Clamp(headY - feetY, 0.85f, 1.85f);

            switch (preset)
            {
                case PrismFramingPreset.Wide:
                {
                    Vector3 aim = new Vector3(headPos.x, feetY + bodySpan * 0.54f, headPos.z);
                    Vector3 camPos = aim + fwd * 2.55f + right * 0.65f + Vector3.up * 0.42f;
                    LookAt(camPos, aim, 52f, 0f, preventWallOcclusion: true);
                    break;
                }
                case PrismFramingPreset.FullBody:
                {
                    Vector3 aim = new Vector3(headPos.x, feetY + bodySpan * 0.52f, headPos.z);
                    Vector3 camPos = aim + fwd * 2.10f + right * 0.28f + Vector3.up * 0.16f;
                    LookAt(camPos, aim, 40f, 0f, preventWallOcclusion: true);
                    break;
                }
                case PrismFramingPreset.HalfBody:
                {
                    Vector3 aim = new Vector3(headPos.x, headY - bodySpan * 0.24f, headPos.z);
                    Vector3 camPos = aim + fwd * 1.28f + right * 0.16f + Vector3.up * 0.05f;
                    LookAt(camPos, aim, 36f, 0f, preventWallOcclusion: true);
                    break;
                }
                case PrismFramingPreset.CloseUp:
                {
                    Vector3 aim = new Vector3(headPos.x, headY - 0.04f, headPos.z);
                    Vector3 camPos = aim + fwd * 0.72f + right * 0.08f + Vector3.up * 0.02f;
                    LookAt(camPos, aim, 30f, 0f, preventWallOcclusion: true);
                    break;
                }
            }
        }

        public PrismCameraPreset CapturePreset(PrismCharacterGlobalManager globals)
        {
            Vector3 p = targetCamera ? targetCamera.transform.position : Vector3.zero;
            return new PrismCameraPreset
            {
                position = new[] { p.x, p.y, p.z },
                yaw = Yaw,
                pitch = Pitch,
                roll = Roll,
                fov = FieldOfView,
                photoMode = mode == PrismCameraMode.Photo,
                dofAutoFocus = globals ? globals.dofAutoFocusCharacter : true,
                dofFocusDistance = globals ? globals.dofFocusDistance : 1.5f,
                dofAperture = globals ? globals.dofAperture : 5.6f
            };
        }

        public void ApplyPreset(PrismCameraPreset preset, PrismCharacterGlobalManager globals)
        {
            if (preset == null) return;
            mode = preset.photoMode ? PrismCameraMode.Photo : PrismCameraMode.Roam;
            Vector3 p = preset.position != null && preset.position.Length >= 3
                ? new Vector3(preset.position[0], preset.position[1], preset.position[2])
                : defaultPos;
            SetPose(p, preset.yaw, preset.pitch, preset.roll, preset.fov);
            if (globals)
            {
                globals.dofAutoFocusCharacter = preset.dofAutoFocus;
                globals.dofFocusDistance = Mathf.Clamp(preset.dofFocusDistance, 0.3f, 8f);
                globals.dofAperture = Mathf.Clamp(preset.dofAperture, 1.4f, 16f);
            }
        }

        void Update()
        {
            if (!targetCamera) return;
            var mouse = Mouse.current;
            var kb = Keyboard.current;
            bool pointerOverUi = EventSystem.current != null && EventSystem.current.IsPointerOverGameObject();
            bool typing = IsTypingInInputField();
            bool changed = false;

            if (mouse != null)
            {
                if (mouse.rightButton.wasPressedThisFrame && !pointerOverUi) draggingLook = true;
                if (mouse.rightButton.wasReleasedThisFrame || !mouse.rightButton.isPressed) draggingLook = false;

                if (mouse.middleButton.wasPressedThisFrame && !pointerOverUi) draggingPan = true;
                if (mouse.middleButton.wasReleasedThisFrame || !mouse.middleButton.isPressed) draggingPan = false;

                Vector2 delta = mouse.delta.ReadValue();
                if (draggingLook && delta.sqrMagnitude > 0f)
                {
                    Yaw += delta.x * lookSensitivity;
                    Pitch = Mathf.Clamp(Pitch - delta.y * lookSensitivity, -78f, 80f);
                    ApplyRotation();
                    changed = true;
                }

                if (draggingPan && delta.sqrMagnitude > 0f)
                {
                    Vector3 pan = (-targetCamera.transform.right * delta.x - targetCamera.transform.up * delta.y) * panSensitivity;
                    MoveWithCollision(pan);
                    changed = true;
                }

                if (!pointerOverUi)
                {
                    float scroll = mouse.scroll.ReadValue().y;
                    if (Mathf.Abs(scroll) > 0.01f)
                    {
                        float step = Mathf.Sign(scroll) * wheelDollySpeed;
                        MoveWithCollision(targetCamera.transform.forward * step);
                        changed = true;
                    }
                }
            }

            if (kb != null && !typing)
            {
                float moveH = (kb.dKey.isPressed ? 1f : 0f) - (kb.aKey.isPressed ? 1f : 0f);
                float moveV = (kb.wKey.isPressed ? 1f : 0f) - (kb.sKey.isPressed ? 1f : 0f);
                float moveY = 0f;
                if (mode == PrismCameraMode.Photo)
                    moveY = (kb.eKey.isPressed ? 1f : 0f) - (kb.qKey.isPressed ? 1f : 0f);

                if (Mathf.Abs(moveH) > 0.01f || Mathf.Abs(moveV) > 0.01f || Mathf.Abs(moveY) > 0.01f)
                {
                    float speed = walkSpeed * (kb.leftShiftKey.isPressed || kb.rightShiftKey.isPressed ? sprintMultiplier : 1f);
                    Vector3 flatFwd = targetCamera.transform.forward;
                    flatFwd.y = 0f;
                    if (flatFwd.sqrMagnitude < 1e-4f) flatFwd = Vector3.forward;
                    flatFwd.Normalize();
                    Vector3 flatRight = targetCamera.transform.right;
                    flatRight.y = 0f;
                    if (flatRight.sqrMagnitude < 1e-4f) flatRight = Vector3.right;
                    flatRight.Normalize();

                    Vector3 deltaPos = (flatFwd * moveV + flatRight * moveH).normalized * (speed * Time.deltaTime);
                    deltaPos.y += moveY * elevateSpeed * (kb.leftShiftKey.isPressed ? 1.6f : 1f) * Time.deltaTime;
                    MoveWithCollision(deltaPos);
                    changed = true;
                }
            }

            if (changed) OnCameraChanged?.Invoke();
        }

        readonly Collider[] overlapBuffer = new Collider[16];

        void MoveWithCollision(Vector3 delta)
        {
            if (delta.sqrMagnitude < 1e-8f) return;
            Vector3 pos = targetCamera.transform.position;
            Vector3 remaining = delta;

            // Multi-iteration sphere sweep + wall slide prevents clipping through exterior walls,
            // railings, and hollow-floor blocker volumes even at corners or sprint speed.
            for (int iter = 0; iter < 3 && remaining.sqrMagnitude > 1e-8f; iter++)
            {
                float dist = remaining.magnitude;
                Vector3 dir = remaining / dist;
                if (Physics.SphereCast(pos, collisionRadius, dir, out RaycastHit hit, dist + 0.04f, collisionMask, QueryTriggerInteraction.Ignore))
                {
                    float safe = Mathf.Max(0f, hit.distance - 0.04f);
                    pos += dir * safe;
                    float leftover = Mathf.Max(0f, dist - safe);
                    remaining = Vector3.ProjectOnPlane(dir * leftover, hit.normal);
                }
                else
                {
                    pos += remaining;
                    break;
                }
            }

            pos = DepenetratePosition(ClampToBounds(pos));
            targetCamera.transform.position = ClampToBounds(pos);
        }

        Vector3 DepenetratePosition(Vector3 pos)
        {
            int count = Physics.OverlapSphereNonAlloc(pos, collisionRadius, overlapBuffer, collisionMask, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < count; i++)
            {
                var col = overlapBuffer[i];
                if (!col || col.isTrigger) continue;
                // Only push out against convex or Box/Capsule/Sphere colliders cleanly
                if (col is MeshCollider mc && !mc.convex) continue;
                Vector3 closest = col.ClosestPoint(pos);
                Vector3 away = pos - closest;
                float d = away.magnitude;
                if (d < collisionRadius && d > 1e-5f)
                    pos += (away / d) * (collisionRadius - d + 0.01f);
            }
            return pos;
        }

        Vector3 ClampToBounds(Vector3 p) => new Vector3(
            Mathf.Clamp(p.x, boundsMin.x, boundsMax.x),
            Mathf.Clamp(p.y, boundsMin.y, boundsMax.y),
            Mathf.Clamp(p.z, boundsMin.z, boundsMax.z));

        void ClampCurrentPosition()
        {
            if (targetCamera) targetCamera.transform.position = ClampToBounds(targetCamera.transform.position);
        }

        void ApplyRotation()
        {
            if (!targetCamera) return;
            targetCamera.transform.rotation = Quaternion.Euler(Pitch, Yaw, Roll);
        }

        void SyncEulerFromTransform()
        {
            if (!targetCamera) return;
            Vector3 e = targetCamera.transform.eulerAngles;
            Yaw = e.y;
            Pitch = e.x > 180f ? e.x - 360f : e.x;
            Roll = e.z > 180f ? e.z - 360f : e.z;
        }

        static Transform FindHeadTransform(Transform root)
        {
            foreach (var t in root.GetComponentsInChildren<Transform>(true))
                if (t.name.Equals("Head", StringComparison.OrdinalIgnoreCase)) return t;
            return null;
        }

        public static bool IsTypingInInputField()
        {
            var es = EventSystem.current;
            if (!es || !es.currentSelectedGameObject) return false;
            var input = es.currentSelectedGameObject.GetComponent<InputField>();
            return input && input.isFocused;
        }
    }
}
