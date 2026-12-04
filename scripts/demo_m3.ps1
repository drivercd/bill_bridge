# M3 walkthrough with the mock model (Windows PowerShell version of demo_m3.sh):
# crash and resume, human checkpoint via webhook-style inbox files (with a duplicate
# and a double click), lost acknowledgement from the invoicing system, and a
# timer-driven escalation.
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$env:PYTHONUTF8 = "1"
$OUT = if ($env:OUT) { $env:OUT } else { "output/demo" }
$OUT2 = "$OUT-timeout"
foreach ($d in @($OUT, $OUT2)) { if (Test-Path $d) { Remove-Item -Recurse -Force $d } }
function bb { python -m billbridge @args --out-dir $OUT }

Write-Host "== 1. Start the run; the worker dies inside the AI agent step"
bb run --billing-period 2026-09 --run-id run-demo0001 --simulate-crash agent

Write-Host "`n== 2. A new worker resumes from the saved checkpoint"
bb resume run-demo0001

Write-Host "`n== 3. Reviewer view for P-102 (what the supervisor sees)"
bb review --reviewer "demo" --review-id RV-demo0001-P-102 --show

Write-Host "`n== 4. Decisions arrive as files in the inbox; the invoicing API loses its first reply (504)"
bb inbox examples/inbox --invoicing-fault lost_ack

Write-Host "`n== 5. Re-deliver the whole inbox: every event is a duplicate, nothing changes"
bb inbox examples/inbox

Write-Host "`n== 6. What the receiving system actually holds"
bb invoices

Write-Host "`n== 7. Timeout path on a second, single-project period: no decision, timer fires 49 h later"
python -m billbridge run --billing-period 2026-09 --project-id P-102 --run-id run-demo0002 --out-dir $OUT2
$later = python -c "from datetime import datetime,timedelta,timezone;print((datetime.now(timezone.utc)+timedelta(hours=49)).isoformat(timespec='seconds'))"
python -m billbridge tick --now $later --out-dir $OUT2
python -m billbridge status --out-dir $OUT2
python -m billbridge invoices --out-dir $OUT2
