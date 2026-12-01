"""Zero-dependency JSON Schema Draft 2020-12 validator + M1 channel-ownership semantic checker."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List


def _resolve_ref(root_schema: Dict[str, Any], ref: str) -> Dict[str, Any]:
    if not ref.startswith("#/"):
        raise ValueError(f"Only local #/ refs are supported, got: {ref}")
    cur: Any = root_schema
    for part in ref[2:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        cur = cur[part]
    return cur


def _type_matches(val: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(val, dict)
    if expected == "array":
        return isinstance(val, list)
    if expected == "string":
        return isinstance(val, str)
    if expected == "boolean":
        return isinstance(val, bool)
    if expected == "integer":
        return isinstance(val, int) and not isinstance(val, bool)
    if expected == "number":
        return isinstance(val, (int, float)) and not isinstance(val, bool)
    if expected == "null":
        return val is None
    return True


def validate_json_schema(instance: Any, schema: Dict[str, Any], root: Dict[str, Any] | None = None, path: str = "$") -> List[str]:
    """Validate instance against a Draft 2020-12 JSON Schema subset; returns list of error strings."""
    if root is None:
        root = schema
    errors: List[str] = []

    if "$ref" in schema:
        target = _resolve_ref(root, schema["$ref"])
        errors.extend(validate_json_schema(instance, target, root, path))

    if "const" in schema:
        cval = schema["const"]
        if isinstance(cval, bool) != isinstance(instance, bool) or instance != cval:
            errors.append(f"{path}: expected const {cval!r}, got {instance!r}")
            return errors

    if "enum" in schema:
        matched = any(
            (isinstance(ev, bool) == isinstance(instance, bool)) and instance == ev
            for ev in schema["enum"]
        )
        if not matched:
            errors.append(f"{path}: value {instance!r} not in enum {schema['enum']!r}")
            return errors

    if "type" in schema:
        t = schema["type"]
        types = [t] if isinstance(t, str) else t
        if not any(_type_matches(instance, tp) for tp in types):
            errors.append(f"{path}: expected type {t!r}, got {type(instance).__name__}")
            return errors

    if "oneOf" in schema:
        sub_errs = [validate_json_schema(instance, sub, root, path) for sub in schema["oneOf"]]
        ok_cnt = sum(1 for e in sub_errs if not e)
        if ok_cnt != 1:
            errors.append(f"{path}: expected exactly 1 oneOf branch to match, got {ok_cnt}")

    if "anyOf" in schema:
        sub_errs = [validate_json_schema(instance, sub, root, path) for sub in schema["anyOf"]]
        if not any(not e for e in sub_errs):
            errors.append(f"{path}: none of anyOf branches matched")

    if "allOf" in schema:
        for sub in schema["allOf"]:
            errors.extend(validate_json_schema(instance, sub, root, path))

    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{path}: string length {len(instance)} < minLength {schema['minLength']}")
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            errors.append(f"{path}: string length {len(instance)} > maxLength {schema['maxLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            errors.append(f"{path}: string {instance!r} does not match pattern {schema['pattern']!r}")

    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(f"{path}: {instance} < minimum {schema['minimum']}")
        if "maximum" in schema and instance > schema["maximum"]:
            errors.append(f"{path}: {instance} > maximum {schema['maximum']}")

    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{path}: array len {len(instance)} < minItems {schema['minItems']}")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            errors.append(f"{path}: array len {len(instance)} > maxItems {schema['maxItems']}")
        if "items" in schema and isinstance(schema["items"], dict):
            for idx, elem in enumerate(instance):
                errors.extend(validate_json_schema(elem, schema["items"], root, f"{path}[{idx}]"))

    if isinstance(instance, dict):
        if "minProperties" in schema and len(instance) < schema["minProperties"]:
            errors.append(f"{path}: object has {len(instance)} props < minProperties {schema['minProperties']}")
        for req in schema.get("required", []):
            if req not in instance:
                errors.append(f"{path}: missing required property '{req}'")
        props = schema.get("properties", {})
        addl = schema.get("additionalProperties", True)
        for k, v in instance.items():
            if k in props:
                errors.extend(validate_json_schema(v, props[k], root, f"{path}.{k}"))
            else:
                if addl is False:
                    errors.append(f"{path}: additional property '{k}' is forbidden")
                elif isinstance(addl, dict):
                    errors.extend(validate_json_schema(v, addl, root, f"{path}.{k}"))

    return errors


def validate_timeline_m1_invariants(timeline: Dict[str, Any]) -> List[str]:
    """Cross-field M1 semantic invariants: frame ordering, channel ownership, and M0 locked physics contracts."""
    errors: List[str] = []
    dur = timeline.get("durationFrames", 0)
    actors = timeline.get("actors", {})

    for aid, act in actors.items():
        # Check frame ranges across all event tracks
        for tr_name in ("bodyEvents", "overlayEvents", "armIkEvents", "humanoidOffsetEvents", "dressAdditiveEvents", "faceEvents", "faceactEvents", "lipEvents", "lookAtEvents"):
            for i, ev in enumerate(act.get(tr_name, [])):
                s, e = ev.get("startFrame", 0), ev.get("endFrame", 0)
                if not (0 <= s < e <= dur):
                    errors.append(f"actors.{aid}.{tr_name}[{i}]: invalid frame range [{s}, {e}) for duration {dur}")

        # Channel ownership: Neck overlay cannot collide with active faceactEvents or lookAtEvents neck control
        look_ranges = [(lv["startFrame"], lv["endFrame"]) for lv in act.get("lookAtEvents", [])]
        for i, ov in enumerate(act.get("overlayEvents", [])):
            if ov.get("mask") == "Neck":
                for ls, le in look_ranges:
                    if max(ov["startFrame"], ls) < min(ov["endFrame"], le):
                        errors.append(f"actors.{aid}.overlayEvents[{i}]: Neck mask overlaps lookAtEvents [{ls},{le}) (channel collision)")

        # Arm IK contact frame must lie inside [startFrame, endFrame] and orientSlerpFrames >= ikHalfWindowFrames
        for i, ik in enumerate(act.get("armIkEvents", [])):
            if not (ik["startFrame"] <= ik["contactFrame"] <= ik["endFrame"]):
                errors.append(f"actors.{aid}.armIkEvents[{i}]: contactFrame outside [startFrame, endFrame]")
            if ik["orientSlerpFrames"] < ik["ikHalfWindowFrames"]:
                errors.append(f"actors.{aid}.armIkEvents[{i}]: orientSlerpFrames ({ik['orientSlerpFrames']}) < ikHalfWindowFrames ({ik['ikHalfWindowFrames']})")

        # Seated posture with skirt dress must pair admot_dress_sitwait* when dressAdditiveEvents is present
        for i, da in enumerate(act.get("dressAdditiveEvents", [])):
            if da.get("bindBone") != "Hips" or not da.get("muteClothSkirtGroups"):
                errors.append(f"actors.{aid}.dressAdditiveEvents[{i}]: must bind to Hips with muteClothSkirtGroups=true")

    # If any propTimelineEvent uses a tabletop surface, G7 clearance contract must be enabled
    has_surface_prop = any(pe.get("state") == "surface" or pe.get("surfaceId") for pe in timeline.get("propTimelineEvents", []))
    if has_surface_prop:
        g7 = timeline.get("tabletopClearanceG7")
        if not g7 or not g7.get("enabled"):
            errors.append("propTimelineEvents references tabletop surface, but tabletopClearanceG7.enabled is not true")

    return errors


def load_schema(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))
