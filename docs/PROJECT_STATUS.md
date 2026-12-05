# Project status (updated 2026-11-18)

**Phase:** competition prototype, submission preparation. Core loop complete. Public demo mode and container are
deployed on Render's free plan at https://integrationrescue-demo.onrender.com (verified 2026-12-05). Business validation has not started.

## Verified on 2026-11-18 (details: [VERIFICATION_REPORT.md](VERIFICATION_REPORT.md))
- Backend: full pytest suite passes on Windows (Python 3.13) and on Linux inside the container image (Python 3.12),
  including POSIX resource-limit tests. ruff clean.
- Frontend: oxlint clean, `tsc -b && vite build` succeeds, Playwright browser tests pass.
- Container: image builds, refuses to start without an access code, runs as uid 10001, and passes
  `scripts/verify_deployment.py` 15/15 (deterministic).
- Live Gemini end-to-end on the local demo server: 15/15, VERIFIED ([evidence/live](../evidence/live/README.md)).
- CI: commit `61b41bd` (test isolation from inherited deployment variables) is green on GitHub (run 47451237519:
  backend, frontend, container).
- Demo video: an automated recorder and editor (`./scripts/dev.ps1 demo-video` / `demo-cut`) were tested on the
  public URL with three live-Gemini rehearsal takes (all VERIFIED, cut to 1:52, stamped REHEARSAL). The submission
  take (2026-12-05, `inc_c2128855e6`, live Gemini, approved by the founder's own click, VERIFIED) is cut to 1:52 with
  the founder's synced voice-over (local, gitignored, awaiting the founder's approval; not uploaded). The editor's
  `--recut` option moves shot boundaries onto narration beats without replaying or reordering footage.
- Pitch: recording kit ready (teleprompter deck `competition/IntegrationRescue_Pitch_Recording.pptx`,
  `./scripts/dev.ps1 pitch-cut` joins the demo and the presentation and refuses more than 6:00). The presentation
  recording itself is a founder action (USER_ACTIONS A8).

## Implemented
Simulators (billing, entitlements, webhooks, logs) · sync service running customer code in limited child processes ·
5 incident families: payment_entitlement (4 variants), schema_drift (2), state_unavailable (1),
signing_key_rotated (2), ack_timeout (2) · orchestrator with persistence, resume and the approval gate ·
18 diagnostic tools + 6 control/terminal tools · live Gemini provider, Claude provider (fake-client tested) and the
deterministic baseline · sandbox + regression generation · independent verifier · reports · product API · dashboard ·
evaluation harness · coding-agent comparison harness · public demo mode (access code, admin reset, rate limit,
live-run cap, featured incidents, seeded examples, security headers, config validation) · Dockerfile, Render
Blueprint, deployment check script · CI with backend, frontend and container jobs.

## Evaluation (raw files in `evidence/eval/`)
Live Gemini: diagnosis 31/31 scored; after the edit-schema fix the expected outcome was reached in 16/17 runs.
Code repair is not established (0/5 scored). Baseline: 18/22. 0 false success claims and 0 duplicate charges in 72
runs. See [competition/TECHNICAL_EVIDENCE.md](../competition/TECHNICAL_EVIDENCE.md).

## Known gaps
See [LIMITATIONS.md](LIMITATIONS.md): no customer validation, no coding-agent comparison run,
unreliable live code repair, no per-run OS isolation, 3 of 8 families missing, no vision analysis.

## Deployment
Public judge demo: <https://integrationrescue-demo.onrender.com> (Render free plan, sleeps when idle). Verified 2026-12-05: deterministic 15/15
and live Gemini 15/15 (`inc_5a6fd67bb1`, 13 model calls, VERIFIED). Details: [DEPLOYMENT.md](DEPLOYMENT.md),
[JUDGE_ACCESS.md](JUDGE_ACCESS.md), [evidence/live](../evidence/live/README.md).
