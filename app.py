"""Nexora Technologies compliance posture dashboard.

Renders the rows/summary produced by src.evaluate.run() -- all data-driven,
no hardcoded statuses. See README for how the two lenses (policy + technical)
combine with the registry's framework codes.
"""

from datetime import datetime

import streamlit as st

from src.evaluate import run
from src.render_helpers import donut_style, status_badge_html

st.set_page_config(page_title="Nexora Compliance Posture", layout="wide")

CSS = """
<style>
:root {
  --bg-card: #1e293b;
  --border: #334155;
  --text-dim: #94a3b8;
  --green: #22c55e;
  --amber: #f59e0b;
  --red: #ef4444;
}
.metric-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 1rem 1.25rem;
  text-align: center;
}
.metric-card .value { font-size: 2rem; font-weight: 700; }
.metric-card .label { color: var(--text-dim); font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.04em; }
.metric-card.red-flags .value { color: var(--red); }
.metric-card.needs-review .value { color: var(--amber); }

.donut {
  width: 110px; height: 110px; border-radius: 50%;
  margin: 0 auto; position: relative;
  display: flex; align-items: center; justify-content: center;
}
.donut::before {
  content: ""; position: absolute; inset: 12px;
  border-radius: 50%; background: var(--bg-card);
}
.donut-text { position: relative; font-size: 1.4rem; font-weight: 700; z-index: 1; }
.donut-caption { text-align: center; color: var(--text-dim); font-size: 0.85rem; margin-top: 0.4rem; }

table.control-table { width: 100%; border-collapse: collapse; }
table.control-table th, table.control-table td {
  padding: 0.6rem 0.8rem; border-bottom: 1px solid var(--border); text-align: left;
}
table.control-table th { color: var(--text-dim); font-size: 0.8rem; text-transform: uppercase; }

.badge {
  display: inline-block; padding: 0.15rem 0.6rem; border-radius: 999px;
  font-size: 0.8rem; font-weight: 600;
}
.badge-green { background: rgba(34,197,94,0.15); color: var(--green); }
.badge-amber { background: rgba(245,158,11,0.15); color: var(--amber); }
.badge-red { background: rgba(239,68,68,0.15); color: var(--red); }

.legend-item {
  display: inline-flex; align-items: center; gap: 0.4rem;
  margin-right: 1.5rem; color: var(--text-dim); font-size: 0.85rem;
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

rows, summary = run()

st.markdown("## Nexora Technologies — Compliance Posture")
st.caption(
    "ISO 27001 Annex A · SOC 2 · NIST CSF 2.0 — generated "
    + datetime.now().strftime("%Y-%m-%d %H:%M")
)

metric_cols = st.columns(4)
with metric_cols[0]:
    st.markdown(
        f'<div class="donut" style="{donut_style(summary["overall_percent"])}">'
        f'<div class="donut-text">{summary["overall_percent"]}%</div></div>'
        f'<p class="donut-caption">Overall compliant</p>',
        unsafe_allow_html=True,
    )
with metric_cols[1]:
    st.markdown(
        f'<div class="metric-card"><div class="value">{summary["passing"]}/{summary["total"]}</div>'
        f'<div class="label">Controls passing</div></div>',
        unsafe_allow_html=True,
    )
with metric_cols[2]:
    st.markdown(
        f'<div class="metric-card red-flags"><div class="value">{summary["red_flags"]}</div>'
        f'<div class="label">Red flags</div></div>',
        unsafe_allow_html=True,
    )
with metric_cols[3]:
    st.markdown(
        f'<div class="metric-card needs-review"><div class="value">{summary["needs_review"]}</div>'
        f'<div class="label">Needs review</div></div>',
        unsafe_allow_html=True,
    )

st.markdown("<br>", unsafe_allow_html=True)

table_rows = "".join(
    f"<tr><td>{r['name']}</td><td>{status_badge_html(r['policy_status'])}</td>"
    f"<td>{status_badge_html(r['technical_status'])}</td>"
    f"<td>{r['iso']}</td><td>{r['soc2']}</td><td>{r['nist']}</td></tr>"
    for r in rows
)
st.markdown(
    f"""<table class="control-table">
<thead><tr><th>Control</th><th>Policy</th><th>Technical</th><th>ISO 27001</th><th>SOC 2</th><th>NIST CSF</th></tr></thead>
<tbody>{table_rows}</tbody>
</table>""",
    unsafe_allow_html=True,
)

st.markdown("<br>", unsafe_allow_html=True)
st.markdown(
    '<span class="legend-item"><span class="badge badge-green">Pass</span> control is covered</span>'
    '<span class="legend-item"><span class="badge badge-amber">Stub</span> policy exists but is a placeholder</span>'
    '<span class="legend-item"><span class="badge badge-red">Fail</span> not covered — needs remediation</span>',
    unsafe_allow_html=True,
)

flagged = [r for r in rows if r["policy_status"] != "pass" or r["technical_status"] != "pass"]
if flagged:
    st.markdown("### Why these are flagged")
    for r in flagged:
        with st.expander(r["name"]):
            if r["technical_reason"]:
                st.write(r["technical_reason"])
            if r["policy_reason"]:
                st.write(r["policy_reason"])
