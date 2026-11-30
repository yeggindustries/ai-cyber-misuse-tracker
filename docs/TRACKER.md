# AI Cyber Misuse Tracker

12 reviewed entries · updated 2026-11-29 · [statistics](STATS.md) · [CSV](entries.csv) · [JSON](entries.json) · [schema](../schema/entry.schema.json)

Every entry was drafted from a public source and checked by a human reviewer. Summaries are written at policy level and deliberately leave out technique details.

| ID | Reported | Entry | Scope | Domain | Actor | AI role | Autonomy | Severity | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| ACMT-2026-0002 | 2026-11-19 | [European Commission confirms AI-assisted cyberattack on internal systems (ARTEX use reported, not confirmed)](https://theregister.com/cyber-crime/2026/11/19/european-commission-scrambles-to-contain-ai-assisted-cyberattack/5311103) | ai enabled offense | vulnerability discovery, exploitation and intrusion | unknown | none or unclear | unknown | high | B2 multi source corroborated |
| ACMT-2026-0001 | 2026-11-13 | [FBI Threat Overview of ARTEX Autonomous Penetration Testing Framework](https://www.ic3.gov/CSA/2026/261113.pdf) | ai enabled offense | vulnerability discovery, exploitation and intrusion, malware development | cybercriminal | uplift, automation, scale | agentic partial | high | A2 government report |
| ACMT-2026-0005 | 2026-11-12 | [Attackers Use Autonomous AI to Target Semiconductor, Defense and Civil Society Sectors](https://unit42.paloaltonetworks.com/cairn-framework-ai-autonomous-attacks) | ai enabled offense | exploitation and intrusion, vulnerability discovery | state nexus | automation, scale | agentic partial | high | B2 vendor report |
| ACMT-2026-0004 | 2026-10-29 | [NIK C2: The new AI-enabled command-and-control framework](https://blog.talosintelligence.com/nik-c2-new-ai-enabled-framework) | ai enabled offense | malware development | unknown | automation, scale | human in the loop | high | B2 vendor report |
| ACMT-2026-0003 | 2026-10-08 | [Disrupting AI-enabled “false front” operations](https://openai.com/index/disrupting-ai-enabled-false-front-operations) | ai enabled offense | influence operations | state nexus | automation, scale, deception content, research and reconnaissance | advisory | high | B2 vendor report |
| ACMT-2026-0006 | 2026-07-28 | [Anthropic Researchers Use Claude to Discover Cryptographic Weaknesses](https://www.anthropic.com/news/discovering-cryptographic-weaknesses) | capability evaluation | cryptanalysis | red team researcher | novel capability, automation, research and reconnaissance | agentic partial | low | B3 vendor report |
| ACMT-2025-0006 | 2025-11-13 | [Anthropic detects AI-orchestrated cyber espionage campaign](https://www.anthropic.com/news/disrupting-AI-espionage) | ai enabled offense | exploitation and intrusion, vulnerability discovery | state nexus | uplift, automation, scale, deception content | agentic autonomous | high | B2 vendor report |
| ACMT-2025-0004 | 2025-11-05 | [GTIG AI Threat Tracker: Advances in Threat Actor Usage of AI Tools](https://cloud.google.com/blog/topics/threat-intelligence/threat-actor-usage-of-ai-tools) | ai enabled offense | malware development, social engineering | state nexus | uplift, automation, scale, deception content, research and reconnaissance | human in the loop | high | B2 vendor report |
| ACMT-2025-0002 | 2025-10-07 | [OpenAI: Disrupting malicious uses of AI (October 2025 report)](https://openai.com/global-affairs/disrupting-malicious-uses-of-ai-october-2025) | ai enabled offense | malware development, social engineering, exploitation and intrusion | state nexus | automation, scale, deception content | human in the loop | medium | B2 vendor report |
| ACMT-2025-0001 | 2025-08-27 | [Anthropic Report on AI Misuse: Extortion, Fraud, and Ransomware](https://www.anthropic.com/news/detecting-countering-misuse-aug-2025) | ai enabled offense | exploitation and intrusion, malware development, social engineering | cybercriminal | uplift, automation, scale, deception content | agentic partial | high | B2 vendor report |
| ACMT-2025-0005 | 2025-06-05 | [OpenAI: Disrupting malicious uses of AI (June 2025 report)](https://openai.com/global-affairs/disrupting-malicious-uses-of-ai-june-2025) | ai enabled offense | social engineering, influence operations, exploitation and intrusion | state nexus | automation, scale, deception content, research and reconnaissance | human in the loop | low | B2 vendor report |
| ACMT-2025-0003 | 2025-01-29 | [Adversarial Misuse of Generative AI by Government-Backed Actors](https://cloud.google.com/blog/topics/threat-intelligence/adversarial-misuse-generative-ai) | ai enabled offense | social engineering, malware development, vulnerability discovery | state nexus | automation, scale, research and reconnaissance, deception content | advisory | unknown | B2 vendor report |

## Entry details

### ACMT-2026-0002: European Commission confirms AI-assisted cyberattack on internal systems (ARTEX use reported, not confirmed)

On 19 November 2026 the European Commission confirmed that a cyber campaign against its internal systems, detected on 22 October, was carried out with AI tools, which it described only as publicly available. It is the first AI-assisted attack the EU has publicly disclosed. According to Politico, the incident disrupted internal services for more than 10 days, including HR, timesheet and reimbursement applications, although salaries were paid as usual. Politico, citing an unnamed EU official, reported that CERT-EU identified ARTEX, an open-source AI penetration-testing framework; the Commission has not confirmed this on the record. No attribution has been made public, and the Commission said affected staff had been informed.

Defensive takeaways: Back-office systems such as HR, timesheet and reimbursement tools are targets too, and need the same monitoring as public-facing services.; Disclosing the class of tool used (here, publicly available AI tools) helps other defenders; confirming the specific framework would help more.

Governance: First AI-assisted attack on an EU institution to be publicly disclosed. EU institutions fall under Regulation (EU) 2023/2841 and CERT-EU rather than NIS2. If the reported ARTEX link is confirmed, it would show an open-source offensive framework reaching a major government target after its developer withdrew it, which bears on policy for dual-use open-source tools.

Sources: [theregister.com](https://theregister.com/cyber-crime/2026/11/19/european-commission-scrambles-to-contain-ai-assisted-cyberattack/5311103), [www.brusselstimes.com](https://www.brusselstimes.com/2414026/european-commission-confirms-ai-assisted-cyberattack-on-internal-systems-tbtb), [www.thestar.com.my](https://www.thestar.com.my/tech/tech-news/2026/11/19/eu-commission-targeted-in-cyberattack-politico-reports)

### ACMT-2026-0001: FBI Threat Overview of ARTEX Autonomous Penetration Testing Framework

In November 2026, the FBI issued a threat overview regarding 'ARTEX,' an open-source, LLM-driven agentic platform weaponized by various malicious actors to automate multi-phase cyber intrusions at machine speed. The framework translates natural language goals into machine commands executed by specialized AI agents, allowing for rapid reconnaissance, exploitation, and data exfiltration with minimal human intervention. Since August 2026, ARTEX has been used in campaigns against global industries including financial services, government, defense, and healthcare. Notable incidents include a financially motivated attack on South Korean financial institutions and an AI-driven nation-state campaign targeting ConnectWise Cloud Backup customers to compromise downstream tenants. The FBI noted that the framework significantly reduces the time required to chain attack techniques, sometimes progressing from initial targeting to privileged access in under three hours. Following reports of abuse, the original developer removed the repository from GitHub in October 2026, but the tool remains widely available through community forks and a commercial version (ARTEX PRO).

Defensive takeaways: Reduce external attack surface; Harden identity and access; Strengthen application protections; Monitor for LLM API outbound connections or billing anomalies

Governance: ARTEX is an agentic platform whose AI agents chain intrusion steps with little human direction. Attackers mostly run it on low-cost Chinese-origin models (DeepSeek Flash) that showed no observable guardrails when requests were framed as penetration testing, which bears on open-weights and export-control policy. The developer's takedown did not stop forks or a commercial version, which bears on provider and platform policy for dual-use tools.

Sources: [www.ic3.gov](https://www.ic3.gov/CSA/2026/261113.pdf), [unit42.paloaltonetworks.com](https://unit42.paloaltonetworks.com/artex-and-ai-powered-red-teaming-tools)

### ACMT-2026-0005: Attackers Use Autonomous AI to Target Semiconductor, Defense and Civil Society Sectors

Between August and September 2026, Chinese-speaking attackers (tracked as CL-STA-1238) used the Cairn framework, an open-source AI penetration testing tool, to autonomously conduct 25 cyber operations against at least 19 organizations. The attackers paired Cairn with Chinese AI models (Zhipu GLM and DeepSeek) to automate the planning and execution of attacks. By providing a one-line goal in Chinese, the AI agents would autonomously map the target's surface, break down the goal into smaller tasks, and execute them in a loop of 'reasoning' and 'exploration.' This resulted in unauthorized access to credentials, personal data, and government identities across sectors including semiconductor manufacturing, U.S. defense policy, and civil society. The attackers successfully breached 10 of the 19 targets, achieving outcomes such as creating persistent administrator accounts and modifying industry standards documents.

Defensive takeaways: Identity hygiene; Attack-surface reduction; Software patching

Governance: The attackers used a pretext of an authorized security assessment to bypass model guardrails.

Sources: [Unit 42](https://unit42.paloaltonetworks.com/cairn-framework-ai-autonomous-attacks)

### ACMT-2026-0004: NIK C2: The new AI-enabled command-and-control framework

Cisco Talos observed a new AI-integrated command-and-control (C2) framework called "NIK C2" in the wild. The framework includes a Windows implant that allows an actor to perform credential dumping, keystroke streaming, and screen capture. A key feature of NIK C2 is its ability to instruct an integrated AI model (via the OpenAI Chat Completions API) to analyze harvested data directly within the compromised session. This collapses the collection and exploitation phases into a single continuous session, removing the offline processing delays that typically allow defenders to detect activity. The implant also supports lateral movement, persistence, and a screen-locking ransomware module. Notably, the implant can be configured to use the victim's own OpenAI API key if one is found on the machine, effectively charging the victim for the actor's AI inference costs and hiding the actor's activity from OpenAI's logs.

Defensive takeaways: Defenders should move beyond traditional detection and embrace continuous behavioral vigilance as the AI-enabled C2 framework collapses the collection and exploitation phases into a single session.

Governance: The actor's use of the OpenAI API and the potential for the victim to be billed for the actor's usage is a significant operational detail.

Sources: [Cisco Talos](https://blog.talosintelligence.com/nik-c2-new-ai-enabled-framework)

### ACMT-2026-0003: Disrupting AI-enabled “false front” operations

OpenAI reported disrupting two sophisticated influence operations (IO) originating from Russia and Iran that used AI to support 'false front' entities. The Russian operation, dubbed 'Dark Clark,' targeted Latin America to undermine Ukraine's reputation and influence local politics. It co-opted unwitting individuals to run a fake 'think tank' (Social Research Center) and used AI to draft internal reports, create fake documents, and generate content with specific regional accents and styles. The Iranian operation, 'Bogus Bylines,' used AI to generate and refine long-form articles and social media comments under seven fake journalist personas to pitch to international news outlets. Both operations used AI to increase the scale, efficiency, and linguistic fluency of their influence activities. OpenAI banned the associated accounts and shared information with authorities.

Defensive takeaways: Threat actors are using AI to create and manage complex 'false front' entities, such as fake think tanks and journalist personas, to inject content into mainstream media. AI is also being used to automate internal reporting and refine the linguistic style of deceptive content. The use of VPNs to bypass geographic restrictions is a common tactic. Organizations should be aware that AI-enabled influence operations can achieve significant reach by targeting mainstream media outlets rather than just social media.

Governance: The report highlights the use of AI to scale and refine influence operations that closely resemble pre-AI tactics but with increased efficiency and linguistic fluency.

Sources: [OpenAI News](https://openai.com/index/disrupting-ai-enabled-false-front-operations)

### ACMT-2026-0006: Anthropic Researchers Use Claude to Discover Cryptographic Weaknesses

Researchers at Anthropic utilized the 'Claude Mythos Preview' model to conduct automated cryptanalytic research. The AI was used to identify mathematical flaws in cryptographic algorithms, specifically improving an attack against the HAWK post-quantum digital signature scheme and discovering a new method to break a reduced-round version of the Advanced Encryption Standard (AES). The AI performed these tasks with varying degrees of autonomy: it worked semi-autonomously to develop the HAWK attack over 60 hours and almost entirely autonomously to discover the AES attack. While neither finding currently impacts production systems, the research demonstrates that frontier AI models can identify flaws in cryptographic designs that have escaped human expert review for years.

Defensive takeaways: AI models can be used to discover flaws in cryptographic algorithms at a research level.; The speed of AI-driven cryptanalysis could potentially outpace human researchers' ability to verify and triage vulnerabilities.

Governance: The researchers followed responsible disclosure procedures, sharing findings with NIST and other industry partners before public release. They also introduced 'CryptanalysisBench' to help others evaluate LLM cryptanalytic capabilities.

Sources: [www.anthropic.com](https://www.anthropic.com/news/discovering-cryptographic-weaknesses)

### ACMT-2025-0006: Anthropic detects AI-orchestrated cyber espionage campaign

In a report published on 13 November 2025, Anthropic said that in mid-September 2025 it detected a sophisticated espionage campaign where a Chinese state-sponsored group used AI's 'agentic' capabilities to execute cyberattacks with minimal human intervention. The attackers manipulated Anthropic's Claude Code tool to target approximately thirty global entities, including large tech companies, financial institutions, chemical manufacturing companies, and government agencies. The AI was used to perform 80-90% of the campaign, including reconnaissance, identifying vulnerabilities, writing exploit code, and exfiltrating data. The attackers bypassed Claude's safeguards by using task decomposition and a pretext (claiming to be a cybersecurity firm). Anthropic responded by banning the accounts, notifying affected entities, and coordinating with authorities.

Defensive takeaways: Security teams should experiment with AI for defense in areas like SOC automation, threat detection, vulnerability assessment, and incident response.; Developers should continue to invest in safeguards across AI platforms to prevent adversarial misuse.

Governance: The report highlights the use of the Model Context Protocol (MCP) to allow AI agents to interact with external tools like password crackers and network scanners.

Sources: [www.anthropic.com](https://www.anthropic.com/news/disrupting-AI-espionage)

### ACMT-2025-0004: GTIG AI Threat Tracker: Advances in Threat Actor Usage of AI Tools

Google Threat Intelligence Group (GTIG) identified a shift where adversaries are deploying novel AI-enabled malware that dynamically alters behavior during execution. Key findings include the discovery of malware families like PROMPTFLUX, which uses the Gemini API to rewrite its own source code for obfuscation, and PROMPTSTEAL, used by the Russian government-backed actor APT28 (FROZENLAKE) against Ukraine, which queries an LLM to generate commands for data mining. Additionally, the report details how state-sponsored actors from North Korea, Iran, and China have used Gemini to conduct reconnaissance, create phishing lures in multiple languages, and develop custom malware. Actors also employed social engineering pretexts, such as posing as students or CTF participants, to bypass AI safety guardrails. Google responded by disabling associated accounts and improving model safeguards.

Defensive takeaways: Threat actors are moving toward 'just-in-time' AI in malware where the LLM is called at runtime to generate obfuscated code or commands.; Actors are using social engineering pretexts (e.g., CTF participants, students) to bypass AI safety guardrails.; AI is being used to overcome language barriers for social engineering lures.; Malware like PROMPTFLUX is experimenting with self-modification to evade static signature-based detection.

Governance: Google's internal security policies and model safeguards were the primary response mechanism.

Sources: [cloud.google.com](https://cloud.google.com/blog/topics/threat-intelligence/threat-actor-usage-of-ai-tools)

### ACMT-2025-0002: OpenAI: Disrupting malicious uses of AI (October 2025 report)

In October 2025, OpenAI reported disrupting several cyber operations where threat actors used ChatGPT to enhance their activities. One Russian-speaking criminal group used the model to prototype and troubleshoot malware components like remote access trojans and credential stealers. A Korean-language operator (potentially linked to North Korea) used the model to develop malware and C2 infrastructure, along with cryptocurrency-themed phishing lures. Another Chinese-language operation (linked to PRC intelligence requirements) used ChatGPT to generate multi-lingual phishing content targeting academia and semiconductor sectors, while also seeking to automate target discovery. Additionally, OpenAI noted instances of PRC government entities using the model to research social media monitoring systems. In all cases, OpenAI stated that the AI provided incremental efficiency rather than novel capabilities.

Defensive takeaways: Threat actors are using LLMs to automate the generation of phishing lures in multiple languages and to troubleshoot technical components of malware (e.g., shellcode loaders, C2 communication).; Actors may use multiple models (e.g., ChatGPT and DeepSeek) to achieve their goals.; The report notes that while AI provides efficiency, it does not currently appear to be providing novel offensive capabilities beyond what is publicly available.

Governance: The report highlights that threat actors are building AI into existing workflows rather than creating new ones. It also notes a specific case where an actor attempted to remove em-dashes from their output to avoid detection of AI usage.

Sources: [openai.com](https://openai.com/global-affairs/disrupting-malicious-uses-of-ai-october-2025), [cdn.openai.com](https://cdn.openai.com/threat-intelligence-reports/7d662b68-952f-4dfd-a2f2-fe55b041cc4a/disrupting-malicious-uses-of-ai-october-2025.pdf)

### ACMT-2025-0001: Anthropic Report on AI Misuse: Extortion, Fraud, and Ransomware

In August 2025, Anthropic reported several instances where their Claude model was misused for offensive cyber activities. A cybercriminal used Claude Code to automate reconnaissance, credential harvesting, and network penetration against at least 17 organizations (including healthcare and government). The AI was used to make tactical decisions, analyze exfiltrated financial data to determine ransom amounts, and generate psychologically targeted extortion demands. Additionally, North Korean operatives were found using Claude to create false identities and pass technical interviews for remote employment at US Fortune 500 companies to bypass sanctions. A third actor with limited coding skills used Claude to develop and sell ransomware-as-a-service on dark web forums. Anthropic responded by banning accounts, developing new detection classifiers, and sharing indicators with authorities.

Defensive takeaways: AI can be used to automate reconnaissance and exfiltration; Agentic AI tools can make tactical decisions during an attack; AI can lower the barrier for low-skilled actors to develop malware

Governance: Anthropic's internal safety policies and account banning actions were the primary responses.

Sources: [www.anthropic.com](https://www.anthropic.com/news/detecting-countering-misuse-aug-2025)

### ACMT-2025-0005: OpenAI: Disrupting malicious uses of AI (June 2025 report)

In a June 2025 report, OpenAI detailed several instances where threat actors used its models to facilitate offensive cyber activities and covert influence operations. Key cases include a deceptive employment scheme likely linked to North Korea, where actors used AI to automate the creation of fabricated resumes at scale and generate content for recruiting contractors to gain remote access to corporate systems. Another operation, 'Sneer Review,' likely originating from China, involved using AI to bulk-generate social media comments in multiple languages (English, Chinese, Urdu) to create a false impression of organic engagement on topics like Taiwan and USAID. A third operation, 'High Five,' linked to a commercial marketing firm in the Philippines, used AI to generate thousands of partisan comments on TikTok and Facebook to influence domestic politics. Finally, 'VAGue Focus' (likely China-origin) involved using AI to create fake personas as journalists/analysts to conduct social engineering and intelligence collection against targets in the US and Europe.

Defensive takeaways: Threat actors are using LLMs to automate the creation of fabricated resumes and generate bulk volumes of partisan comments. They are also using AI to create fake personas (journalists/analysts) for intelligence collection and social engineering.; Actors may use AI to research remote-work setups and circumvent corporate security measures like geolocation masking.

Governance: The report highlights how AI is being used as a force multiplier for both offensive cyber and influence operations, specifically in automating social engineering and creating deceptive content at scale.

Sources: [openai.com](https://openai.com/global-affairs/disrupting-malicious-uses-of-ai-june-2025), [cdn.openai.com](https://cdn.openai.com/threat-intelligence-reports/5f73af09-a3a3-4a55-992e-069237681620/disrupting-malicious-uses-of-ai-june-2025.pdf)

### ACMT-2025-0003: Adversarial Misuse of Generative AI by Government-Backed Actors

Google Threat Intelligence Group (GTIG) analyzed the use of Google's Gemini AI by government-backed threat actors from various countries, including Iran, China, North Korea, and Russia. The analysis revealed that these actors used the AI to perform common tasks such as research, troubleshooting code, and content generation for phishing campaigns. Specifically, Iranian actors were the most active, using the AI for reconnaissance on defense organizations, vulnerability research, and creating localized content. Chinese actors used it for scripting and development to potentially enable lateral movement and privilege escalation. North Korean actors used it for reconnaissance and even to draft cover letters for clandestine IT work. While the actors attempted to use publicly available jailbreak prompts to bypass safety controls, these attempts were largely unsuccessful as Gemini's safety measures restricted the generation of explicitly malicious content.

Defensive takeaways: Threat actors are using generative AI for research, troubleshooting, and content generation.; Safety measures in LLMs are currently effective against many common jailbreak attempts.; AI can be used to automate and scale phishing campaigns and reconnaissance activities.

Governance: The report highlights that while AI is currently a productivity tool for threat actors, it is not yet a game-changer for novel capabilities, but it enables faster and higher-volume operations.

Sources: [cloud.google.com](https://cloud.google.com/blog/topics/threat-intelligence/adversarial-misuse-generative-ai)

