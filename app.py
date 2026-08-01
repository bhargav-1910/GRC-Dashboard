"""Nexora Technologies compliance posture dashboard -- sample assessment.

Renders the rows/summary produced by src.evaluate.run() -- all data-driven,
no hardcoded statuses. The interactive version lives in pages/ and renders
through the same render_dashboard().
"""

from datetime import datetime

import streamlit as st

from src.dashboard_render import render_dashboard
from src.evaluate import run

st.set_page_config(page_title="Nexora Compliance Posture", layout="wide")

rows, summary = run()

render_dashboard(
    rows,
    summary,
    "Nexora Technologies — Compliance Posture",
    "Sample assessment · ISO 27001 Annex A · SOC 2 · NIST CSF 2.0 — generated "
    + datetime.now().strftime("%Y-%m-%d %H:%M"),
)
