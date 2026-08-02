# Nexora Compliance Posture Dashboard

Manually gathering evidence that a control is actually in place — a written policy *and* a working technical setting — is slow, and it's easy for the two to drift apart (a policy says MFA is required; nobody checked whether it's actually enforced). This project automates that check from two independent angles for a curated set of 24 ISO 27001 Annex A controls, and maps every control to its SOC 2 and NIST CSF equivalents so one registry answers "are we covered" for three frameworks at once.

![Dashboard screenshot](docs/screenshot.png)

### Run your own assessment

The dashboard ships with a second page where you answer for your own environment and upload your own policy documents (`.txt`, `.md`, `.pdf`, `.docx`) to get the same two-lens assessment. Nothing is stored — results live only in your browser session.

The interactive policy lens is a keyword-and-length heuristic, not evidence review: it checks whether an uploaded document mentions each control's keyword and whether that document is substantial enough to look like a real policy. A single document that merely lists the keywords would score well.

![Interactive assessment screenshot](docs/screenshot-assessment.png)

## How to run it

```bash
pip install -r requirements.txt
python -m streamlit run app.py
```

## Tests

Most modules have a standalone check that runs against the real committed data (no mocks); `src/dashboard_render.py` is the one exception and currently has no test:

```bash
python tests/test_data_files.py
python tests/test_technical_checker.py
python tests/test_policy_checker.py
python tests/test_evaluate.py
python tests/test_render_helpers.py
python tests/test_upload_checker.py
```
All six should print `OK`.

Two smoke checks catch import-time errors in the Streamlit entry points themselves (not covered by the module tests above):

```bash
python -c "import app"
python pages/1_Run_Your_Own_Assessment.py
```
Both should exit 0. Streamlit's "missing ScriptRunContext" warnings on stderr are expected here — these files are being imported outside a real `streamlit run`, not rendered.

## How it works

Every control in `data/control_registry.json` is graded from three angles that all key off the same registry entry:

1. **Policy lens** (`src/policy_checker.py`) — does a policy document exist and actually mention the control?
2. **Technical lens** (`src/technical_checker.py`) — does the mock system config (`data/mock_config.json`) show the control enforced?
3. **Framework lens** — the registry entry itself carries the ISO 27001, SOC 2, and NIST CSF codes for that control.

`src/evaluate.py` runs both checkers and merges their output with the framework codes into the rows and summary stats `app.py` renders. Because everything is keyed off `data/control_registry.json`, **adding a control means adding one registry entry (plus a config key and, ideally, a policy file) — no code changes.**

The same three lenses drive both pages. The sample assessment reads `data/mock_config.json` and `data/policies/`; the interactive page substitutes your form answers and your uploaded documents for those two inputs, then calls the identical `merge_results()` and `render_dashboard()`. Adding a control to the registry adds it to both pages at once, including a matching input widget on the form.

## Design decisions

- **Scope is 24 controls, not all 93 Annex A controls.** These 24 were chosen because they're genuinely auto-checkable from a policy doc and a config flag; the rest would need real evidence collection this project doesn't have. That's a deliberate GRC scoping call, not an oversight.
- **Cross-framework mappings are approximate.** ISO 27001, SOC 2, and NIST CSF don't map 1:1 — the codes shown are the closest equivalent, not a certified crosswalk.
- **Failures are seeded on purpose.** MFA fails both lenses, the backup policy is a stub, and third-party security fails both lenses too (no policy document, and `vendor_risk_review_enabled` is false) — the point of the dashboard is to catch exactly this kind of drift, so a demo with 24/24 green would prove nothing.

## Limitations and next steps

This runs entirely on mock, authored data — no live cloud account, no real policy repository, no auth, no persistence. A real auditor would still want: evidence timestamps (when was this config pulled, not just what it says now), sampling beyond a single config snapshot, and sign-off trails per control. Planned next steps (not built in v1):

- **Risk pricing bolt-on** — a Monte Carlo estimate of annualized loss per failing control, turning "what's broken" into "what it could cost."
- **Evidence freshness** — a `last_checked` date per control with a red/amber/green staleness indicator.
- **PDF export** of the audit report.
- **More config rule types** — the registry supports `boolean_true` and `min`; `max`, `equals`, and `in_list` would broaden what a single config value can express.
- **Persistence** — assessments are session-only; saving results or comparing them over time would need a database and is deliberately out of scope for v2.

## Deploying

This app is hosted free on [Streamlit Community Cloud](https://share.streamlit.io):

1. Push this repo to GitHub.
2. Sign in to share.streamlit.io with your GitHub account.
3. Click "New app," pick this repo/branch, and set the main file to `app.py`.
4. Deploy — Streamlit Cloud installs `requirements.txt` and runs the app for you.
