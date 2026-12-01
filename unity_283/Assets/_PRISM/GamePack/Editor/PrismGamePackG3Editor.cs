using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace Prism283.GamePack.Editor
{
    [InitializeOnLoad]
    public static class PrismGamePackG3Editor
    {
        const string SceneDir = "Assets/_PRISM/GamePack/Scenes/";
        const string SourceScene = SceneDir + "G0_RuntimeWardrobeProbe.unity";
        public const string PlayableScenePath = SceneDir + "283World_Playable_v01.unity";

        const string PendingKey = "Prism.G3.Pending";
        const string ExitKey = "Prism.G3.Exit";
        const string StartedKey = "Prism.G3.Started";

        static PrismGamePackG3Editor()
        {
            EditorApplication.update += WatchPlayMode;
            EditorApplication.playModeStateChanged += OnPlayModeStateChanged;
        }

        [MenuItem("PRISM/GamePack/G3 - Build 283World_Playable_v01 Scene")]
        public static void BuildPlayableSceneMenu()
        {
            BuildPlayableScene();
            Debug.Log("[G3] Built clean playable scene: " + PlayableScenePath);
        }

        public static Scene BuildPlayableScene()
        {
            // Clone from verified G0_RuntimeWardrobeProbe (contains 0010 Office + PRISM lighting)
            // without modifying any sealed Conversation A/B scenes.
            var scene = EditorSceneManager.OpenScene(SourceScene, OpenSceneMode.Single);

            // Remove G0/G2 probes if present
            foreach (var p0 in Object.FindObjectsByType<PrismG0PlayModeProbe>(FindObjectsSortMode.None))
                Object.DestroyImmediate(p0.gameObject);
            foreach (var p2 in Object.FindObjectsByType<PrismG2PlayModeProbe>(FindObjectsSortMode.None))
                Object.DestroyImmediate(p2.gameObject);

            var office = GameObject.Find("DioramaBackground_0001_0101");
            if (!office) throw new InvalidOperationException("Missing DioramaBackground_0001_0101 in source scene.");

            // Add physical MeshColliders to room walls & floors so roam camera never clips outside the room
            foreach (var mf in office.GetComponentsInChildren<MeshFilter>(true))
            {
                if (!mf.sharedMesh) continue;
                string n = mf.name;
                if (n.Equals("wall", StringComparison.OrdinalIgnoreCase) ||
                    n.Equals("Office_Kitchen_wall", StringComparison.OrdinalIgnoreCase) ||
                    n.Equals("floor", StringComparison.OrdinalIgnoreCase) ||
                    n.Equals("Office_Kitchen_floor", StringComparison.OrdinalIgnoreCase))
                {
                    if (!mf.gameObject.GetComponent<Collider>())
                    {
                        var mc = mf.gameObject.AddComponent<MeshCollider>();
                        mc.sharedMesh = mf.sharedMesh;
                    }
                }
            }

            // Standard 283 World Location Container + G4 Hot-Plug Slots
            var worldRoot = new GameObject("283World_Locations");
            office.transform.SetParent(worldRoot.transform, true);

            GameObject MakeHotPlugSlot(string goName)
            {
                var slot = new GameObject(goName);
                slot.transform.SetParent(worldRoot.transform, false);
                slot.SetActive(false);
                return slot;
            }

            var slotMeeting2F = MakeHotPlugSlot("HotPlug_Meeting_2F");
            var slotGate1FNorth = MakeHotPlugSlot("HotPlug_Entrance_1F_North");
            var slotPorch1FSW = MakeHotPlugSlot("HotPlug_Porch_1F_SW");
            var slotStreetCorner = MakeHotPlugSlot("HotPlug_Street_Corner");
            var slotRooftopRF = MakeHotPlugSlot("HotPlug_Rooftop_RF");

            var registry = worldRoot.AddComponent<PrismWorldLocationRegistry>();
            registry.locations = new List<PrismWorldLocation>
            {
                new PrismWorldLocation
                {
                    id = "office_2f",
                    displayName = "2F 大办公室 (0010)",
                    zoneTag = "2F 室内",
                    isAvailable = true,
                    unavailableReason = "",
                    sceneRoot = office,
                    boundsMin = new Vector3(-4.80f, 0.35f, -2.85f),
                    boundsMax = new Vector3(3.50f, 2.40f, 3.35f),
                    defaultCameraPosition = new Vector3(1.42f, 1.38f, 0.35f),
                    defaultCameraYaw = -114f,
                    defaultCameraPitch = 9f,
                    defaultAnchorId = "office_center_stand",
                    anchors = new List<PrismPoseAnchor>
                    {
                        new PrismPoseAnchor
                        {
                            id = "office_center_stand",
                            displayName = "客厅中央",
                            isSeated = false,
                            position = new Vector3(-0.65f, -0.001f, -0.25f),
                            yaw = 84f,
                            floorY = -0.001f,
                            seatCushionTopY = 0f,
                            defaultCameraOffset = new Vector3(0.42f, 1.38f, 2.08f),
                            defaultLookHeight = 0.96f
                        },
                        new PrismPoseAnchor
                        {
                            id = "office_sofa_main",
                            displayName = "沙发中座",
                            isSeated = true,
                            // Measured sofa_fabric4 main cushion: topY=0.379, backrest Z=-2.16, front lip Z=-1.65, pillow-free X=+0.15
                            position = new Vector3(0.15f, -0.001f, -1.90f),
                            yaw = 0f,
                            floorY = -0.001f,
                            seatCushionTopY = 0.379f,
                            seatBaseHeightRef = 0.39f,
                            defaultCameraOffset = new Vector3(1.35f, 1.18f, 1.68f),
                            defaultLookHeight = 0.74f
                        },
                        new PrismPoseAnchor
                        {
                            id = "office_sofa_wing",
                            displayName = "沙发侧翼",
                            isSeated = true,
                            // Measured L-sofa west wing: cushion topY=0.379 at X=-0.72, Z=-1.26 facing +X
                            position = new Vector3(-0.72f, -0.001f, -1.26f),
                            yaw = 90f,
                            floorY = -0.001f,
                            seatCushionTopY = 0.379f,
                            seatBaseHeightRef = 0.39f,
                            defaultCameraOffset = new Vector3(0.95f, 1.18f, 1.75f),
                            defaultLookHeight = 0.74f
                        },
                        new PrismPoseAnchor
                        {
                            id = "office_pdesk_chair",
                            displayName = "制作人办公椅",
                            isSeated = true,
                            // Measured Pdesk_chair: center=(0.504, 3.083), seat topY=0.518, backrest Z=3.27, facing -Z
                            position = new Vector3(0.504f, -0.001f, 3.02f),
                            yaw = 180f,
                            floorY = -0.001f,
                            seatCushionTopY = 0.518f,
                            seatBaseHeightRef = 0.39f,
                            defaultCameraOffset = new Vector3(1.05f, 1.28f, 1.85f),
                            defaultLookHeight = 0.88f
                        },
                        new PrismPoseAnchor
                        {
                            id = "office_kitchen_stand",
                            displayName = "茶水间台面",
                            isSeated = false,
                            // Measured Office_Kitchen_floor: X=-5.17..-1.78, open beside kitchen island wood2
                            position = new Vector3(-2.35f, -0.001f, -0.75f),
                            yaw = 90f,
                            floorY = -0.001f,
                            seatCushionTopY = 0f,
                            defaultCameraOffset = new Vector3(0.35f, 1.38f, 1.95f),
                            defaultLookHeight = 0.96f
                        },
                        new PrismPoseAnchor
                        {
                            id = "office_window_stand",
                            displayName = "窗边日光位",
                            isSeated = false,
                            // Measured windowfream_wood Z=-3.10, furniture_wood3 Z=-2.75, clear sunlit floor at X=1.65, Z=-2.18
                            position = new Vector3(1.65f, -0.001f, -2.18f),
                            yaw = 15f,
                            floorY = -0.001f,
                            seatCushionTopY = 0f,
                            defaultCameraOffset = new Vector3(0.45f, 1.38f, 2.05f),
                            defaultLookHeight = 0.96f
                        }
                    }
                },
                // Standard G4 Hot-Plug Exterior / Building Slots (auto-unlock when meshes are added in G4)
                CreateG4Slot("meeting_2f", "2F 会议室", "2F 室内", slotMeeting2F),
                CreateG4Slot("entrance_1f_north", "1F 北门禁", "1F 入口", slotGate1FNorth),
                CreateG4Slot("porch_1f_sw", "1F 西南门廊", "1F 外景", slotPorch1FSW),
                CreateG4Slot("street_corner", "楼下街角", "街道外景", slotStreetCorner),
                CreateG4Slot("rooftop_rf", "天台 RF", "天台外景", slotRooftopRF)
            };

            // Configure Main Camera + Dual-Mode Camera Controller
            var cam = Camera.main ?? Object.FindFirstObjectByType<Camera>();
            if (!cam) throw new InvalidOperationException("No camera found in source scene.");
            cam.name = "283World Main Camera";
            cam.tag = "MainCamera";
            cam.clearFlags = CameraClearFlags.Skybox;
            cam.fieldOfView = 42f;
            var camCtrl = cam.GetComponent<PrismCameraController>() ?? cam.gameObject.AddComponent<PrismCameraController>();
            camCtrl.targetCamera = cam;

            var globals = Object.FindFirstObjectByType<PrismCharacterGlobalManager>();
            if (!globals) throw new InvalidOperationException("Missing PrismCharacterGlobalManager in source scene.");

            // Create Playable World Session + Collapsible UGUI Controller
            var appGo = new GameObject("283World_PlayableApp");
            var session = appGo.AddComponent<PrismWorldSession>();
            session.initialCharacterId = 18;
            session.initialAnchorId = "office_center_stand";
            session.iconCacheCapacity = 48;
            session.autoInitializeOnStart = true;
            session.locationRegistry = registry;
            session.cameraController = camCtrl;
            session.globalManager = globals;
            session.mainCamera = cam;

            var ui = appGo.AddComponent<PrismWorldUiController>();
            ui.session = session;

            if (!EditorSceneManager.SaveScene(scene, PlayableScenePath))
                throw new IOException("Failed to save " + PlayableScenePath);

            return scene;
        }

        static PrismWorldLocation CreateG4Slot(string id, string name, string tag, GameObject slotRoot) => new PrismWorldLocation
        {
            id = id,
            displayName = name,
            zoneTag = tag,
            isAvailable = false,
            unavailableReason = "待 G4 接入",
            sceneRoot = slotRoot,
            boundsMin = new Vector3(-25f, 0.35f, -25f),
            boundsMax = new Vector3(25f, 18f, 25f),
            defaultAnchorId = id + "_default",
            anchors = new List<PrismPoseAnchor>
            {
                new PrismPoseAnchor
                {
                    id = id + "_default",
                    displayName = name + " 起点",
                    isSeated = false,
                    position = Vector3.zero,
                    yaw = 0f,
                    floorY = 0f
                }
            }
        };

        [MenuItem("PRISM/GamePack/G3 - Run Playable UI & 4K PlayMode Verification")]
        public static void RunPlayModeVerification()
        {
            try
            {
                // Always rebuild clean playable scene first (verifier is injected dynamically on EnteredPlayMode!)
                BuildPlayableScene();
                EditorSceneManager.OpenScene(PlayableScenePath, OpenSceneMode.Single);

                SessionState.SetBool(PendingKey, true);
                SessionState.SetInt(ExitKey, -1);
                SessionState.SetFloat(StartedKey, (float)EditorApplication.timeSinceStartup);
                EditorApplication.EnterPlaymode();
            }
            catch (Exception ex)
            {
                SessionState.SetBool(PendingKey, false);
                Debug.LogException(ex);
                if (Application.isBatchMode) EditorApplication.Exit(1);
            }
        }

        static void WatchPlayMode()
        {
            if (!SessionState.GetBool(PendingKey, false) || SessionState.GetInt(ExitKey, -1) >= 0) return;
            bool timedOut = EditorApplication.timeSinceStartup - SessionState.GetFloat(StartedKey, 0f) > 600;
            if (timedOut)
            {
                Debug.LogError("[G3] PlayMode verification timed out.");
                End(2);
            }
            else if (EditorApplication.isPlaying && PrismG3PlayModeVerifier.Finished)
            {
                End(PrismG3PlayModeVerifier.Passed ? 0 : 1);
            }
        }

        static void End(int code)
        {
            SessionState.SetInt(ExitKey, code);
            if (EditorApplication.isPlaying) EditorApplication.ExitPlaymode();
            else Finish(code);
        }

        static void OnPlayModeStateChanged(PlayModeStateChange state)
        {
            if (state == PlayModeStateChange.EnteredPlayMode && SessionState.GetBool(PendingKey, false))
            {
                if (!Object.FindFirstObjectByType<PrismG3PlayModeVerifier>())
                    new GameObject("G3_TransientPlayModeVerifier").AddComponent<PrismG3PlayModeVerifier>();
            }
            else if (state == PlayModeStateChange.EnteredEditMode && SessionState.GetBool(PendingKey, false))
            {
                int code = SessionState.GetInt(ExitKey, 1);
                Finish(code >= 0 ? code : 1);
            }
        }

        static void Finish(int code)
        {
            SessionState.SetBool(PendingKey, false);
            if (Application.isBatchMode) EditorApplication.Exit(code);
        }
    }
}
