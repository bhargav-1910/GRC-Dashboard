# Nexora Compliance Posture Dashboard

Manually gathering evidence that a control is actually in place — a written policy *and* a working technical setting — is slow, and it's easy for the two to drift apart (a policy says MFA is required; nobody checked whether it's actually enforced). This project automates that check from two independent angles for a curated set of ISO 27001 Annex A controls, and maps every control to its SOC 2 and NIST CSF equivalents so one registry answers "are we covered" for three frameworks at once.

![Dashboard screenshot](docs/screenshot.png)

## How to run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Tests

Every module has a standalone check that runs against the real committed data (no mocks):

```bash
python tests/test_data_files.py
python tests/test_technical_checker.py
python tests/test_policy_checker.py
python tests/test_evaluate.py
python tests/test_render_helpers.py
```
All five should print `OK`.

## How it works

Every control in `data/control_registry.json` is graded from three angles that all key off the same registry entry:

1. **Policy lens** (`src/policy_checker.py`) — does a policy document exist and actually mention the control?
2. **Technical lens** (`src/technical_checker.py`) — does the mock system config (`data/mock_config.json`) show the control enforced?
3. **Framework lens** — the registry entry itself carries the ISO 27001, SOC 2, and NIST CSF codes for that control.

`src/evaluate.py` runs both checkers and merges their output with the framework codes into the rows and summary stats `app.py` renders. Because everything is keyed off `data/control_registry.json`, **adding a control means adding one registry entry (plus a config key and, ideally, a policy file) — no code changes.**

## Design decisions

- **Scope is 10 controls, not all 93 Annex A controls.** These 10 were chosen because they're genuinely auto-checkable from a policy doc and a config flag; the rest would need real evidence collection this project doesn't have. That's a deliberate GRC scoping call, not an oversight.
- **Cross-framework mappings are approximate.** ISO 27001, SOC 2, and NIST CSF don't map 1:1 — the codes shown are the closest equivalent, not a certified crosswalk.
- **Failures are seeded on purpose.** MFA fails both lenses and the backup policy is a stub — the point of the dashboard is to catch exactly this kind of drift, so a demo with 10/10 green would prove nothing.

## Limitations and next steps

This runs entirely on mock, authored data — no live cloud account, no real policy repository, no auth, no persistence. A real auditor would still want: evidence timestamps (when was this config pulled, not just what it says now), sampling beyond a single config snapshot, and sign-off trails per control. Planned next steps (not built in v1):

- **Risk pricing bolt-on** — a Monte Carlo estimate of annualized loss per failing control, turning "what's broken" into "what it could cost."
- **Evidence freshness** — a `last_checked` date per control with a red/amber/green staleness indicator.
- **More controls / rule types** (`max`, `equals`, `in_list`).
- **PDF export** of the audit report.

## Deploying

This app is hosted free on [Streamlit Community Cloud](https://share.streamlit.io):

1. Push this repo to GitHub.
2. Sign in to share.streamlit.io with your GitHub account.
3. Click "New app," pick this repo/branch, and set the main file to `app.py`.
4. Deploy — Streamlit Cloud installs `requirements.txt` and runs the app for you.
