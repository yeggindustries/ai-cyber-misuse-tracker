"""Checks for the MITRE technique catalogs: the committed extracts load and are recent releases, every entry's
ATT&CK and ATLAS IDs are current techniques, unknown or deprecated IDs are rejected, the builders parse MITRE's
release formats, and TRACKER.md shows names. Builder checks use small dummy files; no network calls."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the repository root
from tracker import catalogs  # noqa: E402
from tracker.classify import sanitize  # noqa: E402
from tracker.render import technique_lines  # noqa: E402
from tracker.schema import validate  # noqa: E402

ok = fail = 0


def check(name, cond):
    global ok, fail
    ok, fail = ok + bool(cond), fail + (not cond)
    print(("PASS " if cond else "FAIL ") + name)


# The committed catalogs
for kind, minimum in (("attack", 500), ("atlas", 100)):
    c = catalogs.load(kind)
    check(f"{kind} catalog records name, version, date and source",
          all(c.get(k) for k in ("name", "version", "modified", "source")))
    check(f"{kind} catalog has at least {minimum} techniques", len(c["techniques"]) >= minimum)
    check(f"{kind} catalog: every technique has a name", all(t.get("name") for t in c["techniques"].values()))

# Every ID in every entry
root = Path(__file__).resolve().parent.parent
bad, used = [], 0
for p in sorted((root / "entries").rglob("ACMT-*.json")):
    e = json.loads(p.read_text(encoding="utf-8"))
    for kind in ("attack", "atlas"):
        for t in (e.get("techniques") or {}).get(kind, []):
            used += 1
            if catalogs.check(kind, t):
                bad.append(f"{e['id']} {t}: {catalogs.check(kind, t)}")
check(f"all {used} technique IDs in entries are current catalog techniques", not bad)
for b in bad:
    print("   ", b)

# Validation
def probs(attack=(), atlas=()):
    e = {"techniques": {"tactics": [], "attack": list(attack), "atlas": list(atlas)}}
    return [p for p in validate(e) if p.startswith("techniques.")]


check("a known ATT&CK id passes", not probs(attack=["T1595"]))
check("a known ATLAS id passes", not probs(atlas=["AML.T0117"]))
check("a well-formed but unknown ATT&CK id is rejected", any("not in MITRE ATT&CK" in p for p in probs(attack=["T1999"])))
check("a well-formed but unknown ATLAS id is rejected", any("not in MITRE ATLAS" in p for p in probs(atlas=["AML.T0999"])))
check("a malformed id is still rejected", any("not a valid" in p for p in probs(attack=["T15"])))
dep = next((k for k, t in catalogs.load("attack")["techniques"].items() if t.get("deprecated")), None)
check("the ATT&CK catalog marks revoked or deprecated techniques", dep is not None)
if dep:
    check("a deprecated ATT&CK id is rejected", any("deprecated" in p for p in probs(attack=[dep])))

# The model's drafts: unknown IDs are dropped and listed as auto-fixes
d = {"techniques": {"tactics": [], "attack": ["T1595", "T1999"], "atlas": ["AML.T0117", "AML.T0999"]}, "dates": {}}
fixes = sanitize(d)
check("auto-fix keeps known ids", d["techniques"]["attack"] == ["T1595"] and d["techniques"]["atlas"] == ["AML.T0117"])
check("auto-fix lists the dropped unknown ids", any("T1999" in f for f in fixes) and any("AML.T0999" in f for f in fixes))

# Names
check("a sub-technique is named 'Parent: Sub'", catalogs.name("attack", "T1552.001") == "Unsecured Credentials: Credentials In Files")
lines = technique_lines({"techniques": {"attack": ["T1595"], "atlas": ["AML.T0117"]}})
check("TRACKER.md lines show ATT&CK names and release",
      any("T1595 Active Scanning" in l and catalogs.load("attack")["version"] in l for l in lines))
check("TRACKER.md lines show ATLAS names", any("AML.T0117 Autonomous Attack-Path Adaptation" in l for l in lines))
check("no technique lines for an entry without IDs", technique_lines({"techniques": {"attack": [], "atlas": []}}) == [])

# Builders, on dummy release files
with tempfile.TemporaryDirectory() as tmp:
    stix = Path(tmp) / "enterprise-attack-9.9.json"
    stix.write_text(json.dumps({"type": "bundle", "objects": [
        {"type": "x-mitre-collection", "x_mitre_version": "9.9", "modified": "2030-01-02T00:00:00Z"},
        {"type": "attack-pattern", "name": "Alpha", "external_references": [{"source_name": "mitre-attack", "external_id": "T0001"}]},
        {"type": "attack-pattern", "name": "Beta", "revoked": True,
         "external_references": [{"source_name": "mitre-attack", "external_id": "T0002"}]},
        {"type": "attack-pattern", "name": "Gamma", "x_mitre_deprecated": True,
         "external_references": [{"source_name": "mitre-attack", "external_id": "T0001.001"}]},
        {"type": "attack-pattern", "name": "Not ATT&CK", "external_references": [{"source_name": "capec", "external_id": "CAPEC-1"}]},
        {"type": "malware", "name": "Ignored"}]}), encoding="utf-8")
    a = catalogs.build_attack(stix)
    check("ATT&CK builder reads version and date", a["version"] == "9.9" and a["modified"] == "2030-01-02")
    check("ATT&CK builder keeps only mitre-attack technique ids", set(a["techniques"]) == {"T0001", "T0002", "T0001.001"})
    check("ATT&CK builder flags revoked and deprecated techniques",
          a["techniques"]["T0002"].get("deprecated") and a["techniques"]["T0001.001"].get("deprecated")
          and not a["techniques"]["T0001"].get("deprecated"))

    yml = Path(tmp) / "ATLAS.yaml"
    yml.write_text("format-version: 6.2.0\ncollection:\n  name: ATLAS\n  version: '2030.01'\n  modified-date: '2030-01-03'\n"
                   "matrix:\n  id: x\ntactics:\n  AML.TA0001:\n    name: Not a technique\n"
                   "techniques:\n  AML.T0001:\n    name: One\n    description: 'text\n      name: not this'\n"
                   "  AML.T0001.000:\n    name: 'One: sub'\n  AML.T0002:\n    name: Two\n    deprecated: true\n"
                   "mitigations:\n  AML.T0009:\n    name: Not a technique either\n", encoding="utf-8")
    b = catalogs.build_atlas(yml)
    check("ATLAS builder reads version and date", b["version"] == "2030.01" and b["modified"] == "2030-01-03")
    check("ATLAS builder reads only the techniques block", set(b["techniques"]) == {"AML.T0001", "AML.T0001.000", "AML.T0002"})
    check("ATLAS builder takes the first name line", b["techniques"]["AML.T0001"]["name"] == "One")
    check("ATLAS builder strips quotes", b["techniques"]["AML.T0001.000"]["name"] == "One: sub")
    check("ATLAS builder flags deprecated techniques", b["techniques"]["AML.T0002"].get("deprecated"))

    for builder, junk in ((catalogs.build_attack, '{"type": "bundle", "objects": []}'), (catalogs.build_atlas, "a: 1\n")):
        f = Path(tmp) / "junk"
        f.write_text(junk, encoding="utf-8")
        try:
            builder(f)
            check(f"{builder.__name__} rejects a file that is not a release", False)
        except ValueError:
            check(f"{builder.__name__} rejects a file that is not a release", True)

print(f"{ok} passed, {fail} failed")
sys.exit(1 if fail else 0)
