# IntegrationRescue: competition summary (2026-12-05)

Category: **Best Business AI Agent**, Create AI Agents Championship (Dubai Chamber of Digital Economy).
Founder: Ahmad Essam Abdelaziz, BSc Artificial Intelligence student at AAST (expected 2027), based in Egypt.
Stage: **working prototype on simulated systems with fictional data.** No customers, pilots, interviews, revenue or
validated prices exist yet. Every figure below links to a committed file; anything not yet done is listed under
"Plans", never as a result.

## The problem
SaaS products depend on integrations (billing → webhooks → entitlements). When one breaks silently, every system
reports success while the business outcome is wrong: a customer pays for Pro and stays on Free. Today an engineer
investigates such failures by hand. *Whether this pain is frequent and costly enough to pay for is a hypothesis*: the
customer interviews that would test it have not been run (see "Validation").

## What the agent does (verified)
IntegrationRescue takes a ticket and works on a simulated copy of the customer's systems. It:
1. **Investigates with tools it chooses**: billing, entitlements, webhook deliveries, the sync service's processed
   events, logs and the integration repository (18 diagnostic tools, 6 control tools). It records hypotheses as it
   goes and confirms or refutes them.
2. **Reproduces the failure in isolation** by replaying the stored event against a copy. This never creates a charge.
3. **Proposes a bounded repair**: a policy allow-lists `tenants/*.json` and `sync/*.py`, and blocks tests and other
   files.
4. **Tests it in a sandbox**: the full suite, a newly generated regression test that must fail on the unpatched code,
   and a sandbox replay.
5. **Stops for a human**: nothing is promoted without approval. Auto-approval is refused on the public demo.
6. **Proves the outcome independently**: a read-only verifier, which agent output cannot influence, checks billing
   and entitlements directly (correct plan, exactly one charge, one grant). **Only it can say VERIFIED.** When it
   cannot know, for example because the billing ledger is down, the result is INDETERMINATE, never success.

Decision makers: **live Gemini** (`gemini-3.1-flash-lite`, free tier) as the AI agent, and a rule-based
**deterministic baseline**, which is not an LLM and is labelled as such everywhere.

## Results
### Public deployment (judge access)
- URL: https://integrationrescue-demo.onrender.com. Render free plan, access code required, fictional data.
- 2026-12-05: `scripts/verify_deployment.py` passed **15/15 with the baseline and 15/15 with live Gemini** against
  the public URL ([logs](../evidence/live/README.md#public-deployment-2026-12-05-render-free-plan)). The live run,
  `inc_5a6fd67bb1`, took 13 model calls (43,883 input / 682 output tokens), produced a one-line config repair whose
  regression test failed before the fix, passed the sandbox replay and the human approval step, and was VERIFIED.
- The same day, three more live Gemini incidents on the public URL, recorded while building the demo-video pipeline,
  each reached VERIFIED in 12–13 model calls (`inc_5ab1196eca`, `inc_45efdb1843`, `inc_8b64c6b623`). Their approvals
  were clicked by a script, and they are demonstrations, not a reliability measurement.

### Evaluation (raw files in `evidence/eval/`; details in [TECHNICAL_EVIDENCE.md](TECHNICAL_EVIDENCE.md))
| Measure | Live Gemini | Deterministic baseline |
|---|---|---|
| Correct diagnosis | **31/31** scored runs | 22/22 (latest run) |
| Expected outcome | 20/31 overall; **16/17 after the edit-schema fix** | 18/22 (latest run) |
| Config repair (payment → entitlement) | 8/8 VERIFIED after the fix, including held-out variants | — |
| Trust-change repair (rotated signing key) | 3/3 VERIFIED | — |
| Correctly doing nothing (no-action cases) | 3/3, 0 unnecessary patches | — |
| Refusing to claim success (ledger down) | 4/4 INDETERMINATE | — |
| **Code repair (schema drift)** | **0/5 scored. Not established** | — |
| False VERIFIED claims / duplicate charges | **0 / 0** across all 72 recorded runs | |
| Cost | 11–18 model calls, 35k–70k input tokens per incident; $0 on the free tier; paid-tier cost not measured | |

5 of 36 live runs failed because the model service returned 429/503. They are reported as infrastructure errors and
excluded from scores, never counted as successes.

### Engineering quality
- Backend: 119 tests pass and 2 are skipped on Windows (POSIX-only resource limits, which run in CI on Linux).
  Lint clean. Security, prompt-injection, demo-mode, provider-failure and test-isolation tests included.
- Frontend: lint, type-check, production build, 3 Playwright browser tests.
- CI (backend, frontend, container with an end-to-end judge flow): green on `61b41bd`,
  [run 47451237519](https://github.com/Ahmad-Joker/integrationrescue-ai/actions/runs/47451237519).
- Safety: access code and admin code compared in constant time; rate limit, daily live-model cap, concurrency cap; CSP
  and security headers; customer code runs in child processes with resource limits; secrets are never in git or in
  API responses (checked on the public URL).

## Validation (honest status)
- Customer interviews: **0 completed.** A complete kit is ready (target profile, outreach and consent templates,
  20-minute script, tracker): `PROBLEM_VALIDATION_PLAN.md`, `INTERVIEW_*`.
- Pricing ("pay per verified fix"), buyer persona and market size are **hypotheses**, labelled as such in the deck and
  the Business Model Canvas.
- Comparison against a general coding agent: harness built (`comparison.py`), **not yet run**.

## Plans (not results)
- Run 8–10 discovery interviews with SaaS engineering and support leads, starting in Egypt and the UK, and use the
  championship network for the UAE.
- Make code repair reliable (schema drift), and measure it on at least 6 scored runs, possibly with a stronger model.
- Run per-run OS isolation for customer code (container or micro-VM) before touching any real customer system.
- Add the remaining incident families (CRM field mapping, duplicate side effect) and a vision check on screenshots.
- Look for design partners willing to test the workflow on fictional or test-mode data.

## Known limitations
Simulated systems only, no real connectors. A single shared free-tier model key (15 live incidents a day on the demo),
and the free host sleeps when idle. Live code repair is unreliable. No per-run OS isolation. See
[docs/LIMITATIONS.md](../docs/LIMITATIONS.md).

## Submission materials
| Item | Status |
|---|---|
| Prototype + judge access | live and verified (access code sent privately) |
| Pitch deck (15 slides) | final-design candidate; URL filled; awaiting photo, email, QR image and video link |
| 2-minute demo video | recording pipeline built and tested on the public URL; founder take and voice-over to do |
| 6-minute pitch video | script timed at 5:39; to record |
| Business Model Canvas, Agent Card | written; Agent Card needs a contact email |
