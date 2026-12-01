"""Loader and real-measurement query utilities for Step 1 PRISM Drama Catalogs."""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_CATALOG_DIR = Path(r"D:\283_World\docs\drama_catalog_v1")
DEFAULT_SCHEMA_PATH = Path(r"D:\283_World\docs\prism_drama_script.schema.json")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_json(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return "sha256_" + hashlib.sha256(raw).hexdigest()


def eval_unity_curve(curve_obj: Optional[Dict[str, Any]], t: float) -> float:
    """Evaluate a Unity serialized AnimationCurve (cubic Hermite) at time t (in frames)."""
    if not curve_obj:
        return 0.0
    keys = curve_obj.get("m_Curve") or []
    if not keys:
        return 0.0
    if t <= keys[0]["time"]:
        return float(keys[0]["value"])
    if t >= keys[-1]["time"]:
        return float(keys[-1]["value"])
    for i in range(len(keys) - 1):
        k0, k1 = keys[i], keys[i + 1]
        t0, t1 = float(k0["time"]), float(k1["time"])
        if t0 <= t <= t1:
            dt = t1 - t0
            if dt <= 1e-6:
                return float(k1["value"])
            u = (t - t0) / dt
            u2 = u * u
            u3 = u2 * u
            h00 = 2.0 * u3 - 3.0 * u2 + 1.0
            h10 = u3 - 2.0 * u2 + u
            h01 = -2.0 * u3 + 3.0 * u2
            h11 = u3 - u2
            m0 = float(k0.get("outSlope", 0.0)) * dt
            m1 = float(k1.get("inSlope", 0.0)) * dt
            return h00 * float(k0["value"]) + h10 * m0 + h01 * float(k1["value"]) + h11 * m1
    return float(keys[-1]["value"])


class DramaCatalog:
    """Immutable view of a Step 1 verified scene + action + face/rig catalog snapshot."""

    def __init__(self, catalog_dir: Path = DEFAULT_CATALOG_DIR, schema_path: Path = DEFAULT_SCHEMA_PATH):
        self.catalog_dir = Path(catalog_dir)
        self.schema_path = Path(schema_path)
        self.schema = json.loads(self.schema_path.read_text(encoding="utf-8"))
        self.scene = json.loads((self.catalog_dir / "scene_office_0001_0101.catalog.json").read_text(encoding="utf-8"))
        self.actions_doc = json.loads((self.catalog_dir / "actions_v1.catalog.json").read_text(encoding="utf-8"))
        self.face_rig = json.loads((self.catalog_dir / "face_and_rig_v1.catalog.json").read_text(encoding="utf-8"))

        self.joint_snapshot = sha256_json({
            "scene": self.scene["snapshot"],
            "actions": self.actions_doc["snapshot"],
            "faceAndRig": self.face_rig["snapshot"],
        })

        self.anchors: Dict[str, Dict[str, Any]] = {a["key"]: a for a in self.scene.get("anchors", [])}
        self.cameras: Dict[str, Dict[str, Any]] = {c["key"]: c for c in self.scene.get("cameras", [])}
        self.toggleable_props: set[str] = set(self.scene.get("toggleableProps", ["Office_pdesk"]))
        self.scene_points: Dict[str, List[float]] = {
            p["key"]: p["position"] for p in self.scene.get("scenePoints", [])
        }
        if not self.scene_points:
            g = float(self.scene["floor"]["bounds"]["max"][1])
            self.scene_points = {
                "window_center": [0.35, g + 1.55, -3.05],
                "sofa_center": [0.10, g + 0.90, -1.60],
                "fridge_side": [-1.80, g + 1.35, -1.80],
                "room_center": [0.56, g + 1.30, 0.45],
            }
        self.lighting_presets: Dict[str, List[str]] = self.scene.get("lightingPresets") or {
            "morning": ["office_day"],
            "day": ["office_day"],
            "dusk": ["office_evening"],
            "night": ["office_night_on", "office_night_off"],
        }

        self.rigs: Dict[Tuple[str, str], Dict[str, Any]] = {
            (str(r["character"]), str(r["costume"])): r for r in self.face_rig.get("rigs", [])
        }
        self.faceacts: Dict[str, Dict[str, Any]] = {
            f["actionID"]: f for f in self.face_rig.get("faceacts", [])
        }
        self.presets: Dict[str, Dict[str, Any]] = self.face_rig.get("presets", {})
        # Step 1 visual eye-preset signoff whitelist (Preset_LittleSmile_25 explicitly excluded)
        self.default_expression_whitelist = {"Preset_Reset_00", "Preset_Smile_00"}

        self.clips: Dict[str, Dict[str, Any]] = self.actions_doc.get("clips", {})
        self.actions_by_key_char: Dict[Tuple[str, Optional[str]], Dict[str, Any]] = {}
        for act in self.actions_doc.get("actions", []):
            ch = str(act["character"]) if "character" in act and act["character"] is not None else None
            self.actions_by_key_char[(act["key"], ch)] = act

        self._trace_cache: Dict[Tuple[str, str], List[List[float]]] = {}
        self.obstacles: List[Dict[str, Any]] = self._build_solid_obstacles()

    def _build_solid_obstacles(self) -> List[Dict[str, Any]]:
        """Extract real 3D solid furniture/structure AABBs overlapping standing height slab."""
        ground = float(self.scene["floor"]["bounds"]["max"][1])
        obs: List[Dict[str, Any]] = []
        # Multi-island decorative combined meshes or room-enclosing shells whose single AABB spans open room
        skip_suffixes = ("/floor", "/Office_Living_floor", "/Office_Kitchen_floor", "/prop/Pot")
        for r in self.scene.get("renderers", []):
            if not r.get("active"):
                continue
            path = r["path"]
            if any(path.endswith(s) for s in skip_suffixes):
                continue
            mn, mx = r["bounds"]["min"], r["bounds"]["max"]
            dx, dy, dz = mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]
            # Exclude floor-level carpets/rugs (<4cm), ceiling fixtures (>1.85m), and room-wide outer wall shells
            if mx[1] < ground + 0.04 or mn[1] > ground + 1.85:
                continue
            if dx > 4.2 or dz > 4.2:
                continue
            # Exclude thin wall-only meshes outside living/kitchen footprint
            if mx[0] < -2.7 or mn[0] > 4.0 or mx[2] < -3.3 or mn[2] > 3.8:
                continue
            short_name = path.replace("DioramaBackground_0001_0101/BgModel_3350/", "")
            obs.append({
                "path": path,
                "short": short_name,
                "min": [float(mn[0]), float(mn[1]), float(mn[2])],
                "max": [float(mx[0]), float(mx[1]), float(mx[2])],
                "propGroup": "Office_pdesk" if "/Office_pdesk/" in path else None,
            })
        return obs

    def get_rig(self, character: str, costume: str) -> Optional[Dict[str, Any]]:
        return self.rigs.get((str(character), str(costume)))

    def get_action(self, key: str, character: str) -> Optional[Dict[str, Any]]:
        return self.actions_by_key_char.get((key, str(character))) or self.actions_by_key_char.get((key, None))

    def get_clip_rig(self, clip_key: str, character: str) -> Optional[Dict[str, Any]]:
        clip = self.clips.get(clip_key)
        if not clip:
            return None
        for rm in clip.get("rigMeasurements", []):
            if str(rm["character"]) == str(character):
                return rm
        return None

    def get_trace(self, clip_key: str, character: str) -> List[List[float]]:
        cache_key = (clip_key, str(character))
        if cache_key in self._trace_cache:
            return self._trace_cache[cache_key]
        rm = self.get_clip_rig(clip_key, character)
        if not rm:
            raise KeyError(f"Missing rig measurement for {clip_key} / chara {character}")
        trace_path = self.catalog_dir / rm["trace"]
        actual_sha = sha256_file(trace_path)
        if actual_sha != rm["traceSha256"]:
            raise ValueError(f"Trace SHA-256 mismatch for {trace_path}: {actual_sha} != {rm['traceSha256']}")
        with gzip.open(trace_path, "rt", encoding="utf-8") as f:
            rows = json.load(f)
        self._trace_cache[cache_key] = rows
        return rows

    def resolve_facing_yaw_deg(self, anchor_key: str, facing_key: str, actor_positions: Dict[str, Tuple[float, float]]) -> Optional[float]:
        """Resolve semantic facing key into world yaw degrees (0 deg = +Z, +90 deg = +X)."""
        if facing_key.startswith("yaw_"):
            try:
                return float(facing_key[4:])
            except ValueError:
                return None
        anchor = self.anchors.get(anchor_key)
        if facing_key == "default" and anchor:
            fx, _, fz = anchor["facing"]
            return math.degrees(math.atan2(fx, fz))
        if facing_key == "toward_listener" and "listener_mark" in self.anchors and anchor:
            ax, _, az = anchor["feet"]
            bx, _, bz = self.anchors["listener_mark"]["feet"]
            return math.degrees(math.atan2(bx - ax, bz - az))
        if facing_key == "toward_greeter" and "greet_mark" in self.anchors and anchor:
            ax, _, az = anchor["feet"]
            bx, _, bz = self.anchors["greet_mark"]["feet"]
            return math.degrees(math.atan2(bx - ax, bz - az))
        if facing_key == "toward_camera":
            cam = self.cameras.get("living_window_front") or next(iter(self.cameras.values()), None)
            if cam and anchor:
                ax, _, az = anchor["feet"]
                cx, _, cz = cam["position"]
                return math.degrees(math.atan2(cx - ax, cz - az))
        if facing_key.startswith("toward_"):
            target_id = facing_key[7:]
            if target_id in self.anchors and anchor:
                ax, _, az = anchor["feet"]
                bx, _, bz = self.anchors[target_id]["feet"]
                return math.degrees(math.atan2(bx - ax, bz - az))
            if target_id in actor_positions and anchor:
                ax, _, az = anchor["feet"]
                bx, bz = actor_positions[target_id]
                return math.degrees(math.atan2(bx - ax, bz - az))
        if facing_key in ("pos_x", "east"):
            return 90.0
        if facing_key in ("neg_x", "west"):
            return -90.0
        if facing_key in ("pos_z", "north"):
            return 0.0
        if facing_key in ("neg_z", "south"):
            return 180.0
        return None
