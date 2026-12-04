"""Generate the M4 component diagram as SVG (no dependencies).

    python docs/m4/diagrams/make_diagrams.py

Writes component.svg next to this file. Based on the M3 generator; adds
markers for untrusted inputs (U), sensitive data stores (S) and the two
controls (C1, C2) plus the kill switch. The M3 state and deployment
diagrams are unchanged and stay in docs/m3/diagrams.
"""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
INK, MUTED, ACCENT, NEW_FILL, BOUND = "#1f2937", "#6b7280", "#0f766e", "#e6f4f1", "#94a3b8"
FONT = "font-family='Helvetica, Arial, sans-serif'"
BADGE = "M4"
UNTRUSTED, SENSITIVE, CONTROL = "#c2410c", "#6d28d9", "#0f766e"


class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.parts = w, h, []

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, size=12, weight="normal", color=INK, anchor="middle", italic=False):
        style = " font-style='italic'" if italic else ""
        self.add(f"<text x='{x}' y='{y}' {FONT} font-size='{size}' font-weight='{weight}' fill='{color}' "
                 f"text-anchor='{anchor}'{style}>{escape(s)}</text>")

    def box(self, x, y, w, h, title, lines=(), status="implemented", new=False, title_size=12.5):
        dash = {"implemented": "", "simulated": " stroke-dasharray='6 4'", "planned": " stroke-dasharray='2 3'"}[status]
        stroke = MUTED if status == "planned" else INK
        fill = NEW_FILL if new else "#ffffff"
        self.add(f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='6' fill='{fill}' stroke='{stroke}' stroke-width='1.4'{dash}/>")
        color = MUTED if status == "planned" else INK
        self.text(x + w / 2, y + 17, title, title_size, "bold", color)
        for i, line in enumerate(lines):
            self.text(x + w / 2, y + 32 + i * 13, line, 10.5, color=MUTED)
        if new:
            self.add(f"<rect x='{x + w - 34}' y='{y - 7}' width='30' height='14' rx='3' fill='{ACCENT}'/>")
            self.text(x + w - 19, y + 3.5, BADGE, 9, "bold", "#ffffff")

    def arrow(self, pts, label=None, lx=None, ly=None, color=INK, dashed=False, both=False):
        d = "M " + " L ".join(f"{x} {y}" for x, y in pts)
        dash = " stroke-dasharray='5 4'" if dashed else ""
        start = " marker-start='url(#arrS)'" if both else ""
        self.add(f"<path d='{d}' fill='none' stroke='{color}' stroke-width='1.3'{dash} marker-end='url(#arr)'{start}/>")
        if label:
            x = lx if lx is not None else (pts[0][0] + pts[-1][0]) / 2
            y = ly if ly is not None else (pts[0][1] + pts[-1][1]) / 2 - 4
            self.text(x, y, label, 10, color=MUTED)

    def region(self, x, y, w, h, label, color=BOUND, dashed=True):
        dash = " stroke-dasharray='8 5'" if dashed else ""
        self.add(f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='10' fill='none' stroke='{color}' stroke-width='1.6'{dash}/>")
        self.text(x + 12, y + 18, label, 12, "bold", color, anchor="start")

    def legend(self, x, y):
        items = [("implemented", "Implemented"), ("simulated", "Simulated"), ("planned", "Planned")]
        for i, (st, label) in enumerate(items):
            bx = x + i * 120
            dash = {"implemented": "", "simulated": " stroke-dasharray='6 4'", "planned": " stroke-dasharray='2 3'"}[st]
            self.add(f"<rect x='{bx}' y='{y}' width='26' height='14' rx='3' fill='#fff' stroke='{INK if st != 'planned' else MUTED}'{dash}/>")
            self.text(bx + 32, y + 11, label, 10.5, anchor="start")
        bx = x + 360
        self.add(f"<rect x='{bx}' y='{y}' width='26' height='14' rx='3' fill='{NEW_FILL}' stroke='{INK}'/>")
        self.text(bx + 32, y + 11, "New or changed in M4", 10.5, anchor="start")

    def write(self, name):
        defs = ("<defs><marker id='arr' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='7' markerHeight='7' orient='auto-start-reverse'>"
                f"<path d='M0,0 L10,5 L0,10 z' fill='{INK}'/></marker>"
                "<marker id='arrS' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='7' markerHeight='7' orient='auto-start-reverse'>"
                f"<path d='M0,0 L10,5 L0,10 z' fill='{INK}'/></marker></defs>")
        svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {self.w} {self.h}' width='{self.w}' height='{self.h}'>"
               f"<rect width='100%' height='100%' fill='#ffffff'/>{defs}{''.join(self.parts)}</svg>")
        (HERE / name).write_text(svg, encoding="utf-8")



    def tag(self, x, y, label, color):
        w = 8 + 7 * len(label)
        self.add(f"<rect x='{x}' y='{y}' width='{w}' height='15' rx='7.5' fill='{color}'/>")
        self.text(x + w / 2, y + 11, label, 9.5, "bold", "#ffffff")
        return w


def component():
    s = Svg(1100, 712)
    s.text(550, 24, "BillBridge M4 component view: untrusted inputs (U), sensitive data (S) and controls (C1, C2)", 15, "bold")
    s.legend(40, 38)
    lx = 610
    s.tag(lx, 37, "U", UNTRUSTED); s.text(lx + 22, 48, "untrusted content enters", 10.5, anchor="start")
    s.tag(lx + 160, 37, "S", SENSITIVE); s.text(lx + 182, 48, "sensitive data stored/sent", 10.5, anchor="start")
    s.tag(lx + 330, 37, "C", CONTROL); s.text(lx + 352, 48, "control runs here", 10.5, anchor="start")

    # sources
    s.region(14, 70, 196, 400, "Enterprise sources")
    s.box(26, 100, 172, 64, "Time-tracking (HR)", ["mock CSV: hours, employee id,", "free-text field notes"], "simulated", new=True)
    s.tag(30, 92, "U1 notes", UNTRUSTED); s.tag(150, 92, "S", SENSITIVE)
    s.box(26, 186, 172, 52, "Engineering units", ["mock CSV"], "simulated")
    s.box(26, 260, 172, 64, "Contract documents", ["mock Markdown MSA,", "pinned by SHA-256 (M4)"], "simulated", new=True)
    s.tag(30, 252, "U2 retrieved docs", UNTRUSTED)
    s.box(26, 346, 172, 64, "Decision + period events", ["inbox JSON (webhook), CLI,", "free-text review notes"], "simulated")
    s.tag(30, 338, "U3 events", UNTRUSTED)

    # boundary
    s.region(226, 70, 604, 628, "BillBridge system boundary", color=ACCENT)
    A, B, C = 242, 432, 636
    s.box(A, 100, 172, 64, "Orchestrator", ["fixed sequence, resume", "kill-switch check (M4)"], new=True)
    s.box(B, 100, 184, 64, "Event handler", ["dedupe, stale/late checks", "raw event redacted (C2)"], new=True)
    s.tag(B + 4, 92, "C2", CONTROL)
    s.box(C, 100, 178, 64, "Timer", ["expire reviews,", "escalate to AR manager"], "simulated")

    s.box(A, 192, 172, 78, "Load, validate, match", ["steps 2-3", "C1: contract pin check", "C2: redact notes at intake"], new=True)
    s.tag(A + 4, 184, "C1", CONTROL); s.tag(A + 36, 184, "C2", CONTROL)
    s.box(B, 192, 184, 78, "Content guard (C1)", ["screens notes and retrieved", "sections before the prompt;", "withholds, logs id + hash"], new=True)
    s.tag(B + 4, 184, "C1", CONTROL)
    s.box(C, 192, 178, 78, "AI exception agent", ["steps 7b-9, output bounds", "C2: redact full prompt", "before the provider call"], new=True)
    s.tag(C + 4, 184, "C2", CONTROL)

    s.box(A, 298, 172, 60, "Detect + rules engine", ["steps 4-7a (no model)"])
    s.box(B, 298, 184, 60, "Human checkpoint", ["guard flag shown as conflict;", "withheld text marked untrusted"], new=True)
    s.box(C, 298, 178, 60, "Invoice commit (outbox)", ["idempotency key, lookup"])

    s.box(A, 386, 572, 84, "Durable state: SQLite billbridge.db + JSON exports", [
        "runs/checkpoints  |  review_items (notes, proposals)  |  events (raw payloads)  |  invoice_commits",
        "execution_log: every row passes the C2 redaction choke point before it is written",
        "holds hours by project and employee-entered text: internal, HR-governed data"], new=True, title_size=13)
    s.tag(A + 4, 378, "S1", SENSITIVE); s.tag(A + 30, 378, "C2", CONTROL)
    s.box(A, 498, 280, 60, "Kill switch (M4)", ["HALT file or BILLBRIDGE_HALT: every run stops", "before its next model call or invoice load"], new=True)
    s.box(A + 292, 498, 280, 60, "Config + secrets", [".env API key (never logged)", "clients.json rules + contract pins"])
    s.tag(A + 296, 490, "S2", SENSITIVE)
    s.box(A, 592, 280, 44, "Review web UI + sign-in", ["replaces CLI and self-declared role"], "planned")
    s.box(A + 292, 592, 280, 44, "Monitoring dashboard + alerts", ["guard hits, redactions, overrides"], "planned")
    s.box(A, 646, 572, 36, "Chroma contract index (planned): retrieved chunks go through the same C1 screen", [], "planned", title_size=11)

    # externals
    s.region(846, 70, 240, 628, "External services and people")
    s.box(860, 100, 212, 78, "LLM provider", ["Anthropic API (mock default)", "receives the redacted prompt;", "response checked by validator"], "implemented")
    s.tag(864, 92, "U4 tool response", UNTRUSTED); s.tag(1000, 92, "S3", SENSITIVE)
    s.box(860, 298, 212, 60, "Invoicing System", ["simulated receiver, own SQLite;", "BillBridge creates draft invoices"], "simulated")
    s.tag(864, 290, "S4", SENSITIVE)
    s.box(860, 386, 212, 64, "AR manager", ["owner: rules, contract pins,", "kill switch, invoice sign-off"])
    s.box(860, 470, 212, 52, "Billing supervisor", ["decides review items"])
    s.box(860, 542, 212, 44, "Client", ["invoice after AR sign-off"], "planned", title_size=12)

    # arrows
    s.arrow([(198, 132), (220, 132), (220, 220), (242, 220)])
    s.arrow([(198, 212), (242, 212)])
    s.arrow([(198, 292), (222, 292), (222, 285), (524, 285), (524, 270)])
    s.text(470, 282, "retrieved clauses", 10, color=MUTED)
    s.arrow([(198, 378), (424, 378), (424, 132), (432, 132)])
    s.text(330, 372, "decision events", 10, color=MUTED)
    s.arrow([(414, 231), (432, 231)])
    s.arrow([(616, 231), (636, 231)])
    s.arrow([(814, 210), (822, 210), (822, 140), (860, 140)])
    s.arrow([(860, 165), (838, 165), (838, 250), (814, 250)], dashed=True)
    s.arrow([(636, 260), (616, 310)])
    s.arrow([(328, 270), (328, 298)])
    s.arrow([(414, 328), (432, 328)])
    s.arrow([(616, 328), (636, 328)])
    s.arrow([(814, 328), (860, 328)])
    s.arrow([(860, 496), (840, 496), (840, 374), (524, 374), (524, 358)], dashed=True)
    s.text(690, 367, "decision", 10, color=MUTED)
    s.arrow([(860, 418), (834, 418), (834, 574), (382, 574), (382, 558)], dashed=True)
    s.text(690, 586, "AR manager pulls the switch", 10, color=MUTED)
    s.arrow([(616, 116), (636, 116)], both=True)
    s.write("component.svg")


if __name__ == "__main__":
    component()
    print("wrote component.svg")
