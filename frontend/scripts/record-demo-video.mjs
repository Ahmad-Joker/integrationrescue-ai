// Record the raw footage for the 2-minute demo from a REAL incident run (fictional data only).
//
//   $env:IR_ACCESS_TOKEN = "<access code of that server>"      # injected into sessionStorage: never on screen
//   node frontend/scripts/record-demo-video.mjs --url https://integrationrescue-demo.onrender.com --approve manual
//
// It opens a browser, drives the dashboard through the shots in competition/DEMO_SCRIPT_2_MIN.md, pacing each shot to
// the script's timestamps, and records the whole session (raw.webm) plus events.json (when each shot starts).
// scripts/build_demo_video.py then cuts that footage onto the script timeline.
//
// --approve manual (default, for the submission take): the script stops at the human-approval gate and waits for YOU
//   to type your name and click "Approve & promote" in the visible browser window. The video then shows a real human
//   approval.
// --approve auto (rehearsal only): the script types "Rehearsal reviewer" and clicks. The editor stamps such a cut
//   "REHEARSAL" so it cannot be mistaken for the submission take.
// --provider gemini (default) spends one live incident (about 12-20 free-tier model requests). Nothing is replayed:
//   the agent's tool calls in the footage are the ones it made in this run.
import { chromium } from '@playwright/test'
import { mkdirSync, readFileSync, writeFileSync, renameSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const arg = (name, fallback) => {
  const i = process.argv.indexOf(`--${name}`)
  return i > 0 ? process.argv[i + 1] : fallback
}
const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..')
const BASE = arg('url', 'https://integrationrescue-demo.onrender.com').replace(/\/$/, '')
const PROVIDER = arg('provider', 'gemini')
const APPROVE = arg('approve', 'manual')
const STAMP = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19)
const OUT = arg('out', join(ROOT, 'competition', 'video', `take_${STAMP}`))
const TOKEN = process.env.IR_ACCESS_TOKEN ?? ''
if (!['manual', 'auto'].includes(APPROVE)) throw new Error('--approve must be manual or auto')
if (!TOKEN) console.warn('IR_ACCESS_TOKEN is not set: the dashboard will ask for the access code (keep it off camera)')

// Segment lengths come from the script table ("| 0:00–0:11 | ..."), so the footage always matches the narration.
const script = readFileSync(join(ROOT, 'competition', 'DEMO_SCRIPT_2_MIN.md'), 'utf8')
const toSec = (s) => s.split(':').reduce((m, x) => m * 60 + Number(x), 0)
const SEG = [...script.matchAll(/^\| (\d+:\d\d)–(\d+:\d\d) \|/gm)].map(([, a, b]) => toSec(b) - toSec(a))
if (SEG.length !== 8) throw new Error(`expected 8 timed rows in DEMO_SCRIPT_2_MIN.md, found ${SEG.length}`)

mkdirSync(OUT, { recursive: true })
const VIEW = { width: 1600, height: 900 } // recorded at this size; the editor scales to 1920x1080 (UI at 120%)
const browser = await chromium.launch({ headless: APPROVE === 'auto', args: [`--window-size=${VIEW.width},${VIEW.height + 90}`] })
const ctx = await browser.newContext({
  viewport: VIEW, colorScheme: 'dark', recordVideo: { dir: OUT, size: VIEW }, // a larger size would pad, not scale
})
await ctx.addInitScript((code) => {
  if (code) sessionStorage.setItem('ir_access_code', code)
  // A visible cursor with a click ripple: Playwright's recordings do not show the pointer otherwise.
  addEventListener('DOMContentLoaded', () => {
    const c = document.createElement('div')
    c.style.cssText = 'position:fixed;z-index:99999;width:22px;height:22px;margin:-11px 0 0 -11px;border-radius:50%;' +
      'background:rgba(255,214,0,.35);border:2px solid #ffd600;pointer-events:none;left:-50px;top:-50px;transition:transform .15s'
    document.body.appendChild(c)
    addEventListener('mousemove', (e) => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px' }, true)
    addEventListener('mousedown', () => { c.style.transform = 'scale(1.8)' }, true)
    addEventListener('mouseup', () => { c.style.transform = 'scale(1)' }, true)
  })
}, TOKEN)

const page = await ctx.newPage()
const t0 = Date.now() // the recording starts with the page
const now = () => (Date.now() - t0) / 1000
const events = {}
const mark = (name) => { events[name] = Number(now().toFixed(2)); console.log(`${events[name].toFixed(1).padStart(6)}s  ${name}`) }
const sleep = (s) => page.waitForTimeout(Math.max(0, s) * 1000)
const until = (t) => sleep(t - now()) // pad the current shot to its scripted end
let cursor = { x: VIEW.width / 2, y: VIEW.height / 2 }
const glide = async (loc, dx = 0.5, dy = 0.5) => {
  loc = loc.first()
  await loc.scrollIntoViewIfNeeded()
  const b = await loc.boundingBox()
  if (!b) return
  cursor = { x: b.x + b.width * dx, y: b.y + b.height * dy }
  await page.mouse.move(cursor.x, cursor.y, { steps: 28 })
}
const click = async (loc) => { await glide(loc); await sleep(0.25); await page.mouse.down(); await page.mouse.up() }
const smoothTo = async (loc) => {
  await loc.first().evaluate((el) => el.scrollIntoView({ behavior: 'smooth', block: 'center' }))
  await sleep(1.0)
}
const panel = (title) => page.locator('.panel', { has: page.locator('h2', { hasText: title }) }).first()

// Warm-up (cut away by the editor): wakes a sleeping free-tier server and settles fonts.
await page.goto(`${BASE}/#/new`, { timeout: 180_000 })
await page.getByRole('button', { name: /Paid for Pro, still on Free/ }).waitFor({ timeout: 180_000 })
await sleep(2)

// Shot 1 (0:00) New incident: the business failure and live Gemini as the decision maker.
mark('s1_new_incident')
const s1 = now()
await glide(page.getByRole('heading', { name: 'Featured demo incidents' }))
await sleep(1.5)
await click(page.getByRole('button', { name: /Paid for Pro, still on Free/ }))
await page.getByLabel('Seed').fill(String(Date.now() % 100000))
await sleep(2.5)
await glide(page.getByLabel('Decision maker'))
await page.getByLabel('Decision maker').selectOption(PROVIDER) // always explicit: never inherit the server default
await sleep(1.5)
await glide(page.getByRole('button', { name: 'Create and investigate' }))
await until(s1 + SEG[0])

// Shot 2 (0:11) Create; the LIVE AI AGENT banner.
mark('s2_create')
const s2 = now()
await page.getByRole('button', { name: 'Create and investigate' }).click()
await page.waitForURL(/#\/incident\/inc_/)
const id = page.url().split('/').pop()
// Listen for the approval from now on: the approval box is already visible on the Repair tab during shot 5, and an
// early click must not be missed (the recorder would otherwise wait forever). The script itself never approves in
// manual mode; this only observes the request the human's click sends.
let approvedAt = null
const approved = page.waitForRequest((r) => r.method() === 'POST' && /\/approve$/.test(r.url()), { timeout: 1_800_000 })
  .then((r) => { approvedAt = now(); return r })
await page.locator('.mode-banner').first().waitFor()
await glide(page.locator('.mode-banner').first(), 0.25)
await until(s2 + SEG[1])

// Shot 3 (0:26) Investigation streams in. The editor speeds this part up to fit and captions the factor.
mark('s3_investigation')
const s3 = now()
await glide(panel('Tool calls').locator('h2'))
const settled = page.getByText(/awaiting approval|^done$/i).first()
await settled.waitFor({ timeout: 480_000 })
mark('agent_settled')
await smoothTo(panel('Hypotheses'))
await glide(panel('Hypotheses').locator('h2'))
await sleep(3)
await until(s3 + SEG[2]) // short runs are never slowed down: the shot simply holds on the result
mark('s3_end')

// Shot 4 (0:49) Root cause and the reproduction in isolation.
mark('s4_root_cause')
const s4 = now()
await smoothTo(panel('Root cause'))
await glide(panel('Root cause').getByText('Reproduced', { exact: true }), 0.5)
await until(s4 + SEG[3])

// Shot 5 (0:56) Repair: diff, risk, test suite, fail-before regression test, sandbox replay.
mark('s5_repair')
const s5 = now()
await click(page.getByRole('tab', { name: 'Repair' }))
const attempt = page.locator('.panel', { has: page.locator('.badge', { hasText: 'accepted' }) }).first()
await attempt.waitFor({ timeout: 60_000 })
await smoothTo(attempt.locator('pre').first())
await glide(attempt.locator('pre').first(), 0.3, 0.6)
await sleep(5)
await smoothTo(attempt.getByText('Test suite', { exact: true }))
await glide(attempt.getByText('Test suite', { exact: true }))
await sleep(2.5)
await glide(attempt.getByText('Regression (unpatched)', { exact: true }))
await sleep(2.5)
await glide(attempt.getByText('Sandbox replay', { exact: true }))
await until(s5 + SEG[4])

// Shot 6 (1:15) The human approval gate.
mark('s6_gate')
const gate = panel('Human approval required')
await smoothTo(gate)
if (approvedAt !== null) {
  console.warn(`WARNING: approval was clicked at ${approvedAt.toFixed(1)}s, before the gate shot; record another take`)
} else if (APPROVE === 'auto') {
  await click(page.getByLabel('approver'))
  await page.keyboard.type('Rehearsal reviewer', { delay: 90 })
  await sleep(1)
  await click(page.getByRole('button', { name: 'Approve & promote' }))
} else {
  process.stdout.write('\x07') // terminal bell: your turn
  console.log('\n>>> YOUR TURN. In the browser window: type your name in the approver box, then click')
  console.log('>>> "Approve & promote". The recording waits for you (up to 30 minutes).\n')
}
await approved
events.approved = Number(approvedAt.toFixed(2))
console.log(`${approvedAt.toFixed(1).padStart(6)}s  approved`)
await sleep(3)

// Shot 7 (1:24) Independent verification.
await click(page.getByRole('tab', { name: 'Verification' }))
await page.locator('.badge', { hasText: /^VERIFIED$/ }).first().waitFor({ timeout: 240_000 })
mark('s7_verification')
const s7 = now()
const after = panel('Environment after promotion')
await smoothTo(after)
for (const name of ['entitlement_matches_paid_plan', 'exactly_one_successful_charge', 'entitlement_granted_once_for_event']) {
  const row = after.getByText(name).first()
  if (await row.count()) { await glide(row); await sleep(2.2) }
}
await smoothTo(panel('Reproduction (unpatched)'))
await glide(panel('Reproduction (unpatched)').locator('h2'))
await until(s7 + SEG[6])

// Shot 8 (1:40) Evaluation lab: live and baseline shown separately, limitations stated.
mark('s8_eval')
const s8 = now()
await page.goto(`${BASE}/#/eval`)
// Show the batch the narration describes: TECHNICAL_EVIDENCE run 2 (eval_gemini_20261031_232820, after the
// edit-schema fix, 11 runs). The earlier before-fix batch stays visible as its own tab; --eval-tab overrides.
const EVAL_TAB = arg('eval-tab', '11 runs')
const liveTabs = page.getByRole('tab', { name: /Live gemini/i })
await liveTabs.first().waitFor({ timeout: 30_000 }) // the run list loads after the page
const best = liveTabs.filter({ hasText: EVAL_TAB }).first()
if (await best.count()) await click(best)
else console.warn(`no Live gemini tab contains "${EVAL_TAB}"; leaving the default tab`)
await sleep(2)
await glide(page.locator('h2').first())
await until(s8 + SEG[7] + 1)
mark('end')

const inc = await (await page.request.get(`${BASE}/api/incidents/${id}`)).json()
const video = page.video()
await ctx.close()
renameSync(await video.path(), join(OUT, 'raw.webm'))
await browser.close()
writeFileSync(join(OUT, 'events.json'), JSON.stringify({
  recorded_at: new Date().toISOString(), url: BASE, approval: APPROVE, incident: id,
  provider: inc.provider, mode: inc.mode, model: inc.usage?.model ?? null, model_calls: inc.usage?.calls ?? 0,
  outcome: inc.outcome, tool_calls: inc.trace.length, tools: inc.trace.map((t) => t.tool), segments_s: SEG, events,
}, null, 2) + '\n')
console.log(`\nincident ${id}: mode=${inc.mode} provider=${inc.provider} calls=${inc.usage?.calls ?? 0} -> ${inc.outcome}`)
console.log(`footage: ${join(OUT, 'raw.webm')}\nnext:    python scripts/build_demo_video.py "${OUT}"`)
