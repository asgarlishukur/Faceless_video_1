"""scenes.json: JSON Schema (structure) + semantic validation (catalog, anchors, cast, claims)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import jsonschema

from .render import catalog as C
from .text_norm import norm_token, tokenize

CATALOG_3D = json.loads((Path(__file__).resolve().parents[1] / "render3d" / "catalog.json").read_text(encoding="utf-8"))


def _either(two_d, three_d) -> list:
    """Names of both styles; validate() then checks the ones of the episode's own style."""
    return list(dict.fromkeys([*two_d, *three_d]))


POSES, EXPRESSIONS = _either(C.POSES, CATALOG_3D["poses"]), _either(C.EXPRESSIONS, CATALOG_3D["expressions"])

ANCHOR = {
    "type": "object",
    "properties": {
        "word": {"type": "string"},
        "phrase": {"type": "string"},
        "occurrence": {"type": "integer", "minimum": 1},
        "edge": {"enum": ["start", "end"]},
        "time": {"anyOf": [{"type": "number", "minimum": 0}, {"enum": ["start", "end"]}]},
        "offset": {"type": "number"},
    },
    "additionalProperties": False,
}

SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "scenes.json",
    "type": "object",
    "required": ["schema_version", "episode_id", "language", "cast", "scenes"],
    "properties": {
        "schema_version": {"const": "1.0"},
        "episode_id": {"type": "string", "pattern": "^[a-z0-9][a-z0-9-]{2,60}$"},
        "language": {"type": "string"},
        "title": {"type": "string"},
        "question": {"type": "string"},
        "lexicon": {"type": "object", "additionalProperties": {"type": "string"}},
        "style": {"enum": ["2d", "3d"]},  # renderer: 3d = render3d/ (three.js puppets), 2d = studio/render (paper cut-outs)
        "theme": {"enum": ["neon80s", "paper"]},
        "shorts": {"type": "array", "maxItems": 5, "items": {"type": "object", "required": ["start_scene"],
                   "properties": {"start_scene": {"type": "string"}, "end_scene": {"type": "string"},
                                  "title": {"type": "string"}}}},
        "palette": {"type": "object", "additionalProperties": {"type": "string", "pattern": "^#[0-9A-Fa-f]{6}$"}},
        "cast": {
            "type": "object",
            "additionalProperties": {
                "type": "object",
                "required": ["name", "look"],
                "properties": {"name": {"type": "string"}, "look": {"type": "object"}, "asset": {"type": "string"}},
            },
        },
        "sources": {
            "type": "array",
            "items": {"type": "object", "required": ["id", "url", "title"],
                      "properties": {"id": {"type": "string"}, "url": {"type": "string"}, "title": {"type": "string"},
                                     "license": {"type": "string"}, "accessed": {"type": "string"}}},
        },
        "claims": {
            "type": "array",
            "items": {"type": "object", "required": ["id", "text", "sources", "scenes"],
                      "properties": {"id": {"type": "string"}, "text": {"type": "string"},
                                     "sources": {"type": "array", "items": {"type": "string"}, "minItems": 1},
                                     "scenes": {"type": "array", "items": {"type": "string"}, "minItems": 1}}},
        },
        "scenes": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": ["id", "background", "narration", "elements", "actions"],
                "properties": {
                    "id": {"type": "string", "pattern": "^[a-z0-9_]+$"},
                    "purpose": {"type": "string"},
                    "chapter": {"type": "string"},
                    "background": {"type": "object", "required": ["type"],
                                   "properties": {"type": {"enum": _either(C.BACKGROUNDS, CATALOG_3D["places"])}, "params": {"type": "object"}}},
                    "narration": {"type": "object", "required": ["text"],
                                  "properties": {"text": {"type": "string", "minLength": 1}, "say": {"type": "string"},
                                                 "voice": {"enum": ["hero", "reporter"]}}},
                    "transition_in": {"enum": C.TRANSITIONS},
                    "pace": {"enum": ["fast", "calm"]},
                    "auto_shots": {"type": "boolean"},
                    "camera": {"type": "object", "properties": {"zoom": {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2},
                                                                "focus": {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2}}},
                    "hold": {"type": "number", "minimum": 0, "maximum": 6},
                    "elements": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["id", "kind"],
                            "properties": {
                                "id": {"type": "string"}, "kind": {"enum": list(C.ELEMENT_KINDS)},
                                "ref": {"type": "string"}, "text": {"type": "string"}, "style": {"enum": _either(C.TEXT_STYLES, CATALOG_3D["text_styles"])},
                                "x": {"type": "number"}, "y": {"type": "number"}, "scale": {"type": "number", "minimum": 0.1, "maximum": 4},
                                "visible": {"type": "boolean"}, "facing": {"enum": ["left", "right"]}, "speaker": {"type": "boolean"},
                                "pose": {"enum": POSES}, "expression": {"enum": EXPRESSIONS}, "state": {"type": "string"},
                                "layer": {"enum": ["world", "ui"]}, "params": {"type": "object"},
                            },
                            "additionalProperties": False,
                        },
                    },
                    "actions": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["do", "target", "at"],
                            "properties": {"do": {"enum": list(C.ACTIONS)}, "target": {"type": "string"}, "at": ANCHOR,
                                           "params": {"type": "object"}, "sfx": {"anyOf": [{"type": "boolean"}, {"enum": C.SFX}]}},
                            "additionalProperties": False,
                        },
                    },
                },
                "additionalProperties": False,
            },
        },
    },
}


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def find_anchor_token(tokens, at: dict) -> tuple[int, int] | None:
    """Return (first_token_idx, last_token_idx) for a word/phrase anchor."""
    occ = at.get("occurrence", 1)
    if "word" in at:
        target = [norm_token(t.text) for t in tokenize(at["word"])] or [norm_token(at["word"])]
    elif "phrase" in at:
        target = [norm_token(t.text) for t in tokenize(at["phrase"])]
    else:
        return None
    norms = [t.norm for t in tokens]
    seen = 0
    for i in range(len(norms) - len(target) + 1):
        window = norms[i:i + len(target)]
        # prefix match on the last word lets "köçdük" match "köçdük." and suffixes like "atam"/"atamın" stay strict
        if window == target:
            seen += 1
            if seen == occ:
                return i, i + len(target) - 1
    return None


def _check_param(name, spec, value, where, rep):
    if isinstance(spec, list):
        if value not in spec:
            rep.errors.append(f"{where}: param `{name}`={value!r} not in {spec}")
    elif spec == "number" and not isinstance(value, (int, float)):
        rep.errors.append(f"{where}: param `{name}` must be a number")
    elif spec == "pair" and not (isinstance(value, list) and len(value) == 2):
        rep.errors.append(f"{where}: param `{name}` must be [a, b]")
    elif spec == "sfx" and value not in C.SFX:
        rep.errors.append(f"{where}: unknown sfx {value!r}")


def _check_2d_names(doc: dict, rep: ValidationReport):
    for s in doc["scenes"]:
        if s["background"]["type"] not in C.BACKGROUNDS:
            rep.errors.append(f"{s['id']}: background {s['background']['type']!r} exists only in the 3D style (add \"style\": \"3d\")")
        for el in s["elements"]:
            for key, names in (("style", C.TEXT_STYLES), ("pose", C.POSES), ("expression", C.EXPRESSIONS)):
                if el.get(key) and el[key] not in names:
                    rep.errors.append(f"{s['id']}/{el['id']}: {key} {el[key]!r} not in {names}")
        for i, a in enumerate(s["actions"]):
            for key, names in (("pose", C.POSES), ("expression", C.EXPRESSIONS)):
                if a["do"] == key and (a.get("params") or {}).get(key) not in names:
                    rep.errors.append(f"{s['id']}/actions[{i}] {key}: param `{key}`={(a.get('params') or {}).get(key)!r} not in {names}")


def validate(doc: dict, assets_ok=None) -> ValidationReport:
    rep = ValidationReport()
    v = jsonschema.Draft202012Validator(SCHEMA)
    for e in sorted(v.iter_errors(doc), key=lambda e: list(e.path)):
        rep.errors.append(f"schema: /{'/'.join(map(str, e.path))}: {e.message}")
    if rep.errors:
        return rep
    cast = doc["cast"]
    three_d = doc.get("style") == "3d"
    if three_d:
        from .render.three_d import check

        rep.errors += check(doc)
    else:
        _check_2d_names(doc, rep)
    scene_ids = set()
    for s in doc["scenes"]:
        sid = s["id"]
        if sid in scene_ids:
            rep.errors.append(f"{sid}: duplicate scene id")
        scene_ids.add(sid)
        tokens = tokenize(s["narration"]["text"])
        if not tokens:
            rep.errors.append(f"{sid}: narration has no words")
        els = {}
        for el in s["elements"]:
            if el["id"] in els:
                rep.errors.append(f"{sid}: duplicate element id {el['id']}")
            els[el["id"]] = el
            if el["kind"] == "character" and el.get("ref") not in cast:
                rep.errors.append(f"{sid}/{el['id']}: character ref {el.get('ref')!r} not in cast")
            if not three_d and el["kind"] == "prop" and el.get("ref") not in C.PROPS:
                rep.errors.append(f"{sid}/{el['id']}: prop {el.get('ref')!r} not in catalog {list(C.PROPS)}")
            if el["kind"] == "text" and not el.get("text"):
                rep.errors.append(f"{sid}/{el['id']}: text element without text")
            if el["kind"] == "map" and s["background"]["type"] != "map":
                rep.warnings.append(f"{sid}: map element on non-map background")
        if s["background"]["type"] == "map" and not any(e["kind"] == "map" for e in s["elements"]):
            rep.errors.append(f"{sid}: map background needs a map element")
        pins = set()
        for i, a in enumerate(s["actions"]):
            where = f"{sid}/actions[{i}] {a['do']}"
            spec = C.ACTIONS[a["do"]]
            tgt = a["target"]
            kind = "camera" if tgt == "camera" else "audio" if tgt == "audio" else els.get(tgt, {}).get("kind")
            if kind is None:
                rep.errors.append(f"{where}: unknown target {tgt!r}")
            elif kind not in spec["kinds"]:
                rep.errors.append(f"{where}: cannot apply to {kind}")
            for pname, pval in (a.get("params") or {}).items():
                if pname not in spec["params"]:
                    rep.errors.append(f"{where}: unsupported param {pname!r}")
                elif pname not in ("pose", "expression"):  # names are checked per style
                    _check_param(pname, spec["params"][pname], pval, where, rep)
            if not three_d and a["do"] == "set_state" and kind == "prop":
                states = C.PROPS[els[tgt]["ref"]]["states"]
                if (a.get("params") or {}).get("state") not in states:
                    rep.errors.append(f"{where}: prop {els[tgt]['ref']} has states {states}")
            if a["do"] == "map_pin":
                p = a.get("params") or {}
                for req in ("pin", "lon", "lat", "label"):
                    if req not in p:
                        rep.errors.append(f"{where}: map_pin needs `{req}`")
                pins.add(p.get("pin"))
            if a["do"] == "map_route":
                p = a.get("params") or {}
                for req in ("from", "to"):
                    if p.get(req) not in pins:
                        rep.errors.append(f"{where}: route {req} pin {p.get(req)!r} not dropped earlier")
            if a["do"] == "score_set" and "score" not in (a.get("params") or {}):
                rep.errors.append(f"{where}: score_set needs score")
            at = a["at"]
            keys = [k for k in ("word", "phrase", "time") if k in at]
            if len(keys) != 1:
                rep.errors.append(f"{where}: anchor needs exactly one of word/phrase/time")
            elif keys[0] in ("word", "phrase") and find_anchor_token(tokens, at) is None:
                rep.errors.append(f"{where}: anchor {at} not found in narration of {sid}")
            elif keys[0] in ("word", "phrase") and "occurrence" not in at and find_anchor_token(tokens, {**at, "occurrence": 2}):
                rep.warnings.append(f"{where}: anchor {at} occurs more than once in {sid}; add `occurrence` (using the first)")
    for c in doc.get("claims", []):
        src_ids = {s["id"] for s in doc.get("sources", [])}
        for sref in c["sources"]:
            if sref not in src_ids:
                rep.errors.append(f"claim {c['id']}: unknown source {sref}")
        for sc in c["scenes"]:
            if sc not in scene_ids:
                rep.errors.append(f"claim {c['id']}: unknown scene {sc}")
    if not doc.get("claims"):
        rep.warnings.append("no claims/sources listed: facts are not traceable")
    return rep


def load_and_validate(path: Path) -> tuple[dict, ValidationReport]:
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    return doc, validate(doc)


def export_schema(path: Path) -> None:
    path.write_text(json.dumps(SCHEMA, indent=2, ensure_ascii=False), encoding="utf-8")
