# BillBridge Console Simulation (UI prototype)

> **Simulation only.** This is a clickable mockup of the reviewer-facing BillBridge UI. Every client, figure and event is mock data. The page doesn't call the pipeline, a model, or any real system.

This folder holds a single-file, interactive prototype of the BillBridge reconciliation console. It shows how the billing supervisor and the AR manager would use the system on one period run: from the pipeline's results, through exception review, to signing the invoice. It was built for the Team 3 final presentation. It follows the "review web UI" that M3 and M4 list as planned future work.

| File | What it is |
|---|---|
| `billbridge_console.html` | The prototype. Self-contained HTML, CSS and JavaScript with no external dependencies. |
| `README.md` | This write-up. |

A hosted copy is also published as a private Claude artifact for the presentation. Only people the owner shares it with can open it.

## How to open it

1. Download or clone the repo.
2. Double-click `docs/ui/billbridge_console.html`, or open it in any current browser (Chrome, Edge, Firefox or Safari).

There's nothing to install and no server to run. The page makes no network requests, so it works offline. State lives only in the open tab: a page reload or **Reset simulation** starts over.

## What it simulates

The data comes straight from the repo's mock period. That's `data/units.csv`, `data/time_tracking.csv` and the Northline Telecom MSA in `data/contracts/`, with the rules in `data/clients.json`.

| Item | Value in the simulation | Source |
|---|---|---|
| Client / period | Northline Telecom (NLT), 2026-09, run `run-257d66c4` | M2/M4 mock run |
| Projects | 20 (P-101 to P-120), 145 time entries | `data/*.csv` |
| Auto-clear | 17 of 20 (85%) within the 15% tolerance | M2 result |
| Simple exceptions | P-107 (+18.8%) capped to 36.8 h; P-114 (+25.0%) capped to 55.2 h under MSA §4.1 (9.2 h/unit) | rules engine |
| Complex exception | P-102: 120.0 h on 3 units. The agent recommends **30.0 h** under §4.2 (10.0 h/unit cap) with confidence 0.82, citing §4.2 and field note TT-0010 | M2 agent output |
| Code-flagged conflict | §4.1 would give 27.6 h, a 2.4 h gap the reviewer must confirm (risk R3) | M3 review screen |
| Final invoice | INV-28129B84, 20 lines, **863.5 h**, idempotency key `run-257d66c4:2026-09:batch-1` | M4 control evidence |
| Contract pin | MSA SHA-256 `626322a04177…` | `data/clients.json` |

The **Invoices** tab adds five sample invoices for two more illustrative clients, Harbor Fiber and Cascade Power Co-op. These echo the three-client assumption in the M3 cost model and show the list in different states. They are sample history and are not driven by the pipeline data.

## Roles

Use the **Viewing as** buttons in the toolbar to switch roles. Each action is enabled only for the role that owns it, matching the governance in M3 and M4.

| Role | Can do in the UI |
|---|---|
| **Billing supervisor** | Approve, override (note required) or hold each exception. Decide open exceptions on other invoices and resubmit returned ones. |
| **AR manager** | Sign and send draft invoices, or return them to the supervisor with a note. Only the AR manager can turn off (unhalt) the kill switch. |

BillBridge replaces neither role. The agent only explains and recommends; people decide.

## Screens

1. **Period run.** This tab shows the run summary (auto-clear rate, exceptions decided, billable hours, run status). A bar chart shows recorded against billable hours for all 20 projects; hatched red marks hours above the contract cap that won't be billed. A pipeline-step checklist and a full project table sit beside and below it. Click an exception bar to open it for review.
2. **Exception review.** This is the supervisor's queue, showing the 48-hour review window. For each item you see:
   - units, recorded, standard and recommended hours
   - the agent's confidence, labeled *not yet calibrated*
   - the rationale
   - verbatim contract citations
   - the code-computed conflict
   - the output checks: hours ≤ recorded, hours ≤ cap, quotes verbatim, schema valid

   Validation blocks hours above recorded, hours above the §4.2 cap without a change order, and an override or hold without a note.
3. **Invoices.** A list of drafts across clients, with status filters: needs AR sign-off, waiting on supervisor, returned, sent. Selecting a row opens its lines. The September Northline draft unlocks only when every exception is decided. Its approval is bound to a content version. **Retry send** shows that a duplicate send returns the existing invoice and doesn't create a second one.
4. **Controls & audit log.**
   - C1 untrusted-content guard: a button injects the M4 test instruction into note TT-0011, and the guard withholds it from the model and flags it to the reviewer.
   - C2 redaction: a button adds a note with a phone number, email, SSN, bank account and API key. All five are redacted at intake.
   - Kill switch: halt and unhalt.
   - Audit log: a timestamped log of every step, decision and control event.
5. **JSON output.** A live view of the data the run would write. It updates as you click through the other tabs, and it has a copy button.

## JSON output and the repo

The JSON tab uses the same field names as the pipeline code, so the team can point at real outputs during Q&A.

| Dataset in the UI | Repo equivalent | Key fields |
|---|---|---|
| `metrics` | `billbridge/finalize.py` → `compute_metrics()` | `projects`, `auto_cleared`, `simple_exceptions`, `complex_exceptions`, `approved`, `rejected`, `human_reviewed`, `auto_clear_rate`, `model_calls` |
| `invoicing_staging` | `finalize.py` → `staging_rows()` → `invoicing_staging.json` | `project_id`, `units`, `recorded_hours`, `billable_hours`, `resolution_source`, `supervisor_decision`, `contract_citations`, `approval` |
| `review_queue` | `finalize.py` → `review_queue_rows()` → `review_queue.json` | `project_id`, `status`, `review_id`, `reason`, `recommendation` |
| `review_queue[].recommendation` (P-102) | `billbridge/agent.py` → `AgentRecommendation` | `exception_classification`, `explanation`, `recommendation`, `recommended_billable_hours`, `confidence`, `citations[{section_id, quote}]` |
| `invoices` | `billbridge/invoicing_sim.py` (simulated Invoicing System) | `invoice_id`, `status`, `billable_hours`, `content_version`, `idempotency_key` |
| `audit_log` | `execution_log.json` | `time`, `actor`, `event` |

The content-version hashes and the timestamps are made up for the demo. They don't match a real run.

## Demo walkthrough (about 3 minutes)

1. **Period run:** "17 of 20 projects cleared on their own, which is 85%. Three need a person." Point at the P-102 bar and its large hatched area.
2. Click the **P-102** bar. Walk through the rationale, the §4.2 quote, the 0.82 confidence (uncalibrated, and it never skips review) and the 27.6 h conflict. Click **Approve** at 30.0 h.
3. Approve **P-107** and **P-114**. Optionally try an override without a note to show it's blocked.
4. Switch to **AR manager**. On **Invoices**, open the Northline draft. Note the content version, then click **Sign and send**. The invoice INV-28129B84 shows 863.5 h. Click **Retry send** to show there's still only one invoice.
5. **Controls & audit log:** click **Simulate injected field note**, then **Simulate note with personal data**. Halt the run, show that the supervisor can't unhalt it, then unhalt as AR manager. Scroll the audit log.
6. **JSON output:** show `invoicing_staging` and `review_queue` and tie them to `finalize.py`.

## Limits

- The data is static mock data. The page doesn't run the Python pipeline or call a model, and the numbers come from the M2 to M4 mock runs.
- There's no sign-in. The role buttons stand in for the role table that M4 lists as a pilot condition.
- The review-window countdown, timestamps and content hashes are illustrative.
- Nothing is saved: a page reload resets the state.

## Next step: a Streamlit version (optional)

A teammate suggested Streamlit. This HTML page is the better fit for presenting: one file, no install, and it opens anywhere. Streamlit is a Python framework that runs as a local app (`streamlit run app.py`). Its advantage is that it could import the `billbridge` package and show **real** pipeline output instead of simulated data:

- run the mock period
- read `review_queue.json` and `invoicing_staging.json`
- record supervisor decisions through the same code path as `python -m billbridge review`

That would replace the CLI review screen from M3 with a web screen, which is the next step M3 and M4 name for a pilot.

---
Team 3 · BillBridge · Enterprise AI Group Project. Prototype prepared December 2026.
