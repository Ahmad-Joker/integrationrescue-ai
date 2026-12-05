# Six-minute pitch script

Structure: **0:00–1:52** the finished two-minute live Gemini demo (`competition/video/take_2026-12-05T00-49-52/final.mp4`,
script [DEMO_SCRIPT_2_MIN.md](DEMO_SCRIPT_2_MIN.md)), then **1:52–6:00** Ahmad Essam Abdelaziz on camera with the
slides of the approved deck **`IntegrationRescue_Championship_V2.pptx`** (12 of its 15 slides; the title, demo and
architecture slides are left out). The teleprompter deck is `IntegrationRescue_Pitch_Recording_V2.pptx`. The
presentation narration is counted by
`python scripts/script_timing.py competition/PITCH_SCRIPT_6_MIN.md`; results are in [PITCH_TIMING.md](PITCH_TIMING.md).
Target: finish between 5:40 and 5:55. Speak plainly, look at the camera, and pause on the numbers.

Narration rewritten for V2 on 2026-12-05: every number matches TECHNICAL_EVIDENCE.md; simulated systems and fictional
data are named; the code-repair limitation (0/5 scored) stays; category comparisons are worded as where tools
typically stop, not as competitor claims; customer discovery is described as the next step (no interviews have
happened); pricing and market entry are stated as a hypothesis and a plan. When real interview evidence exists, the
slide 3 line can carry counts, for example "6 of 10 teams we interviewed had this in the last six months". The 🔗 line is only
said once a public deployment has passed `verify_deployment.py`; otherwise skip it (the timing below includes it).
That condition is met: https://integrationrescue-demo.onrender.com passed 15/15 deterministic and 15/15 live Gemini on
2026-12-05, so say it, and re-check that the demo is awake on the day you record.

| Time | Slide | Narration |
|---|---|---|
| 0:00–1:52 | Demo video (slide 7) | (the finished demo, its own narration) |
| 1:52–2:11 | 2 The incident | "What you just saw is a failure the dashboards didn't flag. In our simulation, the customer paid, every system reported success, and the customer still couldn't use what they paid for. Then an engineer spends hours tracing it across billing, webhooks, code and access data." |
| 2:11–2:31 | 3 Who has it | "We believe this can hit any software company whose billing controls product access, especially small teams with no billing specialist. Support feels it first, then engineering, then finance through refunds. That's a hypothesis: customer discovery is our next step, to measure how often it happens." |
| 2:31–2:47 | 4 The missing layer | "Many tools stop at a technical signal. Monitoring sees a 202. Alert-driven tools wait for an alert, and here none fires. A coding assistant can write a patch, but passing tests don't show that the customer actually got access." |
| 2:47–3:23 | 5–6 Solution and workflow | "IntegrationRescue is an AI agent that works like a careful engineer. It forms hypotheses, checks each system, reproduces the failure in a simulated copy and proposes the smallest fix. It tests it, and asks a human to approve. Then a separate verifier, which the AI cannot influence, checks the business result: right plan, one charge, one grant. That's why it's an agent and not an automation: it decides what to investigate, whether a fix is needed at all, and when it can't know." |
| 3:23–3:52 | 9 Evidence | "We measure this, on simulated incidents with fictional data. In live tests with Google Gemini, the agent diagnosed all 31 scored incidents correctly. After one fix to our tools, it reached the expected outcome in 16 of 17 runs, and all 11 configuration and trust repairs were verified. Zero false success claims, zero duplicate charges. Code repairs are not reliable yet: zero of five scored. We publish that too." |
| 3:52–4:16 | 10 Safety | "Safety lives in code, not in the prompt. In one live test, the AI trusted a webhook signing key that billing had never announced. We didn't just change the prompt. We made the system reject that change, whatever the model says. Every repair needs human approval, and only the independent check can say verified." |
| 4:16–4:31 | 11 The difference | "Our difference is the finish line: a verified business outcome, not just passing tests. Each incident family has hidden ground truth, so reliability can be measured, and we expect that library to grow with every design partner." |
| 4:31–4:44 | 12 Business model | "We plan to charge for outcomes: a platform fee, plus a fee per verified fix, and nothing for a guess. That pricing is a hypothesis we'll test with design partners." |
| 4:44–5:03 | 13 Market entry | "I'm based in Egypt, so the plan is to start customer discovery there and in the UK, through my own network. This championship could open the UAE ecosystem as an expansion market. The product itself is global: connectors follow billing platforms, not borders." |
| 5:03–5:13 | 14 Roadmap | "Today it's a working prototype on simulated systems with fictional data. Next come customer discovery, real read-only connectors, stronger code repair and design-partner pilots." |
| 5:13–5:32 | 15 Founder and ask | "I'm Ahmad Essam Abdelaziz, an artificial-intelligence student at AAST and an AI-agent developer. I built this because agents are only useful when their results can be trusted. We're looking for design partners: SaaS engineering teams willing to test the workflow on fictional or test-mode data." |
| 5:32–5:43 | 15 Close | "🔗 Judges can try the live demo at the link on screen. When software breaks between systems, IntegrationRescue fixes it, and proves it. Thank you." |

## Delivery notes
- The face must be visible from 1:52 to the end (picture-in-picture over slides is fine).
- Never say "customers", "pilots", "traction" or any market size until real evidence has been added (see
  PROBLEM_VALIDATION_PLAN). The ask is for design partners; there are no existing customers.
- Location: Ahmad is based in Egypt. Do not imply he lives in the UAE or has a UAE network.
- If asked "is it live?": "The demo is a recording of a real Gemini-powered run. The agent produced the investigation
  path; it was not replayed from the baseline." Keep the raw recording.
- No 🔗 line without a verified public URL.

## Required pitch topics: where each one is covered
| Topic | Covered by |
|---|---|
| The integration failure problem | demo opening; slide 2 "The incident"; slide 3 "Who has it" |
| How IntegrationRescue works | demo (investigate → reproduce → sandbox repair → approval → verify); slides 5–6 |
| The genuine AI capability | demo banner and caption "Real Gemini-powered run"; slide 5–6 line "it decides what to investigate, whether a fix is needed at all, and when it can't know" |
| The independent verification differentiator | demo verification shot; slides 5–6 ("a separate verifier, which the AI cannot influence"); slide 10 |
| Real evaluation results and limitations | slide 9: 31/31 diagnoses, 16/17 outcomes after the tool fix, 11/11 config and trust repairs, 0 false success, 0 duplicate charges, code repair 0/5 (all from TECHNICAL_EVIDENCE.md); slide 14 "prototype on simulated systems with fictional data" |
| Target customers and business model | slide 3 (B2B SaaS teams whose billing controls access; support, engineering, finance; a hypothesis, customer discovery next); slide 12 (pricing hypothesis, stated as a hypothesis); slide 15 ask for design partners |
| Competitive positioning | slide 4 (many tools stop at a technical signal: monitoring, alert-driven tools, coding assistants; no claim that they cannot do more); slide 11 (the finish line is a verified business outcome; incident families with hidden ground truth) |
| Why it matters and what happens next | slide 2 (a customer who paid loses access, unnoticed); slide 14 roadmap (customer discovery, read-only connectors, stronger code repair, design-partner pilots); slide 15 ask and close |
