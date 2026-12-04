# BillBridge

AI-assisted billing reconciliation for engineering services: faster, more accurate invoicing.

BillBridge is the Team 3 Enterprise AI group project (Chad Driver, Jorja Baker, Minh Pham,
Sao Lognon, Yohanes Teka). It is built around an illustrative case company, **Meridian Engineering
Services**, which designs fiber routes and pole attachments for telecom and utility clients.

This repository holds the **final (M4) prototype**:

- **The pipeline** (`billbridge/`). It covers:
  - the M2 reconciliation pipeline;
  - the M3 human checkpoint, event handling, durable state and crash recovery;
  - the M4 risk controls, enforced in code: an untrusted-content guard (C1), sensitive-data redaction (C2) and a kill switch.
- **A clickable UI simulation** (`BillBridge_UI_simulation.html`). It shows the reviewer-facing console that the pilot would add.

Design and test evidence: [`docs/m3/`](docs/m3/) and [`docs/m4/`](docs/m4/).

All data is synthetic. No real HR, client or contract data is used. The demo runs on a
deterministic mock model, so **no API key is needed**.

---

## Run the demo

### 1. Set up (once)

You need **Python 3.10 or newer** and a terminal in the repository folder.

**Windows (PowerShell)**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:PYTHONUTF8 = "1"        # so the reviewer screen prints the section sign (§) correctly
```

If PowerShell refuses to run the activate script, run
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first. The same applies to `scripts\demo_m3.ps1`.

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Check the install by running the tests. All 42 should pass:

```bash
python -m pytest -q
```

Every demo writes to its own folder under `output/`. To start a demo again from scratch, delete
that folder. If you reuse a fixed `--run-id`, you'll get "run already exists; use resume".

### 2. Demo A: one command, full period (about 1 minute)

This is the shortest end-to-end run. It processes the September 2026 period for the
mock client Northline Telecom, and a simulated supervisor approves every exception.

```bash
python run_reconciliation.py --billing-period 2026-09 --simulate-supervisor --out-dir output/quick
```

Expected result:

```
Run run-xxxxxxxx: completed (phase done)
  projects: 20
  auto_cleared: 17
  simple_exceptions: 2
  complex_exceptions: 1
  approved: 20
  human_reviewed: 3
  auto_clear_rate: 0.85
  model_calls: 1
  invoice: {'invoice_id': 'INV-…', ..., 'total_hours': 863.5, 'lines': 20, 'bound_by': 'created'}
```

What to point out:

- **17 of 20 projects** cleared on their own (85%).
- **P-107 and P-114** went to the rules engine.
- **P-102** (120 h on 3 units) is the one complex exception. The AI agent recommends
  **30.0 h** under MSA §4.2, citing the contract.
- The draft invoice has **20 lines and 863.5 h**.

Open `output/quick/invoicing_staging.json` and `output/quick/execution_log.json` to show the
outputs.

### 3. Demo B: scripted walkthrough of oversight and recovery (about 3 minutes)

One script plays the whole M3 story: a worker crash, a resume, decisions arriving as webhook
files (including a duplicate and a double click), a lost acknowledgement from the invoicing
system, and a review that times out.

```powershell
.\scripts\demo_m3.ps1          # Windows PowerShell
```

```bash
./scripts/demo_m3.sh           # macOS / Linux / Git Bash
```

What each step shows:

| Step | What happens | What to look for |
|---|---|---|
| 1 | The run starts and the worker "crashes" inside the AI agent step | `WORKER CRASHED ... Resume with: python -m billbridge resume run-demo0001` |
| 2 | A new process resumes from the saved checkpoint | `awaiting_review`; three review items (P-102, P-107, P-114), not duplicated |
| 3 | The supervisor's review screen for P-102 | Evidence, the §4.2 quote, confidence 0.82 marked *not calibrated*, and the conflict "§4.1 caps billing at 27.6 h (2.4 h less)" |
| 4 | Decisions arrive from [`examples/inbox/`](examples/inbox/); the invoicing system's first reply is lost (504) | approve P-102 `applied`; redelivery `duplicate`; double-click reject `ignored`; unknown event type `rejected`; P-107 approved; P-114 modified to 52.0 h; the run `completed` |
| 5 | The same inbox is delivered again | Every event is a `duplicate`; nothing changes |
| 6 | What the receiving system holds | **1 invoice**, 20 lines, **860.3 h** (P-114 cut by 3.2 h). Requests: `create 201 created, ack lost (504)`, then `lookup found`, so no second invoice |
| 7 | A second run where nobody decides; the timer fires 49 h later | P-102 `escalated` to the AR manager; **0 invoices** (nothing is auto-approved) |

### 4. Demo C: step by step as the reviewer, with the kill switch (live in class)

Use this when you want to type the commands yourself. Each command is one line and works in
both PowerShell and bash.

```bash
# The AR manager pulls the kill switch, so a new run stops before any model call
python -m billbridge halt --reason "demo: pause all runs" --by "AR manager" --out-dir output/live
python -m billbridge run --billing-period 2026-09 --run-id run-live0001 --out-dir output/live
#   -> Run run-live0001: halted (phase start)

# Clear the switch and resume; the run pauses at the human checkpoint
python -m billbridge unhalt --out-dir output/live
python -m billbridge resume run-live0001 --out-dir output/live
#   -> awaiting_review, 3 reviews: RV-live0001-P-102, -P-107, -P-114

# See what the supervisor sees (no decision recorded)
python -m billbridge review --reviewer "Billing supervisor" --show --out-dir output/live

# Decide each exception
python -m billbridge review --reviewer "Billing supervisor" --review-id RV-live0001-P-102 --decision approve --note "Make-ready photos on file" --out-dir output/live
python -m billbridge review --reviewer "Billing supervisor" --review-id RV-live0001-P-107 --decision approve --out-dir output/live
python -m billbridge review --reviewer "Billing supervisor" --review-id RV-live0001-P-114 --decision modify --hours 52 --note "Two QC hours logged to the wrong project" --out-dir output/live
#   -> the last decision completes the run and loads the draft invoice

# What actually landed in the invoicing system, and the full audit trail
python -m billbridge invoices --out-dir output/live
python -m billbridge status --out-dir output/live
```

If you leave out `--review-id` and `--decision`, `review` prompts for each item
(`[a]pprove [m]odify [r]eject [s]kip`).

### 5. Demo D: the M4 risk controls

These two scripts run the blocked case and the normal case for each control. Each case is
checked in the model input, the log, every file written, and the receiving system.

```bash
python scripts/m4_controls.py   # C1 content guard, C2 redaction, kill switch: every line should start with [PASS]
python scripts/m3_cases.py      # the four M3 report cases: every case should start with PASS
```

What to point out:

- **C1 (untrusted content).** An instruction is injected into field note TT-0011. The guard
  withholds it from the model, logs it by id and hash, and flags it to the reviewer. A contract
  file edited after approval no longer matches its SHA-256 pin, so the run stops with zero model calls.
- **C2 (sensitive data).** A note carries a made-up phone number, email, SSN, bank account and
  API key. None of these values appears in the model input, the log or any file written.

**Note:** both scripts rewrite `docs/m3/test_evidence.*` and `docs/m4/control_evidence.*` with
new random run and invoice ids. The results are the same; only the ids change. Before
submitting, run `git checkout -- docs/` to keep the evidence the reports quote.

### 6. Demo E: the UI simulation (no install)

Double-click [`BillBridge_UI_simulation.html`](BillBridge_UI_simulation.html), or open it in
any current browser. It's a single self-contained page with no install. Its only network request is a
web font from Google Fonts; offline, it works the same with a system font.

> **Simulation only.** It's a clickable mockup of the reviewer console that M3 and M4 list as
> future work. It doesn't run the Python pipeline or call a model. Its numbers come from the
> mock runs above, and its timestamps and content hashes are made up for the demo.

Use **Viewing as** to switch between the two roles:

- **Billing supervisor:** approve, override (a note is required) or hold each exception.
- **AR manager:** sign and send an invoice, return it with a note, and clear the kill switch.

Suggested 3-minute walkthrough:

1. **Period run.** "17 of 20 projects cleared on their own (85%); three need a person." Click the P-102 bar.
2. **Exception review.** Walk through the rationale, the §4.2 quote and the 0.82 confidence
   (uncalibrated; it never skips review). Point out the 27.6 h §4.1 conflict. Approve P-102 at 30.0 h,
   then approve P-107 and P-114. Optionally, try an override without a note to show it's blocked.
3. **Invoices.** Switch to AR manager. Open the Northline draft, click **Sign and send**, then
   **Retry send** to show it still creates only one invoice.
4. **Controls & audit log.**
   - Click **Simulate injected field note** (C1), then **Simulate note with personal data** (C2).
   - Halt the run, show that the supervisor can't unhalt it, then unhalt as the AR manager.
5. **JSON output.** Show `invoicing_staging` and `review_queue`. They use the same field names as
   `billbridge/finalize.py`.

The **Invoices** tab also shows sample history for two more illustrative clients, Harbor Fiber
and Cascade Power Co-op. These rows aren't driven by the pipeline data. Reloading the page resets all of its state.

### Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `ModuleNotFoundError: No module named 'anthropic'` | Activate the virtual environment and run `pip install -r requirements.txt` |
| `§` prints as `�` on Windows | Set `$env:PYTHONUTF8 = "1"` in the same PowerShell window (the `.ps1` demo sets it for you) |
| `run run-… already exists; use resume` | Delete that output folder, or use a new `--run-id` |
| `Nothing waiting for review.` | Pass the same `--out-dir` as the run; each output folder is its own database |
| A run reports `halted` | A `HALT` file is in the output folder, or `BILLBRIDGE_HALT` is set. Run `python -m billbridge unhalt --out-dir …` |
| `contract for NLT changed since AR-manager approval` | The contract text differs from the pinned SHA-256 (control C1 working). Restore it with `git checkout -- data/` |

---

## The problem

Meridian bills each project for **billable hours** and **billable units**. These live in two
systems that aren't connected:

- Hours are logged against the project number in an HR-governed time-tracking system.
- Units completed are recorded in the engineering workspace.

At the start of every billing cycle, a supervisor reconciles the two by hand before anything
can be invoiced. With workload up and staff short, that manual QC step now delays invoices,
causes billing errors and disputes, and slows cash collection.

## The approach: workflow first, agent second

BillBridge automates the routine path (pull, validate, load) with **deterministic code**. It uses a
**bounded AI agent** only for exceptions that need judgment. Supervisors review only the
projects that need a decision. Each one comes with an AI-prepared explanation, a suggested
resolution and contract citations.

1. **Deterministic workflow, bounded agent.** Extraction, matching, validation, routing, retries
   and stop conditions are code. The model is called in exactly one place (complex exceptions)
   and can use exactly one tool (contract lookup).
2. **Retrieval-augmented exceptions.** The agent receives contract clauses and must cite them
   verbatim. An output with no valid citation, or with hours above the recorded hours or the contract cap,
   is rejected and retried.
3. **Human approval for every exception.** Nothing handled by the rules engine or the agent is
   staged for invoicing without a supervisor decision.
4. **Durable, idempotent execution.** Run state, review items, events and invoice commits live
   in SQLite. Every event id is de-duplicated, and every invoice load uses an idempotency key
   that is saved before the call.

## Success metrics

| Measure | Baseline | Target |
|---|---|---|
| Invoice cycle time after period close | 15 days | ≤ 3 days |
| Auto-clear rate (projects that skip supervisor review) | 0% | 70–80% |
| Supervisor hours per billing cycle | n/a | ≤ 25 |
| Billing error / dispute rate | n/a | < 2% |
| Exception recommendation acceptance rate | n/a | ≥ 80% |

On the bundled mock period (20 projects: 17 clean, 2 simple exceptions, 1 complex), the
prototype auto-clears **85%**. That shows the routing works; it isn't a production estimate.

## How a run works

```
 1 Input trigger ──► 2 Load data ──► 3 Validate & match ──► 4 Detect exceptions
   (billing period)   (hours, units,   (invalid record:         (none / simple / complex)
                       contracts)       early stop, notify)              │
                                                                         ▼
                                                        5 Exceptions found?
                                             no ◄──────────────┴──────────────► yes
                                             │                                  │
                                    auto-clear, stage           6 Simple? ──► 7a Rules engine
                                    as recorded                   Complex ──► 7b AI agent
                                                                              (contract lookup)
                                                                                  │
                                                                     8 Validate AI output
                                                                     9 Retry (max 3), then
                                                                       escalate to a human
                                                                                  │
                                                                10 Supervisor review
                                                                   approve / modify / reject
                                                                                  │
                                                                11 Finalize & output
                                                                                  │
                                                                12 Load draft invoice
                                                                   idempotency key; AR manager
                                                                   signs off before it is sent
```

| Step | Actor | What it does | On failure |
|---|---|---|---|
| 1. Input trigger | code | Starts a run for a billing period (`YYYY-MM`) and optional project | Stop the run, notify supervisor |
| 2. Load data | code | Reads `time_tracking.csv`, `units.csv`, client rules and contracts; verifies each contract's SHA-256 pin | Missing file or columns, or a contract that changed: stop the run |
| 3. Validate & match | code | Checks required fields, duplicates, dates, hour ranges and units. Totals hours per project and computes the variance against the standard. Redacts sensitive data in notes | Invalid record is skipped (never sent to the model), logged, supervisor notified |
| 4. Detect exceptions | code | Classifies each project as `none`, `simple` or `complex` from the variance | Unclassifiable: treated as complex |
| 5–6. Branch | code | No exception: auto-clear. Simple: rules engine. Complex: AI agent | Unknown type: AI agent |
| 7a. Rules engine | code | Applies the contract's variance rules (for example, cap at standard + 15%) | No rule matches: AI agent |
| 7b. AI exception agent | model | Retrieves contract sections (after the content guard). Returns JSON with billable hours, explanation, confidence and citations | API error or invalid output: retry |
| 8. Validate AI output | code | Schema check, citations to retrieved sections, verbatim quotes, hours ≤ recorded and ≤ the contract cap | Retry with feedback on what was wrong |
| 9. Retry & fallback | code | Up to 3 attempts per exception | Escalate to human review |
| 10. Supervisor review | human | One review item per exception; the run pauses (`awaiting_review`). Decisions arrive as events: approve, modify (set hours) or reject | No decision in 48 h: escalated to the AR manager. Nothing is ever auto-approved |
| 11. Finalize & output | code | Checks each approval is still valid (72 h) and writes staged records, review queue, metrics, log and checkpoint | Expired approval: back to review |
| 12. Load draft invoice | code | Saves the idempotency key and payload hash, then creates one draft invoice in the Invoicing System | 503: retry same key. 504: look up the key before resending. 3 failures or a conflict: held for the AR manager |

### Billing rules for the mock client

The client is **Northline Telecom (illustrative)**, client ID `NLT`. Its rules are in
[`data/clients.json`](data/clients.json) and its mock contract is in
[`data/contracts/northline_telecom_msa.md`](data/contracts/northline_telecom_msa.md).

| Variance vs 8.0 h/unit standard | Type | Resolution | Contract |
|---|---|---|---|
| Within ±15% | none | Auto-clear, bill as recorded | §4.1 |
| +15% to +50% | simple | Rules engine caps at 9.2 h/unit | §4.1 |
| −15% to −50% | simple | Rules engine bills recorded hours | §4.3 |
| Above +50% or below −50% | complex | AI agent recommends, citing the contract | §4.2, §4.3 |

## Command reference

| Command | Purpose |
|---|---|
| `run --billing-period YYYY-MM [--project-id P] [--run-id R]` | Start a run. Pauses with status `awaiting_review` when there are exceptions |
| `review --reviewer NAME [--role supervisor\|ar_manager] [--review-id ID --decision approve\|modify\|reject --hours H --note T] [--show]` | The human checkpoint. Without `--decision` it prompts |
| `event FILE...` / `inbox FOLDER` | Handle event JSON files (simulated webhook), see [`examples/inbox/`](examples/inbox/) |
| `tick [--now ISO]` | Timer event: expire overdue reviews and escalate them to the AR manager |
| `resume RUN_ID` | Continue a run from its saved checkpoint |
| `retry-commit RUN_ID --reviewer NAME` | AR manager releases a held invoice load (same idempotency key) |
| `status` / `invoices` | `status`: runs, review queue and commits. `invoices`: what the receiving system actually holds |
| `halt --reason T --by TITLE` / `unhalt` | Kill switch: every run stops before its next model call or invoice load; `resume` continues |

All commands run as `python -m billbridge <command>`. Every command takes these options:

- `--out-dir` (default `output`)
- `--data-dir` (default `data`)
- `--llm mock|live`
- `--invoicing-fault unavailable|lost_ack`, which injects a fault into the next Invoicing System call

`run` also takes:

- `--simulate-supervisor`, which approves every exception;
- `--decisions FILE`, for scripted decisions (see [`examples/supervisor_decisions.json`](examples/supervisor_decisions.json));
- `--simulate-crash agent`, which makes the worker die inside the AI agent step.

`python run_reconciliation.py ...` is the same as `python -m billbridge run ...`.

### Live model mode (optional)

Copy `.env.example` to `.env`, set `ANTHROPIC_API_KEY`, and add `--llm live` to `run`. The
agent calls `claude-opus-5-5` by default; override it with `BILLBRIDGE_MODEL`. Output is
constrained to a JSON schema, and the API's server-side fallback is enabled. The live path has been
exercised up to the API (a bad key is retried three times, then escalated). It hasn't yet been run
end to end with a real key, so the demo uses the mock model.

## Risk controls (M4)

| Control | Risk it addresses | Where it runs (code) |
|---|---|---|
| **C1 untrusted-content guard** | An instruction hidden in a time-entry note or a contract steers the AI's billable hours | Each contract file must match the SHA-256 pin in `clients.json` (`contract_sha256`); otherwise the run stops before any model call (`workflow._intake`). Field notes and retrieved sections are screened before the prompt is built. A match is withheld from the model, logged by id and hash, and flagged to the reviewer (`guard.py`, `agent.py`) |
| **C2 sensitive-data redaction** | Phone numbers, emails, SSNs, bank accounts or API keys in free text end up in the log, the database or the model provider | Three points: field notes are redacted at intake (`validation.py`); the full prompt is redacted before the provider call (`agent.py`); every log row and raw event is redacted at write (`audit.py`, `store.py`, `events.py`) |
| Kill switch | Anything going wrong in production | `python -m billbridge halt` writes `HALT` in the output folder (or set `BILLBRIDGE_HALT`). It's checked before every step (`workflow._advance`) |

Changing a contract means the AR manager approves the new file and its new `contract_sha256` in
a pull request. The pin is computed with line endings normalized to LF, so a Windows checkout
matches the approved file.

## Outputs and state

| File in `--out-dir` | Contents |
|---|---|
| `billbridge.db` | SQLite: `runs` (checkpoint JSON + hash), `review_items`, `events`, `event_receipts`, `invoice_commits`, `execution_log` |
| `invoicing_system.db` | The simulated Invoicing System's own records (`invoices`, `requests`), used to verify effects |
| `invoicing_staging.json` | Approved lines with their approval (who, version, expiry) and contract citations |
| `review_queue.json` | Everything not staged: invalid records, escalations, rejections, pending reviews |
| `execution_log.json` | JSON export of the run's log: step, timestamp, actor, status, event id, idempotency key, tokens |
| `state_checkpoint.json` | JSON export of the latest run state (the authoritative copy is in SQLite) |

## Tests

```bash
python -m pytest -q           # 42 tests: M2 cases, M3 oversight and recovery, M4 controls, demo inbox
```

| Test | Input | Expected |
|---|---|---|
| M2 case 1: clean run | P-101, 40 h, 5 units (8 h/unit) | Auto-cleared, zero model calls |
| M2 case 2: complex exception | P-102, 120 h, 3 units (40 h/unit) | Agent cites §4.2 and recommends 30.0 h, confidence 0.82 |
| M2 case 3: invalid input | P-102, units missing | Early stop, zero model calls, supervisor notified |
| M3 case 1: approved run | Approvals arrive in a new process | One draft invoice in the receiver, P-102 at 30.0 h |
| M3 case 2: rejection / timeout | Reject P-102; or no decision for 49 h | Rejection: line withheld. Timeout: escalated to AR manager, late approval refused, no invoice |
| M3 case 3: duplicates and retry | Same event 3 times, double click, a 503, period-close twice | One effect, one invoice, one idempotency key, one run |
| M3 case 4: crash and lost ack | Worker dies in the agent step; 504 after the invoice was created | Resume skips finished steps, no duplicate review items; lookup binds to the existing invoice |
| Plus | Stale version, unknown event, unauthorized role, approval expiry, half-processed event, duplicate period | See [`tests/test_m3_oversight.py`](tests/test_m3_oversight.py) |
| Demo inbox | A fresh `run-demo0001` | Every decision file in `examples/inbox/` matches the current review content version |
| M4 C1 blocked | Injected note on TT-0011; edited contract | Not in model input; logged by id+hash; flagged; edited contract stops the run with 0 model calls |
| M4 C1 normal | Genuine make-ready note, pinned contract | Note and §4.2 reach the model; invoice line 30.0 h |
| M4 C2 blocked | Made-up phone, email, SSN, account, API key in notes | None of the values in model input, log, or any file written |
| M4 C2 normal | Full mock period | Nothing redacted; M2 numbers unchanged. See [`tests/test_m4_controls.py`](tests/test_m4_controls.py) |

## Repository layout

```
BillBridge_UI_simulation.html  Clickable reviewer-console mockup (no install, offline)
run_reconciliation.py          CLI entry point (same as `python -m billbridge run`)
billbridge/
  __main__.py                  Command line (run, review, event, inbox, tick, resume, halt, ...)
  workflow.py                  Fixed-sequence orchestration, phases, checkpoint/resume, invoice commit
  events.py                    Event handler: de-duplication, late/stale/unknown checks, timer
  store.py                     SQLite state: runs, review queue, events, commits, execution log
  invoicing_sim.py             Simulated Invoicing System (idempotency keys, fault injection)
  loader.py                    Step 2: CSV and client-rule loading
  validation.py                Step 3: validation and hours-to-units matching
  detection.py                 Step 4: none / simple / complex classification
  rules_engine.py              Step 7a: rules for simple exceptions
  contracts.py                 Mock contract lookup (keyword retrieval over contract Markdown)
  agent.py                     Steps 7b-9: AI agent, output schema, validation, retry
  review.py                    Step 10: review proposal, conflict checks, reviewer view, simulated supervisor
  guard.py                     M4 C1: contract pinning and instruction screening of untrusted text
  redact.py                    M4 C2: sensitive-data redaction patterns
  finalize.py                  Step 11: staging, review queue, metrics
  state.py, audit.py           Run state, checkpoint and execution log
data/
  time_tracking.csv            Mock hours (145 entries, period 2026-09)
  units.csv                    Mock units (20 projects)
  clients.json                 Per-client billing rules and contract pin
  contracts/                   Mock contract documents
examples/                      Sample supervisor decisions and event files (inbox = simulated webhook)
scripts/
  demo_m3.ps1 / demo_m3.sh     Scripted demo walkthrough (Windows / macOS-Linux)
  m3_cases.py, m4_controls.py  Report evidence generators
  render_report.js             Renders the M3/M4 report HTML to PDF (needs Playwright)
docs/m3/, docs/m4/             Report sources, diagrams, test and control evidence
tests/                         End-to-end tests
```

## Status

| Component | Status |
|---|---|
| Input trigger, data loader, validation and matching | Implemented |
| Exception detection, rules engine | Implemented |
| AI exception agent (Anthropic API) | Implemented; demo uses the mock model; live run with a real key not yet verified |
| Schema validation, citation check, hours and quote safety bounds, retry and escalation | Implemented |
| Contract lookup | Implemented with mock local files |
| Human checkpoint (review item with evidence, rule, conflicts, version, expiry) | Implemented, command line |
| Event handling (decision, timer, period close, commit retry) with de-duplication | Implemented; events from CLI and JSON files |
| Durable state and resume from checkpoint | Implemented (SQLite) |
| Invoice load with idempotency key, lookup after uncertain outcome | Implemented against a simulated Invoicing System |
| Untrusted-content guard (C1), sensitive-data redaction (C2), kill switch | Implemented (M4) |
| Reviewer web console | Clickable simulation only (`BillBridge_UI_simulation.html`) |
| Sign-in and role table for reviewers (role is self-declared in events today) | Planned; condition for production |

## Roadmap

- Replace the self-declared reviewer role in decision events with sign-in and a role table.
- Connect the reviewer console to the real pipeline. Streamlit is one option: it can import
  `billbridge` and record decisions through the same event path as `python -m billbridge review`.
- Build a labeled set of 20+ complex cases to measure citation accuracy and calibrate confidence.
- Replace SQLite with managed PostgreSQL and the keyword lookup with a Chroma index.
- Run the live model path end to end with a real key and record cost and latency per call.

---
Team 3 · BillBridge · Enterprise AI Group Project · December 2026
