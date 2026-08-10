# Nexora GRC Suite — Design Spec

**Date:** 2026-08-10
**Status:** Approved
**Inputs:** `grc-platform-prd-v2.md` (PRD v2), `stitch_nexora_grc_suite_ui_ux/` (Stitch UI export: 5 screens + design tokens)

## 1. Purpose

Rebuild the old Streamlit "Nexora Compliance Posture Dashboard" as a real multi-page Django web app: a working GRC tool covering risk register, Statement of Applicability (SOA), evidence tracking, and policy gap analysis, wired together through a shared control catalog and asset/risk model. This is a genuinely usable tool, not a fixed demo — a user enters their own assets, risks, and policy documents and gets real computed results back. No org-specific content is hardcoded into app logic or required seed data.

## 2. Tech Stack

- **Backend:** Django 5.x, Python 3, SQLite (default db.sqlite3)
- **Frontend:** Django templates + Tailwind via CDN in a shared `base.html`, styled to match the Stitch design tokens exactly (colors, type scale, spacing, radii — see §5). Material Symbols Outlined icon font + Inter/JetBrains Mono via Google Fonts, same as the mockups.
- **Charts:** Chart.js not required — dashboard donut/progress rings are hand-built SVG/CSS (conic-gradient or stroke-dasharray), matching what the Stitch mockups actually use (no Chart.js in the exported HTML).
- **Docs:** `python-docx` (SOA `.docx` export), `pdfplumber` (PDF text extraction), `python-docx` (DOCX text extraction for uploaded policies), `openpyxl` (Excel export), Django `HttpResponse` CSV export (stdlib `csv`).
- **Static files:** WhiteNoise.
- **Auth:** Django's built-in auth app. One superuser account. Every view under a `@login_required` (or `LoginRequiredMixin`), a single login template, no signup flow.

## 3. App Structure

```
grc_suite/
├── manage.py
├── grc_suite/            # project settings, root urls.py
├── accounts/             # login/logout views + template
├── core/                 # Asset, Threat, Control models; base template, nav, dashboard partials
├── risk_register/        # Risk model, list/create/edit/detail views, CSV import/export
├── soa_generator/        # SOA view (reuses core.Control), docx export
├── evidence_tracker/     # Evidence model, list/board views, CSV export
├── policy_gap_analyzer/  # PolicyDocument, PolicyGap models, upload + extraction + keyword match
├── dashboard/             # single aggregating view
├── static/                # shared CSS (design tokens as CSS variables), no build step
└── templates/              # base.html, nav partial, shared components (badge, table, card)
```

Each app owns its `models.py`/`views.py`/`urls.py`/`templates/<app>/`; `risk_register`, `soa_generator`, `evidence_tracker`, `policy_gap_analyzer` all FK into `core.Asset`/`core.Control`.

## 4. Data Model

### `core.Control` (reference catalog — preloaded, not user data)
`control_id` (PK, e.g. "A.5.1") · `clause` · `description` · fixed catalog of the 93 ISO/IEC 27001:2022 Annex A controls, loaded via a data migration. This table is the shared backbone every other module hangs off.

### `core.Asset`
`id` (PK) · `name` · `category` · `owner` · `criticality` (Low/Medium/High/Critical) — user-created.

### `core.Threat`
`id` (PK) · `description` · `category` — user-created.

### `risk_register.Risk`
`id` (PK) · `asset` (FK→Asset) · `threat` (FK→Threat) · `likelihood` (1–5) · `impact` (1–5) · `risk_score` (property: likelihood×impact) · `risk_level` (property: Low 1–4 / Medium 5–9 / High 10–15 / Critical 16–25) · `treatment` (Accept/Mitigate/Transfer/Avoid) · `linked_controls` (M2M→Control) · `created_at`.

### SOA applicability (lives on `core.Control` via a per-control extension, not a separate app model)
`soa_generator.ControlApplicability`: `control` (OneToOne→Control) · `applicable` (bool, default False) · `justification` (text) · `status` (Not started/In progress/Implemented). Kept as its own row (rather than fields on `Control`) so the reference catalog stays a pure reference table.

### `evidence_tracker.Evidence`
`id` (PK) · `control` (FK→Control) · `description` · `owner` · `due_date` · `status` (Pending/Collected/Reviewed/Overdue — Overdue computed as a property comparing `due_date` to today when not already Collected/Reviewed) · `file_ref` (optional FileField) · `created_at`.

### `policy_gap_analyzer.PolicyDocument`
`id` (PK) · `name` · `uploaded_file` (FileField, pdf/docx/txt, size-capped) · `raw_text` (TextField, extracted on save) · `uploaded_at`.

### `policy_gap_analyzer.PolicyGap`
`id` (PK) · `control` (FK→Control) · `policy` (FK→PolicyDocument) · `match_status` (Covered/Partial/Missing) · `matched_snippet` (text) — regenerated each time a document is analyzed against the applicable-control set.

## 5. Visual Design (from Stitch `DESIGN.md`)

Reproduce as CSS custom properties in `static/css/tokens.css`, referenced from Tailwind's CDN config (inline `<script>` per page, same approach as the Stitch export) so every template matches without a build step:

- **Palette:** primary teal `#00685f`/`#008378`, secondary blue `#006399`, background `#f8f9ff`, surface white `#ffffff`, error `#ba1a1a`, tertiary (high-risk amber/orange) `#924628`/`#b05e3d`, full token set as listed in `DESIGN.md` front-matter.
- **Type:** Inter for UI text (display 36/700, headline-lg 24/600, headline-md 20/600, headline-sm 16/600, body-lg/md/sm), JetBrains Mono for IDs/labels (`label-md`/`label-sm`) — control IDs, evidence control refs, badges.
- **Layout:** fixed 260px left sidebar + top bar, 12-col content area up to 1440px max width, 4px spacing baseline, 8px card radius, pill-shaped (999px) status badges, 1px `#E5E7EB`-style borders + soft shadow on cards, no hover-lift (background-shift only).
- **Components to build once, reuse everywhere:** sidebar nav (active state = teal left border + tinted background), top bar, stat card, status badge (color-coded per status/level), data table (sticky header, hover row), progress bar/ring, empty-state block (for when a user has no assets/risks/evidence/policies yet — since data is no longer guaranteed to exist).

## 6. Module Behavior

### Dashboard (`/`)
Aggregates real counts: total risks + severity breakdown, SOA completion % (applicable-and-implemented / applicable), audit readiness % (Collected+Reviewed evidence / applicable controls), open policy gaps (Missing+Partial count), a "Needs Attention" list built from: overdue evidence, Critical/High open risks, controls with no linked evidence. Shows a clear empty-state per card when there's no data yet rather than fabricated numbers.

### Risk Register
List view: filterable by risk level/asset, sortable, paginated. Create/edit form: asset + threat (create-inline if needed) + likelihood/impact selects + treatment + linked controls. Detail view. CSV export (stdlib `csv`) and CSV import (maps columns → creates Asset/Threat/Risk rows, validates and reports row errors rather than silently skipping).

### SOA Generator
Table of all 93 controls with applicability toggle, status select, justification textarea — inline-editable, one form POST per row (small, no JS framework needed — plain form + fetch for the toggle, or full-page POST, whichever keeps this simplest). Live progress bar (applicable/93). "Generate SOA Document" streams a `.docx` built with `python-docx`: title, per-control table (ID, clause, applicable, status, justification), generated timestamp.

### Evidence Tracker
List/board toggle (board = simple CSS grouping by status, no drag-drop). Create/edit form scoped to a control. Overdue computed, not stored. Audit-readiness progress bar at the top. CSV export.

### Policy Gap Analyzer
Upload form (PDF/DOCX/TXT, size-capped e.g. 20MB matching the mockup copy) → extract `raw_text` on save → "Analyze" runs keyword matching: for each applicable control, check whether its clause's key terms appear in `raw_text`; Covered (strong match), Partial (weak/partial term match), Missing (no match) — same heuristic style as the old project's `policy_checker.py`, ported/adapted rather than reinvented. Results table + counts (Missing/Partial/Covered), matched snippet shown on expand.

## 7. Auth

`accounts` app: one login view (Django `AuthenticationForm`), one logout. All other views wrapped in `LoginRequiredMixin`/`@login_required`, redirecting to login. Superuser created via `createsuperuser` (documented in README), no self-signup. Login template styled to match the same design tokens (not present in the Stitch export, so an original but consistent page).

## 8. Example Data (optional, not required)

One management command `seed_example_data` creates a small generic example (a handful of assets/threats/risks/evidence/one short example policy doc) purely so a fresh install isn't empty for demo purposes. Never auto-run, never referenced by app logic, clearly documented as optional/deletable in the README. The 93-control ISO catalog is the only thing always preloaded (it's the reference standard, not example org data).

## 9. Testing

One `tests.py` per app using Django's `TestCase`, covering logic only:
- `risk_register`: score computation + level bucketing at boundary values.
- `evidence_tracker`: overdue computation across past/future/collected due dates.
- `policy_gap_analyzer`: keyword matcher against known covered/partial/missing text fixtures.
- `soa_generator`: docx export produces a valid file with expected control rows.
- `core`: control catalog migration loads exactly 93 rows.

## 10. Deployment

Repo left Render-ready per PRD §9: `requirements.txt`, WhiteNoise configured in `settings.py`, `SECRET_KEY`/`DEBUG` from environment variables, a `Procfile`/`render.yaml` with the gunicorn start command. Actually creating the Render account and clicking deploy is left to the user — README documents the exact steps.

## 11. Explicit Non-Goals (carried from PRD)

Multi-user auth/roles beyond the single admin login, real-time collaboration, integration with real GRC platforms, mobile-native app, ML-based gap detection (keyword/heuristic only in v1).
