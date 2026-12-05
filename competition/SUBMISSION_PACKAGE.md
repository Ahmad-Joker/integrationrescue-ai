# Submission package (prepared 2026-12-05; nothing uploaded or submitted)

Folder: `competition/submission_final/`, rebuilt with
`python scripts/build_submission_folder.py --allow-placeholders` (copies only; the originals stay where they are;
the folder is gitignored because it holds the videos). `SHA256SUMS.txt` lists a checksum for every file.

## What is confirmed, and where it comes from
| Requirement | Status | Source |
|---|---|---|
| Submit an AI Agent prototype, a pitch deck and a demo video | **confirmed** | official page https://www.dubaichamberdigital.com/en/create-ai-agents (timeline, "Submit Your Agent & Pitch Deck"; page last updated 24 Nov 2026; read 2026-12-05) |
| All submission material in English | **confirmed** | same page, FAQ "What language should I use for my submission?" |
| Submission and registration close in January 2027 | **confirmed (month only)** | same page, timeline and FAQ |
| Original solution; idea/prototype/early-MVP stage; protect personal and confidential data | **confirmed** | same page, "Participation" |
| Deadline **4 January 2027, 11:59 pm GST** (UTC+4; 9:59 pm Egypt time); submissions opened 4 December | **confirmed** | portal home page and "My entries" page, https://create-ai-agents-championship.awardsplatform.com (read 2026-12-05, signed in) |
| Only English accepted; any other language voids the entry | **confirmed** | portal entry form banner |
| Entry form sections: Start here (business name, award category, industry) · Participant Information · AI Agent Concept and Solution · Market Opportunity and Competitive Landscape · Business Model and Commercial Strategy · Technical Development and AI Architecture · Submission Materials · Terms & Conditions; all questions required unless marked optional; one team lead submits for the team | **confirmed** (section names only) | portal entry form; the sections after "Start here" unlock only after saving a draft |
| 2-minute demo and 6-minute pitch, and their maximum durations | founder-provided, **not confirmed** | portal |
| Video hosting (upload vs link), privacy setting (unlisted/public), accepted file formats and sizes | **unknown** | portal |
| Business Model Canvas and Agent Card | founder-provided, **not confirmed** | portal |
| Judge-access fields (URL, access code, instructions) | **unknown** | portal |
| Presenter's face or own voice in the pitch | **no official requirement found**; "face visible" was only our internal checklist | official page has no such rule |

The submission portal is the Award Force site above (not `connect.dubaichamber.com`). The contents of the seven
sections after "Start here" (video limits, upload fields, formats, judge access) are still unread: they appear only
after a draft entry is saved.

## Files to enter in the portal
| Portal item (expected) | File in `submission_final/` | Notes |
|---|---|---|
| Pitch deck | `01_IntegrationRescue_Pitch_Deck.pdf` (and `.pptx` if editable files are accepted) | approved V2, 15 slides; PDF is the safer format |
| 6-minute pitch video | `02_IntegrationRescue_Pitch_6min.mp4` (5:44, 1920×1080, H.264/AAC, 45 MB) + `02_…en.srt` | demo 0:00–1:52, then Ahmad on camera with the slides; captions also embedded |
| 2-minute demo video | `03_IntegrationRescue_Demo_2min.mp4` (1:52, 8 MB) + `03_…en.srt` | real Gemini-powered run on the public demo |
| Business Model Canvas | `04_Business_Model_Canvas.pdf` (one page) | hypotheses labelled [H] |
| Agent Card | `05_Agent_Card.pdf` | contact email left out (none provided) |
| Judge instructions | `06_Judge_Access.pdf` | contains no access code |
| Technical Documentation (optional, PDF) | `07_Technical_Documentation.pdf` (8 pages) | overview + workflow diagram, technology, evaluation results, then `docs/ARCHITECTURE.md`, `SECURITY_MODEL.md`, `LIMITATIONS.md` |

## Links and text to enter
| Field | Value |
|---|---|
| Prototype URL | https://integrationrescue-demo.onrender.com |
| Access code | the `IR_ACCESS_TOKEN` value in your gitignored `.env.render`. Paste it **only** into a private judge-access field, never into a public description |
| Repository | https://github.com/Ahmad-Joker/integrationrescue-ai (public). Note: it is at commit `d9231ac`; the V2 deck, the recording tools and today's doc updates are local until you approve a commit and push |
| Category | Best Business AI Agent |
| Founder | Ahmad Essam Abdelaziz, BSc Artificial Intelligence student, AAST (expected 2027), based in Egypt |
| Judge instructions (short) | "Open the URL (the free host may take a minute to wake), enter the access code, then New incident → 'Paid for Pro, still on Free' → Live AI agent (Gemini) → Create and investigate. Approve the repair yourself on the Repair tab; the Verification tab shows the independent check. All data is simulated and fictional. 15 live-AI runs per day are shared by all judges; the labelled rule-based baseline always works." |
| Video links | fill in after you upload and approve (see below) |

## Video upload settings (if the portal asks for links rather than files)
Recommended until the portal says otherwise: YouTube, **Unlisted**, "No, it's not made for kids", English, captions
uploaded from the `.srt` file (Subtitles → Add language → English → Upload file → With timing), comments off,
no monetisation. Check each video plays in a private browser window before pasting the link.

**Demo video.** Title: `IntegrationRescue – 2-minute live demo (real Gemini-powered run)`
> IntegrationRescue is an AI agent that investigates a broken SaaS integration ("paid for Pro, still on Free"),
> tests a bounded repair in an isolated copy, waits for a human to approve it, and lets an independent read-only
> verifier prove the business outcome.
> This is a recording of a real Gemini-powered run (gemini-3.1-flash-lite) on our public demo on 5 December 2026:
> incident inc_c2128855e6, 13 model calls, approved by a human, VERIFIED by the independent check. The
> investigation path was chosen by the model, not replayed from our rule-based baseline. Every system, customer
> and payment is simulated and fictional. Working prototype; code repairs are not reliable yet.
> Repository: https://github.com/Ahmad-Joker/integrationrescue-ai

**Pitch video.** Title: `IntegrationRescue – 6-minute pitch (Create AI Agents Championship)`
> 0:00–1:52 the live demo; 1:52–5:44 Ahmad Essam Abdelaziz presents the problem, how the agent works, the
> evaluation results and the plan.
> Results quoted are from simulated incidents with fictional data (live Gemini tests, 31 Oct – 1 Nov 2026): 31/31
> scored incidents diagnosed correctly; 16 of 17 runs reached the expected outcome after one tool fix; 11/11
> configuration and trust repairs verified; zero false success claims; zero duplicate charges; code repair 0/5,
> not reliable yet. Pricing and market entry are hypotheses and a plan; no customers or pilots yet.
> Prototype: https://integrationrescue-demo.onrender.com (access code supplied to judges privately).

## Still needed from you
1. **Portal login**: read the deadline day and timezone, video limits, hosting/privacy rules, accepted formats,
   required documents and judge-access fields; tell me any that differ and I adjust the package.
2. **Contact email** (only if the portal or the Agent Card needs one): a public address you choose. It is left
   out today rather than invented.
3. **Upload approval** for the two videos (and the settings above).
4. **Commit and push approval**, so the public repository judges see includes the V2 deck and current docs.
5. **Final submission approval.**
