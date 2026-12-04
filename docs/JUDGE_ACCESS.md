# Judge access

> **Public URL: <https://integrationrescue-demo.onrender.com>** — deployed 2026-12-05 and verified the same day: `scripts/verify_deployment.py`
> passed 15/15 with the deterministic baseline and 15/15 with live Gemini against this URL
> ([evidence](../evidence/live/README.md#public-deployment-2026-12-05-render-free-plan)).

| | |
|---|---|
| URL | <https://integrationrescue-demo.onrender.com> |
| Access code | sent privately with the submission (never in this public repository) |
| Data | every customer, payment, webhook and log is simulated and fictional |
| Availability | Render, free plan. The service spins down when idle, so the first request can take a minute or more while it wakes; reload once if the page is slow. A restart (including wake-up) resets the fictional data and re-seeds the two examples, so incidents created earlier may be gone |
| Contact if it is down | [PLACEHOLDER: founder email] |

## Five-minute tour
1. Open the URL. The purple banner confirms that this is a simulation. Enter the access code and press **Unlock**.
2. **Dashboard** has two pre-seeded examples, both from the *deterministic baseline* (labelled, not the AI). One
   waits at the approval gate, so you can review its repair and approve it yourself.
3. **New incident** → choose **"Paid for Pro, still on Free"** → *Decision maker: Live AI agent (Gemini)* →
   **Create and investigate**. The run is not scripted: it takes roughly 20–90 seconds and usually 12–20 model calls.
4. **Investigation** tab: every tool call, its arguments and its rationale, plus hypotheses being confirmed or refuted.
5. **Repair** tab: the one-line diff, the policy risk, the test suite, the generated regression test (it must *fail* on
   the unpatched code), and the sandbox replay. Enter your name and **Approve & promote**. Nothing reaches the live
   simulation without this click.
6. **Verification** tab: the independent verifier's checks (paid plan, exactly one charge, granted once), each with
   expected and observed values, plus the same checks failing before the fix.
7. Try a failure case: **"Billing ledger unavailable"** should end **INDETERMINATE**, never VERIFIED.
   **"Timeout alerts after a double click"** should end **NO ACTION NEEDED**, with no patch.
8. **Evaluation lab**: all recorded evaluation runs, with live Gemini and the baseline shown separately.

## Limits you may hit
- 15 live-model incidents per day across all judges (the counter resets at midnight UTC; `/api/health` shows
  `live_incidents_remaining_today`). After that the baseline still works and says so.
- 3 investigations at once, and 30 actions per minute per visitor.
- If Google's free tier is overloaded, the incident shows **MODEL UNAVAILABLE**. That is an infrastructure failure,
  never a claimed fix. Retry later or use the baseline.
- The code-repair scenario (schema drift) is experimental: the live model rarely completes it (see TECHNICAL_EVIDENCE).

## Running it yourself instead
See [DEPLOYMENT.md](DEPLOYMENT.md): `docker run`, or `scripts/serve_demo.py` with your own `GEMINI_API_KEY`.

## Founder: keeping it healthy
- The access code is `IR_ACCESS_TOKEN` in Render (service `integrationrescue-demo` → Environment) and in your
  local gitignored `.env.render`. Give it to judges only through the submission portal. Never share
  `IR_ADMIN_TOKEN`.
- To rotate a code: change it in Render → Environment (the service restarts), update `.env.render`, re-run the
  check below.
- After any redeploy, and weekly until the championship ends (PowerShell):

```powershell
Get-Content .env.render | Where-Object { $_ -match '^IR_ACCESS_TOKEN=' } | ForEach-Object { $env:IR_ACCESS_TOKEN = $_.Split('=', 2)[1] }
```

```powershell
.\.venv\Scripts\python scripts\verify_deployment.py --url https://integrationrescue-demo.onrender.com
```

  Add `--provider gemini` occasionally to confirm the live model (uses one of the 15 daily live incidents).
