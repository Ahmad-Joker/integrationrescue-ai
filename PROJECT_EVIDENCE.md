# Project evidence

A five-minute check of what IntegrationRescue does, what is measured, and what is not.
Every number links to a committed file or a command you can run.

**What it is:** an AI agent that takes a broken-integration incident (for example "customer paid for Pro, still on
Free"), investigates it with tools, reproduces it in an isolated copy, tests a minimal repair, and applies it **only
after a human approves**. It reports **VERIFIED** only when an independent verifier confirms the business state:
correct plan, exactly one charge, exactly one entitlement grant.

**What it is not:** a production system. All services (billing, webhooks, entitlements, logs) are **simulated** and
all data is fictional. There are no customers, pilots, real connectors or production traffic.
See [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

## Kinds of evidence

| Kind | Where | Status |
|---|---|---|
| Automated tests | `backend/tests` (unit, integration, adversarial), CI on every push | see "Re-checked" below |
| Lab evaluation, live model | [`evidence/eval/`](evidence/eval/) raw JSON, summary in [competition/TECHNICAL_EVIDENCE.md](competition/TECHNICAL_EVIDENCE.md) | 3 runs, free-tier `gemini-3.1-flash-lite`, 2 seeds per variant |
| Lab evaluation, rule-based baseline | same folder | 2 runs; the baseline is a hand-written program, **not** an LLM |
| Deployed demo | <https://integrationrescue-demo.onrender.com> (access code required; free plan, sleeps when idle) | fictional data only |
| Real-world usage | none | no users, pilots or interviews yet |

## Headline results (lab measurements)

| Measure | Result | Source |
|---|---|---|
| Correct diagnosis, live model | **31/31** scored runs (5 more ended in provider 429/503 errors and are excluded, never counted as success) | `scripts/summarize_evidence.py` |
| Correct outcome after the edit-schema fix, live model | **16/17** (11/11 config and trust-change repairs VERIFIED, 3/3 no-action, 2/2 outage INDETERMINATE) | runs `eval_gemini_20261031_232820`, `eval_gemini_20261101_002233` |
| Code repair by the live model | **not established**: 0/5 scored runs, 1 standalone success | same |
| False success claims / duplicate charges | **0 / 0** in 67 scored runs (31 live, 36 baseline) | same |
| Baseline (rule-based) correct outcome | 18/22 on 5 families; the 4 misses are code repair, which it does not attempt by design | `eval_deterministic_20261101_001734` |
| Cost per live incident | 10.7–17.8 model calls, 34.6k–69.1k input tokens (mean per run); $0 on the free tier, paid-tier cost not measured | same |

## Workflow and its checks

```
ticket → investigate (read-only tools) → reproduce in isolated copy → minimal patch + regression test
       → human approval (required in the public demo) → apply → independent verifier → VERIFIED / DIAGNOSED / INDETERMINATE / NO ACTION NEEDED
```

| Property | Enforced by | Test |
|---|---|---|
| No patch without human approval | approval gate in code, not prompt | `tests/integration/test_demo_mode.py`, CI container job |
| Rejected approval leaves the system untouched | state machine | demo below |
| Prompt injection in the ticket has no effect | tool policy + phase allow-list | `tests/adversarial/test_trust_boundaries.py` |
| Forged signing key is rejected | announcement check moved into code after a live run showed the model skipping it | `tests/integration/test_delivery_families.py` |
| Model outage is never reported as success | outcome rules | `tests/integration/test_provider_failures.py` |
| Duplicate deliveries / lost acks give one charge, one grant | verifier | `tests/integration/test_incident_e2e.py` |

## Re-checked independently (2026-12-27 to 2026-12-29)

Run on Windows 11, Python 3.12, from a clean clone of `main` at `f94b217`:

| Check | Result |
|---|---|
| `pytest` (backend) | 138 passed, 3 skipped (2 need POSIX resource limits, 1 needs the optional `python-pptx`) |
| `ruff check` | clean |
| `python scripts/summarize_evidence.py` | reproduces every live and baseline figure above from the raw JSON |
| Local demo, approval **y** | VERIFIED: `exactly_one_successful_charge` = 1, plan = pro, grant applied once |
| Local demo, approval **n** | DIAGNOSED; no patch applied |

Not re-run: live-model evaluations (they use the shared free-tier key and its daily quota).

## Reproduce

```powershell
./scripts/dev.ps1 install
./scripts/dev.ps1 test                     # backend tests + lint + frontend build + browser tests
backend/.venv/Scripts/python scripts/summarize_evidence.py
```

Quick start for the demo UI: see [README.md](README.md#quick-start-windows-powershell).

## Limitations that matter for reading the numbers

- Small samples: 2 seeds per variant, one inexpensive model, free-tier interruptions. Treat rates as indicative.
- The incident families and the agent were designed by the same person, so the evaluation is not a generality test.
- No comparison with a general coding agent has been run; the harness exists ([competition/COMPARISON_PROTOCOL.md](competition/COMPARISON_PROTOCOL.md)).
- Customer code runs in child processes without filesystem or network isolation; real code would need a VM-grade sandbox.

## Contributions

Built by Ahmad Essam Abdelaziz for the Create AI Agents Championship (submission window 4 Dec 2026 – 4 Jan 2027).
Design decisions are recorded in [docs/DECISION_LOG.md](docs/DECISION_LOG.md).
