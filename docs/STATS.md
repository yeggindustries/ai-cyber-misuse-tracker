# Tracker statistics

49 entries · updated 2026-12-02

## Entries by year reported

| Year | Entries |
|---|---|
| 2025 | 6 |
| 2026 | 43 |

## Scope

| Value | Entries | Meaning |
|---|---|---|
| ai enabled offense | 29 | AI used as a tool or weapon in a real offensive cyber or influence operation |
| capability evaluation | 13 | A test, benchmark, red-team exercise, system card or research result that measures or demonstrates offensive capability, including AI-found cryptanalytic attacks |
| policy response | 5 | A law, regulation, framework change, takedown or enforcement action responding to AI-enabled offense |
| attack on ai system | 2 | An attack that targets an AI system itself (agent hijacking, prompt injection, model supply chain) |

## Capability domain

| Value | Entries | Meaning |
|---|---|---|
| exploitation and intrusion | 33 | Exploiting flaws or credentials to gain and expand access |
| vulnerability discovery | 21 | Finding flaws in software, hardware or configurations |
| malware development | 10 | Writing, modifying or operating malicious code |
| social engineering | 8 | Phishing, pretexting, impersonation or fraud aimed at people |
| ai system attack | 4 | Attacks on AI systems: prompt injection, agent hijacking, model or data supply chain |
| influence operations | 2 | Propaganda, fake personas or covert persuasion |
| other | 1 | Something else; explain in tags or governance_notes |
| cryptanalysis | 1 | Attacking cryptographic algorithms or protocols themselves (breaks, key recovery, reduced-round attacks), not their implementations |

## Actor type

| Value | Entries | Meaning |
|---|---|---|
| unknown | 16 | Not stated in the source |
| state nexus | 9 | Government or state-linked group (as reported) |
| red team researcher | 8 | Authorized researcher, red team or evaluator |
| cybercriminal | 6 | Financially motivated individual or group |
| not applicable | 6 | No actor, e.g. a policy response |
| unsanctioned agent | 4 | An AI agent acting outside the task or permissions it was given, with no human directing the harm (e.g. an evaluation agent that reaches real systems) |

## AI role

| Value | Entries | Meaning |
|---|---|---|
| automation | 35 | AI performed steps a human would otherwise do by hand |
| scale | 25 | AI let the actor do much more of something (targets, volume, languages) |
| none or unclear | 10 | AI involvement was minimal, unproven or not described |
| research and reconnaissance | 10 | AI used to research targets, vulnerabilities or tooling |
| deception content | 9 | AI produced lures, personas, deepfakes or influence content |
| novel capability | 8 | AI enabled a technique that did not exist before |
| uplift | 7 | AI let a less-skilled actor do something they otherwise could not |
| payload runtime | 1 | Malware calls a model at runtime (e.g. to generate or obfuscate code) |

## Autonomy

| Value | Entries | Meaning |
|---|---|---|
| agentic partial | 18 | AI chains several steps on its own inside a human-run operation |
| agentic autonomous | 8 | AI runs most of the operation with little human direction |
| not applicable | 7 | No operation, e.g. a policy response |
| human in the loop | 6 | AI executes individual steps; a human approves or chains them |
| unknown | 5 | Not stated in the source |
| advisory | 5 | Human does the operation; AI answers questions or writes drafts |

## Model access

| Value | Entries | Meaning |
|---|---|---|
| unknown | 16 | Not stated in the source |
| api | 12 | A developer API |
| not applicable | 10 | No model access involved |
| consumer app | 4 | A public chat product |
| coding agent | 3 | An agentic coding or computer-use tool |
| open weights local | 2 | An open-weight model run by the actor |
| fine tuned or modified | 1 | A model fine-tuned or modified to remove safeguards |
| malware embedded | 1 | A model called or shipped inside malware |

## Tactics

| Value | Entries | Meaning |
|---|---|---|
| initial-access | 15 | ATT&CK TA0001 |
| reconnaissance | 10 | ATT&CK TA0043 |
| credential-access | 9 | ATT&CK TA0006 |
| discovery | 9 | ATT&CK TA0007 |
| privilege-escalation | 8 | ATT&CK TA0004 |
| persistence | 8 | ATT&CK TA0003 |
| exfiltration | 8 | ATT&CK TA0010 |
| impact | 4 | ATT&CK TA0040 |
| lateral-movement | 3 | ATT&CK TA0008 |
| defense-evasion | 3 | ATT&CK TA0005 |
| collection | 2 | ATT&CK TA0009 |
| influence-operations | 2 | Not an ATT&CK tactic: information operations and propaganda |
| execution | 2 | ATT&CK TA0002 |
| command-and-control | 1 | ATT&CK TA0011 |
| resource-development | 1 | ATT&CK TA0042 |

## Safeguard outcome

| Value | Entries | Meaning |
|---|---|---|
| unknown | 29 | Not stated in the source |
| not applicable | 11 | No model safeguards involved |
| partially blocked | 4 | Some attempts were stopped |
| blocked | 3 | Safeguards stopped the misuse |
| evaded | 2 | Misuse went through and was found later |

## Provider response

| Value | Entries | Meaning |
|---|---|---|
| public disclosure | 18 | The provider published a report |
| not applicable | 12 | No AI provider involved |
| unknown | 9 | Not stated in the source |
| safeguards updated | 8 | Classifiers, filters or policies were changed |
| indicators shared | 7 | Indicators were shared with partners or authorities |
| accounts banned | 7 | Accounts or keys were terminated |
| none reported | 6 | The source reports no response |

## Uplift

| Value | Entries | Meaning |
|---|---|---|
| unknown | 18 | Cannot be judged from the source |
| moderate | 15 | AI noticeably raised speed, scale or quality |
| significant | 13 | AI enabled the operation or a step the actor could not otherwise do |
| marginal | 3 | AI saved some time or effort |

## Governance hooks

| Value | Entries | Meaning |
|---|---|---|
| platform policy | 29 | A provider's usage policy or terms of service |
| critical infrastructure | 13 | Critical infrastructure regulation |
| disclosure norms | 11 | How capability findings or breaks are disclosed: coordinated disclosure, review groups such as CIRG, who is told first |
| lab frontier framework | 10 | A lab's own frontier safety framework cyber threshold (RSP, Preparedness, FSF) |
| incident reporting | 9 | Duties or norms to report serious AI incidents to the public, regulators or affected parties (e.g. SB 53 critical safety incidents, EU AI Act serious incidents) |
| open weights policy | 9 | Policy on releasing open-weight models |
| other | 6 | Something else; explain in governance_notes |
| export controls | 4 | Export controls on chips, models or intrusion software |
| ca sb53 | 3 | California SB 53: frontier frameworks and critical safety incident reporting |
| nist ai rmf | 2 | NIST AI Risk Management Framework |
| pqc migration | 1 | Post-quantum cryptography standards and migration timelines (e.g. NIST FIPS 203/204/205, NIST IR 8547) |
