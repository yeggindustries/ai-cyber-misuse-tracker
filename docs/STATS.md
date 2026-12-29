# Tracker statistics

104 entries · updated 2026-12-29

Counts are per entry, and each entry covers one report. 11 entries are linked to others whose reports cover overlapping events (see each entry's Related line in [TRACKER.md](TRACKER.md)), so the number of distinct campaigns is lower than the number of entries.

Counts reflect what was reported and reviewed, not how often AI misuse happens. Reports and policy responses cluster around major disclosures, so a large count can come from a single busy week; where most of a value's entries were reported within one week, a note under the table says so.

## Entries by year reported

| Year | Entries |
|---|---|
| 2025 | 6 |
| 2026 | 98 |

## Scope

| Value | Entries | Meaning |
|---|---|---|
| ai enabled offense | 63 | AI used as a tool or weapon in a real offensive cyber or influence operation |
| capability evaluation | 20 | A test, benchmark, red-team exercise, system card or research result that measures or demonstrates offensive capability, including AI-found cryptanalytic attacks |
| policy response | 15 | A law, regulation, framework change, takedown or enforcement action responding to AI-enabled offense |
| attack on ai system | 6 | An attack that targets an AI system itself (agent hijacking, prompt injection, model supply chain) |

## Capability domain

| Value | Entries | Meaning |
|---|---|---|
| exploitation and intrusion | 76 | Exploiting flaws or credentials to gain and expand access |
| vulnerability discovery | 38 | Finding flaws in software, hardware or configurations |
| malware development | 17 | Writing, modifying or operating malicious code |
| social engineering | 11 | Phishing, pretexting, impersonation or fraud aimed at people |
| cryptanalysis | 9 | Attacking cryptographic algorithms or protocols themselves (breaks, key recovery, reduced-round attacks), not their implementations |
| ai system attack | 8 | Attacks on AI systems: prompt injection, agent hijacking, model or data supply chain |
| influence operations | 2 | Propaganda, fake personas or covert persuasion |
| other | 1 | Something else; explain in tags or governance_notes |

Cluster: 5 of the 9 cryptanalysis entries were reported between 30 Nov 2026 and 5 Dec 2026.

## Actor type

| Value | Entries | Meaning |
|---|---|---|
| unknown | 45 | Not stated in the source |
| not applicable | 16 | No actor, e.g. a policy response |
| red team researcher | 14 | Authorized researcher, red team or evaluator |
| cybercriminal | 13 | Financially motivated individual or group |
| state nexus | 11 | Government or state-linked group (as reported) |
| unsanctioned agent | 5 | An AI agent acting outside the task or permissions it was given, with no human directing the harm (e.g. an evaluation agent that reaches real systems) |

## AI role

| Value | Entries | Meaning |
|---|---|---|
| automation | 68 | AI performed steps a human would otherwise do by hand |
| scale | 45 | AI let the actor do much more of something (targets, volume, languages) |
| none or unclear | 30 | AI involvement was minimal, unproven or not described |
| research and reconnaissance | 14 | AI used to research targets, vulnerabilities or tooling |
| uplift | 11 | AI let a less-skilled actor do something they otherwise could not |
| novel capability | 10 | AI enabled a technique that did not exist before |
| deception content | 9 | AI produced lures, personas, deepfakes or influence content |
| payload runtime | 3 | Malware calls a model at runtime (e.g. to generate or obfuscate code) |

## Autonomy

| Value | Entries | Meaning |
|---|---|---|
| agentic partial | 37 | AI chains several steps on its own inside a human-run operation |
| unknown | 21 | Not stated in the source |
| not applicable | 17 | No operation, e.g. a policy response |
| agentic autonomous | 15 | AI runs most of the operation with little human direction |
| human in the loop | 9 | AI executes individual steps; a human approves or chains them |
| advisory | 5 | Human does the operation; AI answers questions or writes drafts |

## Model access

| Value | Entries | Meaning |
|---|---|---|
| unknown | 48 | Not stated in the source |
| not applicable | 23 | No model access involved |
| api | 15 | A developer API |
| coding agent | 9 | An agentic coding or computer-use tool |
| consumer app | 4 | A public chat product |
| malware embedded | 2 | A model called or shipped inside malware |
| open weights local | 2 | An open-weight model run by the actor |
| fine tuned or modified | 1 | A model fine-tuned or modified to remove safeguards |

## Tactics

| Value | Entries | Meaning |
|---|---|---|
| initial-access | 44 | ATT&CK TA0001 |
| credential-access | 31 | ATT&CK TA0006 |
| exfiltration | 28 | ATT&CK TA0010 |
| persistence | 23 | ATT&CK TA0003 |
| reconnaissance | 21 | ATT&CK TA0043 |
| collection | 17 | ATT&CK TA0009 |
| discovery | 14 | ATT&CK TA0007 |
| lateral-movement | 13 | ATT&CK TA0008 |
| privilege-escalation | 11 | ATT&CK TA0004 |
| impact | 9 | ATT&CK TA0040 |
| execution | 7 | ATT&CK TA0002 |
| resource-development | 6 | ATT&CK TA0042 |
| defense-evasion | 5 | ATT&CK TA0005 |
| command-and-control | 3 | ATT&CK TA0011 |
| fraud-and-extortion | 2 | Not an ATT&CK tactic: monetization such as extortion, scams or employment fraud |
| influence-operations | 2 | Not an ATT&CK tactic: information operations and propaganda |

## Safeguard outcome

| Value | Entries | Meaning |
|---|---|---|
| unknown | 65 | Not stated in the source |
| not applicable | 28 | No model safeguards involved |
| partially blocked | 6 | Some attempts were stopped |
| blocked | 3 | Safeguards stopped the misuse |
| evaded | 2 | Misuse went through and was found later |

## Provider response

| Value | Entries | Meaning |
|---|---|---|
| unknown | 40 | Not stated in the source |
| not applicable | 23 | No AI provider involved |
| public disclosure | 21 | The provider published a report |
| none reported | 16 | The source reports no response |
| safeguards updated | 11 | Classifiers, filters or policies were changed |
| accounts banned | 7 | Accounts or keys were terminated |
| indicators shared | 5 | Indicators were shared with partners or authorities |
| law enforcement referral | 1 | Referred to or coordinated with law enforcement |

## Uplift

| Value | Entries | Meaning |
|---|---|---|
| unknown | 45 | Cannot be judged from the source |
| moderate | 33 | AI noticeably raised speed, scale or quality |
| significant | 17 | AI enabled the operation or a step the actor could not otherwise do |
| marginal | 8 | AI saved some time or effort |
| none | 1 | AI added nothing the actor could not already do |

## Governance hooks

| Value | Entries | Meaning |
|---|---|---|
| platform policy | 47 | A provider's usage policy or terms of service |
| incident reporting | 38 | Duties or norms to report serious AI incidents to the public, regulators or affected parties (e.g. SB 53 critical safety incidents, EU AI Act serious incidents) |
| critical infrastructure | 34 | Critical infrastructure regulation |
| disclosure norms | 26 | How capability findings or breaks are disclosed: coordinated disclosure, review groups such as CIRG, who is told first |
| open weights policy | 22 | Policy on releasing open-weight models |
| lab frontier framework | 19 | A lab's own frontier safety framework cyber threshold (RSP, Preparedness, FSF) |
| criminal law | 8 | Prosecution or criminal law |
| pqc migration | 8 | Post-quantum cryptography standards and migration timelines (e.g. NIST FIPS 203/204/205, NIST IR 8547) |
| other | 8 | Something else; explain in governance_notes |
| nist ai rmf | 5 | NIST AI Risk Management Framework |
| export controls | 4 | Export controls on chips, models or intrusion software |
| ca sb53 | 3 | California SB 53: frontier frameworks and critical safety incident reporting |
| eu ai act gpai | 1 | EU AI Act obligations for general-purpose AI models (incl. systemic risk) |
| sanctions | 1 | Sanctions or designations |

Cluster: 5 of the 8 pqc migration entries were reported between 30 Nov 2026 and 5 Dec 2026.

Cluster: 4 of the 8 criminal law entries were reported between 21 Dec 2026 and 27 Dec 2026.
