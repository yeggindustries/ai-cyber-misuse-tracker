"""MITRE technique catalogs: which ATT&CK and ATLAS ids exist, and their names.

catalogs/attack-enterprise.json and catalogs/atlas.json are small extracts (id -> name) of MITRE's published
releases, committed so that validation and CI work offline. Rebuild them with

    python -m tracker catalogs --attack enterprise-attack-<version>.json --atlas ATLAS.yaml

from files you downloaded yourself (sources in catalogs/README.md). The tracker never downloads them.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

from .common import ROOT, save_json

CATALOGS = ROOT / "catalogs"
ATTACK_FILE = CATALOGS / "attack-enterprise.json"
ATLAS_FILE = CATALOGS / "atlas.json"
ATTACK_SOURCE = "https://github.com/mitre-attack/attack-stix-data (enterprise-attack)"
ATLAS_SOURCE = "https://github.com/mitre-atlas/atlas-data (dist/ATLAS.yaml)"
_ATTACK_ID = re.compile(r"^T\d{4}(\.\d{3})?$", re.ASCII)
_ATLAS_ID = re.compile(r"^AML\.T\d{4}(\.\d{3})?$", re.ASCII)


@lru_cache(maxsize=None)
def load(kind):
    """kind is 'attack' or 'atlas'. Returns the catalog dict: name, version, modified, source, techniques."""
    path = {"attack": ATTACK_FILE, "atlas": ATLAS_FILE}[kind]
    return json.loads(path.read_text(encoding="utf-8"))


def label(kind):
    c = load(kind)
    return f"{c['name']} {c['version']}"


def check(kind, tid):
    """None if tid is a current technique in the catalog, else a short reason."""
    t = load(kind)["techniques"].get(tid)
    if t is None:
        return f"not in {label(kind)}"
    if t.get("deprecated"):
        return f"deprecated or revoked in {label(kind)}"
    return None


def name(kind, tid):
    """The technique's name; a sub-technique is shown MITRE's way, as 'Parent: Sub-technique'."""
    techs = load(kind)["techniques"]
    t = techs.get(tid)
    if not t:
        return None
    parent = techs.get(tid.rsplit(".", 1)[0]) if re.search(r"\.\d{3}$", tid) else None
    return f"{parent['name']}: {t['name']}" if parent else t["name"]


def build_attack(stix_path):
    """Extract technique ids and names from an ATT&CK Enterprise STIX 2.1 bundle."""
    bundle = json.loads(Path(stix_path).read_text(encoding="utf-8"))
    version = modified = None
    techniques = {}
    for o in bundle.get("objects", []):
        if o.get("type") == "x-mitre-collection":
            version, modified = o.get("x_mitre_version"), (o.get("modified") or "")[:10]
        if o.get("type") != "attack-pattern":
            continue
        refs = [r for r in o.get("external_references", []) if r.get("source_name") == "mitre-attack"]
        tid = refs[0].get("external_id") if refs else None
        if not (isinstance(tid, str) and _ATTACK_ID.fullmatch(tid)):
            continue
        t = {"name": str(o.get("name", "")).strip()}
        if o.get("revoked") or o.get("x_mitre_deprecated"):
            t["deprecated"] = True
        techniques[tid] = t
    if not version or not techniques:
        raise ValueError("not an ATT&CK Enterprise STIX bundle (no collection version or no techniques)")
    return {"name": "MITRE ATT&CK Enterprise", "version": version, "modified": modified, "source": ATTACK_SOURCE,
            "techniques": dict(sorted(techniques.items()))}


def build_atlas(yaml_path):
    """Extract technique ids and names from ATLAS.yaml (dist/ATLAS.yaml in mitre-atlas/atlas-data).
    Reads only the top-level 'techniques:' block with a line parser, so no YAML library is needed."""
    text = Path(yaml_path).read_text(encoding="utf-8")
    head = text.split("\nmatrix:", 1)[0]
    version = re.search(r"(?m)^  version: '?([\w.]+)'?\s*$", head)
    modified = re.search(r"(?m)^  modified-date: '?([\d-]+)'?\s*$", head)
    if "\ntechniques:\n" not in text or not version:
        raise ValueError("not an ATLAS.yaml release file (no collection version or techniques block)")
    block = text.split("\ntechniques:\n", 1)[1]
    block = re.split(r"\n[a-z][\w-]*:\s*\n", block, maxsplit=1)[0]  # stop at the next top-level key
    techniques, cur = {}, None
    for line in block.splitlines():
        m = re.match(r"^  (AML\.T\d{4}(?:\.\d{3})?):\s*$", line)
        if m:
            cur = m.group(1)
            techniques[cur] = {"name": ""}
            continue
        m = re.match(r"^    name: (.+?)\s*$", line)
        if cur and m and not techniques[cur]["name"]:
            techniques[cur]["name"] = m.group(1).strip("'\"")
        if cur and re.match(r"^    (deprecated|revoked): true\s*$", line):
            techniques[cur]["deprecated"] = True
    techniques = {k: v for k, v in techniques.items() if _ATLAS_ID.fullmatch(k) and v["name"]}
    if not techniques:
        raise ValueError("no ATLAS techniques found")
    return {"name": "MITRE ATLAS", "version": version.group(1), "modified": modified.group(1) if modified else None,
            "source": ATLAS_SOURCE, "techniques": dict(sorted(techniques.items()))}


def rebuild(attack_path=None, atlas_path=None):
    for kind, path, build, out in (("attack", attack_path, build_attack, ATTACK_FILE),
                                   ("atlas", atlas_path, build_atlas, ATLAS_FILE)):
        if not path:
            continue
        c = build(path)
        save_json(out, c)
        print(f"{out.relative_to(ROOT)}: {c['name']} {c['version']} ({c['modified']}), {len(c['techniques'])} techniques")
    load.cache_clear()
