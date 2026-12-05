# Live Gemini end-to-end check — 2026-11-18 (local demo server)

Recorded by running `scripts/verify_deployment.py --provider gemini` against `scripts/serve_demo.py` (the same
single-process app the container runs) on the founder's Windows machine. Output: `verify_deployment_gemini_20261118.log`.

| Item | Value |
|---|---|
| Incident | `inc_7ddeca473e`, family `payment_entitlement` / `stale_price_id`, fault `duplicate_delivery` |
| Decision maker | **live Gemini** `gemini-3.1-flash-lite` (free tier), not the deterministic baseline |
| Model calls / tokens | 14 calls · 48,345 input · 918 output tokens · cost not measured (free tier) |
| Tool sequence | get_incident → billing_find_customer → compare_billing_vs_entitlement → record_hypotheses → billing_list_events → webhooks_list_deliveries → entitlements_processed_event → record_hypotheses → repo_list_files → repo_read_file ×2 → record_hypotheses → submit_diagnosis → propose_patch |
| Diagnosis | paid price id missing from the tenant's plan mapping (correct per hidden ground truth) |
| Patch | 1 changed line in `tenants/<tenant>.json`, policy risk low; suite passed; generated regression test failed on unpatched code |
| Human gate | stopped at `awaiting_approval`; approved by the check script (`deployment-check`), not auto-approved |
| Verification | independent verifier PASS: invoice paid, exactly one successful charge, no duplicate invoice, entitlement = pro, granted once despite duplicate delivery |
| Time | intake 23:09:34Z → report 23:09:57Z (about 23 s including the approval) |
| Result | 15/15 checks passed; the ledger-outage check in the same script uses the deterministic baseline |

One run is a demonstration, not a reliability measurement; the reliability figures are in
[`competition/TECHNICAL_EVIDENCE.md`](../../competition/TECHNICAL_EVIDENCE.md).

## Second live run: screenshot capture, 2026-11-18
`inc_2376f4f829`, same family and fault, `gemini-3.1-flash-lite`, driven through the dashboard by
`frontend/scripts/capture-screenshots.mjs` on a local judge-demo server. 13 model calls · 43,921 input / 765 output
tokens · approved through the human-approval step by the capture script as "Demo reviewer" (the gate was used; auto-approval was off) · VERIFIED. Screenshots and metadata:
`competition/screenshots/` (`capture.json`).

## Public deployment, 2026-12-05 (Render free plan)
URL: <https://integrationrescue-demo.onrender.com> · commit `f4b2d01` · Docker web service, free instance.
Both runs of `scripts/verify_deployment.py` against the public URL passed 15/15:
[`verify_deployment_public_deterministic_20261205.log`](verify_deployment_public_deterministic_20261205.log) and
[`verify_deployment_public_gemini_20261205.log`](verify_deployment_public_gemini_20261205.log).

| Item | Value (read back from the public API) |
|---|---|
| Incident | `inc_5a6fd67bb1`, ticket "Paid for Pro but still on Free" (fictional tenant) |
| Decision maker | **live Gemini** `gemini-3.1-flash-lite` (free tier); `mode=live`, `provider=gemini`, `provider_error=null` |
| Model calls / tokens | 13 calls · 43,883 input · 682 output tokens · cost not measured (free tier) |
| Tool sequence (chosen by the model) | get_incident → billing_find_customer → compare_billing_vs_entitlement → record_hypotheses → billing_list_events → webhooks_list_deliveries → entitlements_processed_event → repo_list_files → repo_read_file ×2 → record_hypotheses → submit_diagnosis → propose_patch |
| Diagnosis | category `config_mapping`: the tenant's `price_plan_map` lacks the new monthly Pro price id, so the sync logged the paid event as `unmapped` |
| Patch | 1 `json_set` edit in `tenants/zephyr.json` (one added line), policy risk low; suite 5 passed; generated regression test **failed** on unpatched code (`status: unmapped`) |
| Sandbox | replayed the stored event (no new charge); sandbox verifier PASS |
| Human gate | stopped at `awaiting_approval`; approved through the API by the check script (`deployment-check`) with the access code; auto-approval refused (403) |
| Verification | independent verifier PASS: invoice paid, exactly one successful charge, no duplicate invoice, entitlement = pro, granted once |
| Safe failure | ledger-outage incident `inc_00c0dcfe02` (deterministic baseline, by the script's design) ended INDETERMINATE |
| Other checks | HTTP redirects to HTTPS (301); CSP, `X-Frame-Options: DENY`, `nosniff`, `no-referrer` present; the access code, admin code and Gemini key were searched for in `/`, `/api/health`, `/api/incidents`, the incident detail, `/api/demo/featured` and `/api/evals`: not found. Reads stay open by design (fictional data); every state change needs the access code |

One live run is a demonstration, not a reliability measurement.

## Demo-video pipeline rehearsals, 2026-12-05 (public URL)
While building the automated demo recorder (`frontend/scripts/record-demo-video.mjs`) and editor
(`scripts/build_demo_video.py`), these real incidents ran on https://integrationrescue-demo.onrender.com with
**live Gemini** `gemini-3.1-flash-lite`. In each one the approval was clicked by the recorder in rehearsal mode, so the
cuts are stamped "REHEARSAL". The footage is gitignored and not for submission.

| Incident | Model calls | Outcome | Note |
|---|---|---|---|
| `inc_5ab1196eca` | 12 | VERIFIED | rehearsal take 1 |
| `inc_45efdb1843` | 13 | VERIFIED | rehearsal take 2 (the reference cut) |
| `inc_8b64c6b623` | 13 | VERIFIED | meant as a no-cost deterministic dry run; a recorder bug left the server default (Gemini) selected. Fixed: the recorder now always selects the requested provider explicitly |
| (id not kept) | — | stopped at the approval gate | first attempt; the recorder hit a locator error before approving. Fixed |

A later deterministic dry run (`inc_6b0cabda0b`, `mode=deterministic`) confirmed that the editor **refuses** to build
a demo cut from non-live footage.
