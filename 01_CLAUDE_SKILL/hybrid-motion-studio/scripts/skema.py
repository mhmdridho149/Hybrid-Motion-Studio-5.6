"""Validator JSON Schema mini: mendukung subset schema scene_plan v5.4 dan kompatibilitas v3/v4/5.2/5.3."""
import json, re
from pathlib import Path
SKEMA = Path(__file__).with_name("scene_plan.schema.json")
TIPE = {"object": dict, "array": list, "string": str, "boolean": bool, "number": (int, float), "integer": int}

def periksa(v, s=None, di="plan"):
    s = json.loads(SKEMA.read_text(encoding="utf-8")) if s is None else s
    t = s.get("type")
    if t and (not isinstance(v, TIPE[t]) or (isinstance(v, bool) and t != "boolean")):
        return [f"{di}: harus bertipe {t}"]
    e = []
    if "enum" in s and v not in s["enum"]: e.append(f"{di}: '{v}' bukan salah satu {s['enum']}")
    if "pattern" in s and isinstance(v, str) and not re.search(s["pattern"], v): e.append(f"{di}: format tidak sesuai")
    if isinstance(v, str):
        if len(v) < s.get("minLength", 0): e.append(f"{di}: terlalu pendek (minimal {s['minLength']} karakter)")
        if len(v) > s.get("maxLength", 10**9): e.append(f"{di}: terlalu panjang (maksimal {s['maxLength']} karakter)")
    if t in ("number", "integer"):
        if v != v or v in (float("inf"), float("-inf")): e.append(f"{di}: angka tidak sah")
        if t == "integer" and isinstance(v, bool): e.append(f"{di}: harus bilangan bulat")
        if "minimum" in s and v < s["minimum"]: e.append(f"{di}: minimal {s['minimum']}")
        if "maximum" in s and v > s["maximum"]: e.append(f"{di}: maksimal {s['maximum']}")
    if t == "array":
        if len(v) < s.get("minItems", 0) or len(v) > s.get("maxItems", 10**6): e.append(f"{di}: jumlah item di luar batas")
        for i, x in enumerate(v): e += periksa(x, s.get("items", {}), f"{di}[{i}]")
    if t == "object":
        e += [f"{di}: kolom wajib hilang: {k}" for k in s.get("required", []) if k not in v]
        for k, x in v.items():
            if k in s.get("properties", {}): e += periksa(x, s["properties"][k], f"{di}.{k}")
            elif s.get("additionalProperties") is False: e.append(f"{di}: kolom tidak dikenal: {k}")
    return e
