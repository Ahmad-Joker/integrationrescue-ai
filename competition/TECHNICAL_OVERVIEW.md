# IntegrationRescue: technical documentation

IntegrationRescue is an AI agent that investigates broken SaaS integrations (for example "I paid for Pro but I'm
still on Free"), reproduces the failure, tests a bounded repair in an isolated copy, waits for a human to approve it,
and lets an independent read-only verifier prove the business outcome. It is a working competition prototype that runs
on **simulated systems with fictional data**; it has no customers, pilots or revenue.

Prototype: <https://integrationrescue-demo.onrender.com> (access code supplied privately) · Source:
<https://github.com/Ahmad-Joker/integrationrescue-ai>

## Workflow
```
 Support ticket ("paid for Pro, still on Free") + optional logs/screenshots   [untrusted data]
        │
        ▼
 1 OBSERVE    AI (Gemini, function calling) picks from 18 read-only diagnostic tools:
              billing ledger · webhook deliveries · entitlements · logs · integration code
        │
        ▼
 2 REASON     hypotheses confirmed or refuted with evidence → diagnosis (root cause + file)
        │
        ├──► no fault found / unsafe / unknowable → NO ACTION · DIAGNOSED · INDETERMINATE (honest ending)
        ▼
 3 TEST       code reproduces the failure in an isolated copy
              AI proposes the smallest patch → policy check (allow-list, size, forbidden code)
              → regression test must FAIL before and PASS after → full test suite → replay stored event
        │       (rejected? up to 3 attempts)
        ▼
 4 APPROVE    a human reviews diff, risk, tests and replay  ──► reject = nothing changes
        │
        ▼
 5 PROMOTE    patch applied to the live (simulated) system, stored event redelivered (never a new charge)
        │
        ▼
 6 VERIFY     independent verifier, read-only, expected state from the billing ledger (never from the AI):
              invoice paid · exactly one charge · correct plan · access granted exactly once
        │
        ▼
 VERIFIED only if every check passes; full audit timeline and report kept
```

**Division of responsibility.** The model decides *what to investigate* and *how to repair*. Deterministic code
decides *what is allowed* (typed, phase-gated tools; patch policy; budgets of 40 tool calls, 3 patch attempts and a
model-call cap per incident). A human decides *whether to promote*. Only the verifier decides *whether it is fixed*.

## Technology
| Layer | Choice |
|---|---|
| Agent, tools, policy, verifier, API | Python 3.12, FastAPI, Pydantic, Uvicorn; custom orchestrator (state machine, no agent framework) |
| AI model | Google Gemini `gemini-3.1-flash-lite` via REST function calling. A Claude provider is implemented but tested only with a fake client. A deterministic rule-based baseline (**not an LLM**, always labelled) is used for tests, CI and comparison |
| Simulated systems | SQLite per incident: billing ledger, webhook deliveries, entitlements, logs; a fictional customer integration repository |
| Dashboard | TypeScript, React 19, Vite |
| Quality | pytest (139 backend tests passing on 5 Dec 2026), Playwright end-to-end, Ruff, Oxlint, GitHub Actions CI incl. container build |
| Deployment | One Docker container on Render (free plan), access code, rate limits, daily cap on live AI runs |

## Evaluation results (simulated incidents, fictional data)
Incident families have hidden ground truth that the agent never sees, including held-out variants. Live Gemini runs
of 31 Oct – 1 Nov 2026 (`evidence/eval/`):

| Measure | Result |
|---|---|
| Correct diagnosis | 31 of 31 scored incidents |
| Expected outcome reached (after one tool-schema fix) | 16 of 17 runs |
| Configuration and trust repairs verified | 11 of 11 |
| Code repairs verified | **0 of 5: not reliable yet** |
| False success claims · duplicate charges | 0 · 0 across all 72 recorded runs (36 baseline, 36 live) |
| Runs lost to model-service errors | 5, excluded and reported, never counted as fixes |
| Median time per investigation | 28–59 seconds |
| Public deployment end-to-end check (5 Dec 2026) | 15 of 15 with the baseline and with live Gemini (`evidence/live/`) |

Samples are small (2 seeds per variant) and use one model on a free tier: indicative, not production reliability.
No comparison against a general coding agent has been run yet (the harness exists).

The following pages are the repository's architecture, security model and limitations documents, unchanged.
