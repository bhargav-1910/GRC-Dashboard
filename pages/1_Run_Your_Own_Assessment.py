"""Interactive self-assessment.

The visitor answers one question per control and uploads their own policy
documents; the same two checkers and the same renderer as the sample assessment
do the rest. Nothing is stored -- results live only in this browser session.
"""

import os
import sys

# Running this file directly (the smoke check) puts pages/ on sys.path, not the
# project root, so import src.* explicitly from the repo root.
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root not in sys.path:
    sys.path.insert(0, root)

import streamlit as st

from src.dashboard_render import render_dashboard
from src.evaluate import load_registry, merge_results
from src.technical_checker import check_technical, explain_technical_answer
from src.upload_checker import (
    check_policies_from_uploads,
    explain_policy_from_uploads,
    extract_text,
)

st.set_page_config(page_title="Run Your Own Assessment", layout="wide")

registry = load_registry()

st.markdown("## Run your own assessment")
st.caption(
    "Answer for your own environment and upload your own policy documents. "
    "Nothing is stored — results disappear when you close this tab."
)

with st.form("assessment"):
    st.markdown("#### 1. Technical controls")
    st.caption("Is each control actually enforced in your environment?")

    answers = {}
    columns = st.columns(2)
    for index, control in enumerate(registry):
        with columns[index % 2]:
            rule = control["config_rule"]
            if rule["type"] == "min":
                answers[control["config_key"]] = st.number_input(
                    f"{control['name']} (must be at least {rule['value']})",
                    min_value=0,
                    value=0,
                    step=1,
                    key=control["id"],
                )
            else:
                answers[control["config_key"]] = st.toggle(control["name"], key=control["id"])

    st.markdown("#### 2. Policy documents")
    st.caption(
        "Upload any number of documents — one file can cover several controls. "
        "A control passes when an uploaded document mentions it and is substantial enough to be a real policy."
    )
    uploads = st.file_uploader(
        "Policy documents (.txt, .md, .pdf, .docx)",
        type=["txt", "md", "pdf", "docx"],
        accept_multiple_files=True,
    )

    submitted = st.form_submit_button("Run assessment", type="primary")

if submitted:
    documents = []
    for upload in uploads or []:
        text = extract_text(upload.name, upload.getvalue())
        if text is None:
            st.warning(f"Couldn't read {upload.name} — skipping it.")
        else:
            documents.append((upload.name, text))

    rows, summary = merge_results(
        registry,
        policy_statuses=check_policies_from_uploads(registry, documents),
        policy_reasons={c["id"]: explain_policy_from_uploads(c, documents) for c in registry},
        technical_statuses=check_technical(registry, answers),
        technical_reasons={c["id"]: explain_technical_answer(c, answers) for c in registry},
    )

    st.divider()
    render_dashboard(
        rows,
        summary,
        "Your compliance posture",
        f"{len(documents)} document(s) analysed · {summary['total']} controls assessed",
    )
