# MITRE technique catalogs

Validation rejects any ATT&CK or ATLAS technique ID that is not a current technique in these catalogs, and
TRACKER.md prints each ID with its name from them. Each file is a small extract (ID, name, and a `deprecated`
flag for revoked or deprecated techniques) of one MITRE release, so the checks run offline and in CI.

| File | Release | Published | Source |
| --- | --- | --- | --- |
| `attack-enterprise.json` | MITRE ATT&CK Enterprise 20.1 | 2026-11-05 | [mitre-attack/attack-stix-data](https://github.com/mitre-attack/attack-stix-data), `enterprise-attack/enterprise-attack-20.1.json` |
| `atlas.json` | MITRE ATLAS 2026.11 | 2026-11-27 | [mitre-atlas/atlas-data](https://github.com/mitre-atlas/atlas-data), `dist/ATLAS.yaml` |

Each file also records its release and date in its `version` and `modified` fields.

## Updating

Download the new release files yourself, then rebuild from the repository root:

```
python -m tracker catalogs --attack enterprise-attack-<version>.json --atlas ATLAS.yaml
python tests/run_all.py
```

The tests then check every entry against the new release. An ID that MITRE has since revoked or deprecated fails
validation and has to be replaced by hand. Update the table above in the same commit.

## Attribution

MITRE ATT&CK® is a registered trademark of The MITRE Corporation. ATT&CK content © The MITRE Corporation, reproduced
and distributed with the permission of The MITRE Corporation under the
[ATT&CK terms of use](https://attack.mitre.org/resources/legal-and-branding/terms-of-use/).

MITRE ATLAS™ content © The MITRE Corporation, used under the Apache License 2.0
([atlas-data licence](https://github.com/mitre-atlas/atlas-data/blob/main/LICENSE)).

These extracts are not covered by the tracker's CC BY 4.0 data licence.
