# Tracker statistics

41 entries · updated 2026-12-01

## Entries by year reported

| Year | Entries |
|---|---|
| 2025 | 6 |
| 2026 | 35 |

## Scope

| Value | Entries | Meaning |
|---|---|---|
| ai enabled offense | 24 | AI used as a tool or weapon in a real offensive cyber or influence operation |
| capability evaluation | 12 | A test, benchmark, red-team exercise, system card or research result that measures or demonstrates offensive capability, including AI-found cryptanalytic attacks |
| policy response | 3 | A law, regulation, framework change, takedown or enforcement action responding to AI-enabled offense |
| attack on ai system | 2 | An attack that targets an AI system itself (agent hijacking, prompt injection, model supply chain) |

## Capability domain

| Value | Entries | Meaning |
|---|---|---|
| exploitation and intrusion | 26 | Exploiting flaws or credentials to gain and expand access |
| vulnerability discovery | 18 | Finding flaws in software, hardware or configurations |
| malware development | 9 | Writing, modifying or operating malicious code |
| social engineering | 7 | Phishing, pretexting, impersonation or fraud aimed at people |
| ai system attack | 3 | Attacks on AI systems: prompt injection, agent hijacking, model or data supply chain |
| influence operations | 2 | Propaganda, fake personas or covert persuasion |
| other | 1 | Something else; explain in tags or governance_notes |
| cryptanalysis | 1 | Attacking cryptographic algorithms or protocols themselves (breaks, key recovery, reduced-round attacks), not their implementations |

## Actor type

| Value | Entries | Meaning |
|---|---|---|
| unknown | 11 | Not stated in the source |
| state nexus | 9 | Government or state-linked group (as reported) |
| red team researcher | 7 | Authorized researcher, red team or evaluator |
| cybercriminal | 6 | Financially motivated individual or group |
| not applicable | 4 | No actor, e.g. a policy response |
| unsanctioned agent | 4 | An AI agent acting outside the task or permissions it was given, with no human directing the harm (e.g. an evaluation agent that reaches real systems) |

## AI role

| Value | Entries | Meaning |
|---|---|---|
| automation | 32 | AI performed steps a human would otherwise do by hand |
| scale | 23 | AI let the actor do much more of something (targets, volume, languages) |
| research and reconnaissance | 10 | AI used to research targets, vulnerabilities or tooling |
| deception content | 9 | AI produced lures, personas, deepfakes or influence content |
| novel capability | 8 | AI enabled a technique that did not exist before |
| uplift | 6 | AI let a less-skilled actor do something they otherwise could not |
| none or unclear | 6 | AI involvement was minimal, unproven or not described |
| payload runtime | 1 | Malware calls a model at runtime (e.g. to generate or obfuscate code) |

## Autonomy

| Value | Entries | Meaning |
|---|---|---|
| agentic partial | 16 | AI chains several steps on its own inside a human-run operation |
| agentic autonomous | 8 | AI runs most of the operation with little human direction |
| human in the loop | 6 | AI executes individual steps; a human approves or chains them |
| advisory | 4 | Human does the operation; AI answers questions or writes drafts |
| not applicable | 4 | No operation, e.g. a policy response |
| unknown | 3 | Not stated in the source |

## Model access

| Value | Entries | Meaning |
|---|---|---|
| api | 12 | A developer API |
| unknown | 11 | Not stated in the source |
| not applicable | 8 | No model access involved |
| consumer app | 4 | A public chat product |
| coding agent | 3 | An agentic coding or computer-use tool |
| open weights local | 1 | An open-weight model run by the actor |
| fine tuned or modified | 1 | A model fine-tuned or modified to remove safeguards |
| malware embedded | 1 | A model called or shipped inside malware |

## Tactics

| Value | Entries | Meaning |
|---|---|---|
| initial-access | 11 | ATT&CK TA0001 |
| discovery | 9 | ATT&CK TA0007 |
| credential-access | 8 | ATT&CK TA0006 |
| persistence | 8 | ATT&CK TA0003 |
| exfiltration | 8 | ATT&CK TA0010 |
| privilege-escalation | 7 | ATT&CK TA0004 |
| reconnaissance | 6 | ATT&CK TA0043 |
| lateral-movement | 3 | ATT&CK TA0008 |
| defense-evasion | 3 | ATT&CK TA0005 |
| impact | 3 | ATT&CK TA0040 |
| collection | 2 | ATT&CK TA0009 |
| influence-operations | 2 | Not an ATT&CK tactic: information operations and propaganda |
| execution | 2 | ATT&CK TA0002 |
| command-and-control | 1 | ATT&CK TA0011 |
| resource-development | 1 | ATT&CK TA0042 |

## Safeguard outcome

| Value | Entries | Meaning |
|---|---|---|
| unknown | 24 | Not stated in the source |
| not applicable | 9 | No model safeguards involved |
| partially blocked | 3 | Some attempts were stopped |
| blocked | 3 | Safeguards stopped the misuse |
| evaded | 2 | Misuse went through and was found later |

## Provider response

| Value | Entries | Meaning |
|---|---|---|
| public disclosure | 18 | The provider published a report |
| safeguards updated | 8 | Classifiers, filters or policies were changed |
| unknown | 7 | Not stated in the source |
| indicators shared | 7 | Indicators were shared with partners or authorities |
| not applicable | 7 | No AI provider involved |
| accounts banned | 7 | Accounts or keys were terminated |
| none reported | 5 | The source reports no response |

## Uplift

| Value | Entries | Meaning |
|---|---|---|
| moderate | 15 | AI noticeably raised speed, scale or quality |
| unknown | 13 | Cannot be judged from the source |
| significant | 10 | AI enabled the operation or a step the actor could not otherwise do |
| marginal | 3 | AI saved some time or effort |

## Governance hooks

| Value | Entries | Meaning |
|---|---|---|
| platform policy | 28 | A provider's usage policy or terms of service |
| disclosure norms | 11 | How capability findings or breaks are disclosed: coordinated disclosure, review groups such as CIRG, who is told first |
| lab frontier framework | 10 | A lab's own frontier safety framework cyber threshold (RSP, Preparedness, FSF) |
| incident reporting | 7 | Duties or norms to report serious AI incidents to the public, regulators or affected parties (e.g. SB 53 critical safety incidents, EU AI Act serious incidents) |
| critical infrastructure | 7 | Critical infrastructure regulation |
| open weights policy | 6 | Policy on releasing open-weight models |
| other | 4 | Something else; explain in governance_notes |
| export controls | 4 | Export controls on chips, models or intrusion software |
| ca sb53 | 3 | California SB 53: frontier frameworks and critical safety incident reporting |
| nist ai rmf | 1 | NIST AI Risk Management Framework |
| pqc migration | 1 | Post-quantum cryptography standards and migration timelines (e.g. NIST FIPS 203/204/205, NIST IR 8547) |
