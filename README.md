# AI Cyber Misuse Tracker

A public, human-reviewed dataset of **AI-enabled offensive cyber activity**, for policymakers, AI labs and defenders.
Each entry records what happened, what role AI played, how autonomous it was, what safeguards did, and which
governance frameworks it bears on. Summaries stay at policy level and never include technique details.

Maintained by **Christopher Witkowski**, a security practitioner. This is a personal project. It is not affiliated
with or endorsed by any employer, and the views and assessments in it are the maintainer's own.

**Browse:** [docs/TRACKER.md](docs/TRACKER.md) · [statistics](docs/STATS.md) · [framework crosswalk](docs/FRAMEWORKS.md) · [CSV](docs/entries.csv) · [JSON](docs/entries.json) · [schema](schema/entry.schema.json)

[![Checks](https://github.com/yeggindustries/ai-cyber-misuse-tracker/actions/workflows/checks.yml/badge.svg)](https://github.com/yeggindustries/ai-cyber-misuse-tracker/actions/workflows/checks.yml) Every push runs the tests, schema validation and uplift lint over all published entries ([how](#checks)).

## What an entry records

| Field | What it captures |
|---|---|
| `scope` | AI-enabled offense, attack on an AI system, capability evaluation, or policy response |
| `capability_domain` | Vulnerability discovery, exploitation and intrusion, malware, **cryptanalysis**, social engineering, influence operations, attacks on AI systems |
| `actor` | Actor type (state-nexus, criminal, hacktivist, insider, commercial offensive vendor, researcher, or an **AI agent acting outside its sanction**, such as an evaluation agent that reached real systems), the name and country **as reported by the source**, and whether attribution came from the source |
| `ai.roles` | Uplift, automation, scale, novel capability, deception content, malware calling a model at runtime, research and reconnaissance |
| `ai.autonomy` | Advisory → human-in-the-loop → partly agentic → largely autonomous |
| `ai.access_mode` | Consumer app, API, coding agent, local open weights, fine-tuned to remove safeguards, criminal LLM service, embedded in malware |
| `ai.release_status` | Optional, set by the maintainer: whether the model was released, in limited preview, internal, or unknown **at the time of the event, not today**. It is not updated when a model later ships, so a later launch cannot open the door to an Art. 55 mapping the facts at the time did not support. Required before an EU AI Act Art. 55 mapping |
| `ai.providers`, `ai.models` | As named in the source. `ai.providers` lists the AI providers whose models or systems the event involves: used by the actor, attacked, or evaluated, or (for a policy response) the provider that issued it. A provider is listed only where a source shows its own model, service or systems were used, attacked or evaluated; one whose product was only impersonated, copied or used as a lure is named in the summary or notes instead (ACMT-2026-0055, 0070) |
| `techniques` | ATT&CK tactics (published with their TA IDs), plus ATT&CK and MITRE ATLAS technique IDs where the source supports them. IDs must exist in the MITRE releases recorded in [catalogs/](catalogs/README.md), and TRACKER.md shows each with its name |
| `targets` | Sectors, regions and scale |
| `impact` | Outcome (attempted → successful, or disrupted before impact) and severity, across all targets the source describes (see [Outcomes](#outcomes)) |
| `safeguards` | How model safeguards were bypassed, as a category only (jailbreak, task decomposition, pretext, safeguards removed…), and whether they held |
| `provider_response` | What the **AI provider** did: accounts banned, safeguards updated, public disclosure, indicators shared, law-enforcement referral. A security vendor reporting an attack is not the AI provider responding, so when no AI provider is named the value is `unknown` (ACMT-2026-0034, 0052, 0068). The lint refuses a provider action while `ai.providers` is empty |
| `assessment` | Uplift (none → significant) with a one-sentence rationale, and novelty (faster, at scale, or new) |
| `governance_hooks` | EU AI Act GPAI duties, California SB 53, lab frontier frameworks, NIST AI RMF, incident reporting, post-quantum migration, disclosure norms, export controls, sanctions, open-weights policy… |
| `frameworks` | The maintainer's mapping to NIST AI RMF, NIST AI 600-1, NIST CSF 2.0, the EU AI Act and ISO/IEC 42001 control objectives: which practice or obligation the event tests, for whom (AI provider, AI deployer, defender or public authority), and why. A mapping is not a finding that anyone breached a framework, and the lint refuses rationales worded as one. EU AI Act mappings for events before the obligation applied are marked illustrative. Art. 55 (general-purpose models with systemic risk) is mapped only where the source shows the model was on the market: the validator refuses an Art. 55 mapping unless `ai.release_status` is `released`, or `limited_preview` with a note in `review.notes`, so internal or unreleased models are left out (ACMT-2026-0013, 0014, 0015, 0049, 0058). Policy responses are exempt, since there the mapping compares a policy with an existing duty (ACMT-2026-0016). See the [crosswalk](docs/FRAMEWORKS.md). |
| `related` | Other entries whose reports cover overlapping events (the same campaign or incident), each with a one-line note. Links go both ways, so readers and statistics don't count one event twice. |
| `defensive_takeaways` | Up to four policy- or defender-level lessons |
| `evidence` | Verification status and an **Admiralty rating** (source reliability A–F, information credibility 1–6) |
| `sources` | Every claim links to a public source |

The full vocabularies and their definitions are in [taxonomy.json](taxonomy.json).

## Method

1. **Collect.** Security news, vendor threat research, government advisories, lab disclosures and arXiv are filtered for items that mention both AI and offensive activity ([sources.json](sources.json)).
2. **Draft.** A local open-weight model reads each source and drafts a structured entry. It is told to use only stated facts, to write `unknown` rather than guess, and never to include operational detail.
3. **Review.** A human reviewer checks every field against the source, sets the verification status and Admiralty rating, and approves or rejects it. Nothing is published without review.
4. **Lint.** Before approval, an automated check flags anything that looks operational (commands, code, prompts, encoded payloads, step-by-step procedures). Flagged text is rewritten at policy level.

### Rumors and unverified claims
Claims of AI-found breaks, cryptographic ones especially, often circulate on social media and aggregator sites before (or instead of)
any primary source. They are leads, not sources: an entry needs a paper, a lab or vendor disclosure, a standards body, a court or agency
document, or a recognized review group such as the Cryptography Incident Review Group. Aggregator sites are pre-rated `E` (unreliable).

### Outcomes
`impact.outcome` covers every target the source describes, not only the organization reporting it. Evidence the
source recovered from the attacker's own infrastructure (exposed servers, consoles, agent notes or logs) counts
toward the outcome, as in ACMT-2026-0007, ACMT-2026-0047 and ACMT-2026-0048. When the source says it has not
verified that evidence, the summary says so and `review.notes` explains the choice. If no source reports any target
being breached, the outcome is `attempted` or `disrupted_before_impact`.

### Ratings
`evidence.admiralty` follows five conventions that can look odd without context:

- **Self-published statements get credibility 1.** When the event is an organization's own statement or policy,
  the rating covers the fact that the statement was made, and its own page confirms that directly. So a statement
  with no independent corroboration can be `single_source_claim` and still rate `1`, as in ACMT-2026-0017 and
  ACMT-2026-0050. Agreement from others with what a statement says confirms its substance, not the statement itself.
- **Governments stating AI involvement rate `A2`; governments suspecting it rate `A3`.** When a government agency
  says an attack involved AI, the entry is `A2` even if it describes no evidence (ACMT-2026-0002, ACMT-2026-0028,
  ACMT-2026-0054). When it only suspects AI, the entry is `A3` (ACMT-2026-0038, ACMT-2026-0041). The rating covers
  the attack, which the government confirms first-hand. Where the AI claim rests on the government's word alone,
  `review.notes` says so.
- **A government statement is an attack entry only if it describes attacks the government observed.** When an
  agency reports attack activity it saw or was told of by victims, the entry is `ai_enabled_offense` at `A2`
  (ACMT-2026-0009, ACMT-2026-0037). When the statement is a general assessment that AI is driving attacks, with
  policy steps and no observed attack (no named incident, target or activity), it is a `policy_response` rated `A1`
  for the statement itself, with uplift `unknown` (ACMT-2026-0039, ACMT-2026-0071).
- **Companies describing their own incidents follow the same split: stated `2`, suspected `3`.** A company that
  says its own breach involved AI rates `B2` (ACMT-2026-0048, ACMT-2026-0055, ACMT-2026-0057); one that only suspects
  it, or calls it a preliminary assessment, rates `B3` (ACMT-2026-0035). As with governments, the rating covers the
  attack, which the victim confirms first-hand, and `review.notes` says when the AI claim rests on its word alone.
  Reports by outside researchers about other organizations' incidents are rated on their own evidence.
- **National CSIRTs that are not government agencies rate as `vendor_report` `B2`.** A national coordination centre
  set up as an independent body, such as JPCERT/CC, is not "a government agency or court", so `government_report`
  does not fit; reporting incidents it handled itself, it rates `B2` like other organizations' own investigations
  (ACMT-2026-0079), and `review.notes` records its status. National CSIRTs that are government agencies, such as
  CERT-In, are government sources (ACMT-2026-0023).

### Uplift
`assessment.uplift` is set above `unknown` only when the source describes what the AI let the actor do: more
targets, less time, fewer people, or tasks they could not otherwise do. Otherwise it is `unknown`, however likely an
effect seems. For research results and evaluations, the same test applies to what the source measured. The level
follows the definitions in [taxonomy.json](taxonomy.json), and `uplift_rationale` names what the source described;
where the source gives no comparison with unaided work, the rationale says so (ACMT-2026-0044, ACMT-2026-0064).

### Conflict of interest
The maintainer uses AI models in the workflow: a local model writes first drafts, and an Anthropic model (Claude)
assists with source checks, corrections and code. An entry involves an Anthropic product when Anthropic is in
`ai.providers`, an Anthropic publication is among its sources, or the event concerns a Claude product (for example a
tampered Claude Code extension). Every such entry carries a conflict disclosure in `review.notes`.

- **Every entry involving an Anthropic product also gets a review by a non-Anthropic model, before publishing or
  soon after.** The reviewer gets the entry and its sources. Each suggestion is checked against the primary pages
  before anything changes, and `review.notes` records the reviewer, the date, and which suggestions were adopted or
  rejected and why (ACMT-2026-0014, reviewed by Gemini). A review by another Anthropic model does not count.

### Publication policy
This tracker records *that* something happened and *why it matters*, never *how to do it*. If the reviewer
finds a previously unknown misuse vector, it is reported privately to the affected provider first, following
coordinated disclosure.

### Licence
Dataset (entries, docs, schema, taxonomy): [CC BY 4.0](LICENSE-DATA.md). Code: [MIT](LICENSE).
Corrections and new public sources are welcome as issues.

---

## Running the agent (maintainer notes)

Requirements: Python 3.10+ (standard library only) and [Ollama](https://ollama.com) with a local model
(default `daily`; set `ACMT_MODEL` to change it). Optional: `python -m pip install --user -r requirements.txt` (pypdf 7.2 or later) lets the agent read
PDF advisories (FBI FLASH, CISA, CERT-EU) directly; without it, PDFs need `--text-file`.

```powershell
.\run.ps1                                  # weekly: collect + draft + rebuild docs
python -m tracker review                   # approve / edit / reject each draft
python -m tracker render                   # rebuild docs after reviewing
```

Framework mappings are drafted separately, after an entry is approved:

```powershell
python -m tracker map ACMT-2026-0042       # or --all for every entry without mappings
# review data/mappings/REVIEW.md, edit data/mappings/<ID>.json as needed, then:
python -m tracker map --apply ACMT-2026-0042
python -m tracker render
```

Other commands:

```powershell
python -m tracker add https://example.com/report     # draft one report you found yourself
python -m tracker add --file seeds.txt                # draft the landmark starter reports
python -m tracker add <pdf-url>                                        # PDFs are read automatically once pypdf is installed
python -m tracker add <pdf-url> --text-file alert.pdf                  # ...or a PDF you downloaded yourself
python -m tracker add <pdf-url> --text-file alert.txt --title "..."   # ...or text you saved yourself (no pypdf needed)
python -m tracker add <url> --also <url2> --also <url3>              # attach corroborating sources
python -m tracker list                                # drafts waiting, with fix counts
python -m tracker list --low                          # include drafts the model judged out of scope
python -m tracker show <key>                          # one draft in full
python -m tracker approve <key> [--notes "..."]       # approve from the command line
python -m tracker reject <key> --reason "duplicate"
python -m tracker collect --days 14                   # only the last 14 days
python -m tracker classify -n 10                      # draft at most 10 items
```

### Reviewing a draft
`review` shows each draft with a **to-fix** list. Before approving:
- Open the source (`o`) and check every field. The model is a first pass, not an analyst.
- Set `evidence.verification` and `evidence.admiralty` (for example `B2`). The feed's trust letter is pre-filled with a `?` for you to confirm.
- Add ATT&CK or ATLAS IDs by hand if they apply. IDs from the model that are malformed, unknown, or deprecated in the [catalogs](catalogs/README.md) are dropped automatically and listed as auto-fixes.
- Make sure the summary is policy-level and no longer than 120 words. The lint blocks approval if it finds operational patterns or a longer summary; `--force` exists for false positives you have checked. Approval lints the draft with its `--notes`, so a date gap explained there with "date gap: ..." needs no `--force`.

`edit` opens the draft JSON in Notepad (or `$env:EDITOR`, e.g. `code --wait`).

### Checks
`python tests/run_all.py` runs every check in `tests/`, and the [Checks workflow](.github/workflows/checks.yml)
runs the same thing on each push and pull request (both workflows can also be started by hand with "Run workflow" on the
Actions page):
- every published entry passes schema validation and the uplift lint (including the 120-word summary limit), IDs are unique, related links point to real entries and go both ways, and `docs/entries.json` matches `entries/`;
- framework mappings: vocabularies, party rules, the finding-style lint, and EU AI Act application dates;
- technique IDs: every ATT&CK and ATLAS ID in every entry is a current technique in the committed MITRE catalogs (ATT&CK Enterprise 20.1, ATLAS 2026.11), and the catalog builders parse MITRE's release formats;
- source dates: every `sources[].published` is a YYYY, YYYY-MM or YYYY-MM-DD date, every primary source has one, and the lint flags an entry whose earliest primary source is dated after `dates.reported` or more than 30 days before it, unless `review.notes` explains it with "date gap: ...";
- provider response: the lint refuses a provider action in `provider_response` (anything but `unknown`, `none_reported` or `not_applicable`) while `ai.providers` is empty;
- placeholders: the lint refuses placeholder strings such as `unknown`, `none`, `n/a` or `unnamed` in `ai.providers` and `ai.models`; an empty list means the source names none;
- regression checks for the security fixes: URL allowlist, Markdown escaping, date and ID formats, PDF size limits and title cleaning.

The tests use dummy data and make no network calls. Without the optional pypdf library, or with a version older than
7.2, the PDF checks are skipped with a SKIP line saying what to install or upgrade; the workflow installs it and
requires them to run. CodeQL code scanning runs separately ([codeql.yml](.github/workflows/codeql.yml)).

### Folders
| Path | Contents | Public? |
|---|---|---|
| `entries/<year>/ACMT-YYYY-NNNN.json` | Approved entries | Yes |
| `docs/` | Generated tables, stats, CSV and JSON | Yes |
| `schema/entry.schema.json` | Generated JSON Schema | Yes |
| `catalogs/` | ATT&CK and ATLAS technique IDs and names from MITRE releases; rebuild with `python -m tracker catalogs` | Yes (MITRE's terms) |
| `tests/` | Checks run by `python tests/run_all.py` and the Checks workflow | Yes |
| `data/` | Inbox, unreviewed drafts, rejections, seen list | **No** (git-ignored) |

### Settings (environment variables)
| Variable | Default | Meaning |
|---|---|---|
| `ACMT_MODEL` | `daily` | Ollama model used for drafting |
| `ACMT_OLLAMA_URL` | `http://127.0.0.1:11434` | Ollama address (`127.0.0.1` avoids a slow IPv6 lookup on some Windows PCs) |
| `ACMT_NUM_CTX` | `16384` | Context window for drafting |
| `ACMT_RELEVANCE_MIN` | `0.5` | Drafts below this go to `data/low_relevance/` |

### Known feed gaps
The Google Threat Intelligence and CISA feeds are disabled in `sources.json` (one URL serves HTML; the other blocks
automated clients). Add their reports with `python -m tracker add <url>`, or update the URL and re-enable.
