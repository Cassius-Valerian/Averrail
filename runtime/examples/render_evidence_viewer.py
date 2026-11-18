"""Render a self-contained, read-only HTML view of AVERRAIL Runtime evidence.

The generated file has no external assets, network calls, or JavaScript
dependencies. Dynamic evidence values are rendered with textContent.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Sequence

from averrail_runtime.evidence import SQLiteEvidenceStore


HTML_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'; img-src 'none'; base-uri 'none'; form-action 'none'">
<title>AVERRAIL — Local Evidence</title>
<style>
:root{color-scheme:dark;--bg:#0c1016;--panel:#131a23;--panel2:#192331;--line:#263443;--text:#e8eef5;--muted:#91a2b5;--cyan:#8ad5d0;--green:#8ed6aa;--red:#ef9a9a;--amber:#e6c17b}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
main{max-width:1100px;margin:0 auto;padding:42px 24px 72px}
header{display:flex;justify-content:space-between;align-items:flex-start;gap:24px;margin-bottom:28px}
.eyebrow{color:var(--cyan);font-size:11px;font-weight:700;letter-spacing:.16em;text-transform:uppercase}
h1{font-size:clamp(27px,4vw,40px);letter-spacing:-.04em;line-height:1.1;margin:8px 0}
.sub{color:var(--muted);max-width:680px;margin:10px 0 0}
.local{border:1px solid var(--line);border-radius:999px;padding:7px 12px;color:var(--cyan);font-size:12px;white-space:nowrap}
.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:26px 0}
.stat{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px}
.stat .value{font-size:26px;font-weight:700;letter-spacing:-.04em;font-variant-numeric:tabular-nums}
.stat .label{font-size:12px;color:var(--muted);margin-top:3px}
.filters{display:grid;grid-template-columns:minmax(180px,1fr) 180px 180px;gap:10px;background:var(--panel);padding:14px;border:1px solid var(--line);border-radius:12px;margin-bottom:16px}
input,select{width:100%;background:#0d141d;color:var(--text);border:1px solid var(--line);border-radius:8px;padding:10px 12px;font:inherit;min-height:42px}
input:focus,select:focus{outline:2px solid var(--cyan);outline-offset:1px}
.result-head{display:flex;justify-content:space-between;align-items:center;margin:18px 2px 10px;color:var(--muted);font-size:13px}
.events{display:grid;gap:9px}
.event{background:var(--panel);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.event summary{cursor:pointer;list-style:none;padding:14px 16px;display:grid;grid-template-columns:110px minmax(120px,1fr) minmax(110px,.7fr) 115px 100px;gap:12px;align-items:center}
.event summary::-webkit-details-marker{display:none}
.event summary:hover{background:var(--panel2)}
.event summary:focus-visible{outline:2px solid var(--cyan);outline-offset:-2px}
.tool{font-weight:650;overflow-wrap:anywhere}
.small{color:var(--muted);font-size:12px;overflow-wrap:anywhere}
.pill{display:inline-flex;justify-content:center;border-radius:999px;padding:4px 9px;font-size:11px;font-weight:700;background:#273443;color:var(--text);white-space:nowrap}
.allow{color:var(--green);background:#173326}
.deny{color:var(--red);background:#3b2228}
.pending{color:var(--amber);background:#3a3020}
.event-body{border-top:1px solid var(--line);padding:16px}
.reason{margin:0 0 12px;color:var(--muted);overflow-wrap:anywhere}
pre{margin:0;background:#0b1118;border:1px solid var(--line);border-radius:8px;padding:14px;white-space:pre-wrap;overflow-wrap:anywhere;max-height:480px;overflow:auto;color:#c7d5e3;font-size:12px}
.empty{padding:38px 20px;text-align:center;color:var(--muted);border:1px dashed var(--line);border-radius:12px}
footer{margin-top:25px;padding-top:16px;border-top:1px solid var(--line);color:var(--muted);font-size:12px}
code{color:var(--cyan)}
@media(max-width:720px){main{padding:28px 14px 48px}header{display:block}.local{display:inline-block;margin-top:14px}.stats{grid-template-columns:repeat(2,minmax(0,1fr))}.filters{grid-template-columns:1fr}.event summary{grid-template-columns:1fr 1fr;gap:7px}.event summary .tool{grid-column:1/-1}.event summary .small:last-child{text-align:right}}
</style>
</head>
<body>
<main>
<header>
  <div>
    <div class="eyebrow">AVERRAIL / Runtime Evidence</div>
    <h1>Local execution record</h1>
    <p class="sub">A readable view of locally stored Runtime events. Decisions, enforcement and execution observations are shown separately; an unknown execution outcome is not treated as proof that nothing happened.</p>
  </div>
  <div class="local">LOCAL FILE · NO NETWORK</div>
</header>
<section class="stats" aria-label="Evidence summary">
  <div class="stat"><div class="value" id="total">0</div><div class="label">Evidence events</div></div>
  <div class="stat"><div class="value" id="allowed">0</div><div class="label">Allow decisions</div></div>
  <div class="stat"><div class="value" id="blocked">0</div><div class="label">Blocked decisions</div></div>
  <div class="stat"><div class="value" id="unknown">0</div><div class="label">Unknown execution</div></div>
</section>
<section class="filters" aria-label="Filter events">
  <input id="search" type="search" placeholder="Search tool, principal, reason, hash…" aria-label="Search evidence">
  <select id="decision" aria-label="Filter by decision">
    <option value="all">All decisions</option><option value="allow">Allow</option><option value="deny">Deny</option><option value="approval_required">Approval required</option>
  </select>
  <select id="execution" aria-label="Filter by execution">
    <option value="all">All execution states</option><option value="executed">Executed</option><option value="not_executed">Not executed</option><option value="unknown">Unknown</option>
  </select>
</section>
<div class="result-head"><span id="count">0 events</span><span>Newest evidence is listed last</span></div>
<section id="events" class="events" aria-live="polite"></section>
<footer>
  Evidence format: <code>averrail.evidence-envelope.v0.1</code>. This file is a local inspection aid, not a signed attestation, wallet security audit or certification. Postconditions are not checked by the Runtime gateway.
</footer>
</main>
<script>
"use strict";
const records = __EVIDENCE_DATA__;
const byId = id => document.getElementById(id);
const make = (tag, className, value) => {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (value !== undefined) node.textContent = String(value);
  return node;
};
const valueAt = (record, group, key, fallback="—") =>
  record && record[group] && record[group][key] != null ? record[group][key] : fallback;
const decisionLabel = value => ({
  allow:"ALLOW", deny:"DENY", approval_required:"APPROVAL REQUIRED"
}[value] || String(value || "NOT OBSERVED").toUpperCase());
const decisionClass = value => value === "allow" ? "pill allow" :
  value === "deny" ? "pill deny" :
  value === "approval_required" ? "pill pending" : "pill";
function updateStats() {
  const decisions = records.filter(r =>
    ["decision","approval_required","approval_rejected"].includes(valueAt(r,"event","type",""))
  );
  const unknownExecutions = new Set(
    records
      .filter(r => valueAt(r,"observations","execution","") === "unknown")
      .map(r => valueAt(r,"correlation","execution_id",valueAt(r,"record_id","id","")))
  );
  byId("total").textContent = records.length;
  byId("allowed").textContent = decisions.filter(r => valueAt(r,"observations","decision","") === "allow").length;
  byId("blocked").textContent = decisions.filter(r => ["deny","approval_required"].includes(valueAt(r,"observations","decision",""))).length;
  byId("unknown").textContent = unknownExecutions.size;
}
function render() {
  const query = byId("search").value.trim().toLowerCase();
  const decision = byId("decision").value;
  const execution = byId("execution").value;
  const visible = records.filter(record => {
    const d = valueAt(record,"observations","decision","");
    const x = valueAt(record,"observations","execution","");
    if (decision !== "all" && d !== decision) return false;
    if (execution !== "all" && x !== execution) return false;
    if (query && !JSON.stringify(record).toLowerCase().includes(query)) return false;
    return true;
  });
  const container = byId("events");
  container.replaceChildren();
  byId("count").textContent = visible.length + (visible.length === 1 ? " event" : " events");
  if (!visible.length) {
    container.append(make("div","empty",records.length ? "No events match these filters." : "No Runtime evidence was found in this database."));
    return;
  }
  for (const record of visible) {
    const details = make("details","event");
    const summary = make("summary");
    const sequence = make("span","small","#" + valueAt(record,"correlation","event_sequence","?"));
    const main = make("div","tool",valueAt(record,"target","id"));
    const type = make("div","small",valueAt(record,"event","type"));
    const state = make("span",decisionClass(valueAt(record,"observations","decision","")),decisionLabel(valueAt(record,"observations","decision","")));
    const executionState = make("span","small",valueAt(record,"observations","execution"));
    summary.append(sequence,main,type,state,executionState);
    details.append(summary);
    const body = make("div","event-body");
    const metadata = make("p","reason",
      (record.occurred_at_utc || "") +
      " · " + valueAt(record,"subject","principal_id") +
      " · " + valueAt(record,"event","reason"));
    body.append(metadata);
    const pre = make("pre");
    pre.textContent = JSON.stringify(record,null,2);
    body.append(pre);
    details.append(body);
    container.append(details);
  }
}
byId("search").addEventListener("input",render);
byId("decision").addEventListener("change",render);
byId("execution").addEventListener("change",render);
updateStats();
render();
</script>
</body>
</html>
"""


def _safe_json(value: Any) -> str:
    """Encode JSON safely inside a script element."""
    encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return (
        encoded.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def build_html(envelopes: list[dict[str, Any]]) -> str:
    """Build the self-contained evidence viewer document."""
    return HTML_TEMPLATE.replace("__EVIDENCE_DATA__", _safe_json(envelopes))


def render_database(database_path: str | Path, output_path: str | Path) -> int:
    database = Path(database_path).expanduser()
    if not database.is_file():
        raise FileNotFoundError(f"Runtime evidence database not found: {database}")

    store = SQLiteEvidenceStore(database)
    try:
        envelopes = store.read_evidence_envelopes()
    finally:
        store.close()

    output = Path(output_path).expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(build_html(envelopes), encoding="utf-8")
    return len(envelopes)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Create a self-contained HTML viewer for local AVERRAIL Runtime evidence."
    )
    parser.add_argument(
        "--database",
        default="averrail-runtime-demo.sqlite3",
        help="SQLite Runtime evidence database (default: %(default)s)",
    )
    parser.add_argument(
        "--output",
        default="reports/runtime-evidence.html",
        help="HTML output file (default: %(default)s)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        count = render_database(args.database, args.output)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"Created {args.output} with {count} evidence event(s).")
    print("Open the HTML file locally; it does not require a web server or internet access.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
