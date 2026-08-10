# Nexora GRC Suite Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a working Django multi-page GRC web app (risk register, SOA generator, evidence tracker, policy gap analyzer, dashboard) matching the approved design spec and the Stitch UI mockups, backed by SQLite, with no hardcoded org-specific demo data.

**Architecture:** One Django project (`grc_suite`) with 7 apps (`accounts`, `core`, `risk_register`, `soa_generator`, `evidence_tracker`, `policy_gap_analyzer`, `dashboard`). `core` owns the shared reference catalog (93 ISO/IEC 27001:2022 Annex A controls, preloaded via data migration) plus user-created `Asset`/`Threat`. Every other app's models FK into `core`. All views require login (single superuser, no signup). Templates share one `base.html` using Tailwind via CDN with the exact color/type/spacing tokens from the Stitch `DESIGN.md`.

**Tech Stack:** Django 5.x, SQLite, Tailwind CDN (no build step), python-docx (SOA export), pypdf + python-docx (policy text extraction), stdlib `csv` (import/export), WhiteNoise (static files).

## Global Constraints

- Django version: `Django>=5.0,<6` (per spec §2).
- No new dependency beyond: `whitenoise`, `python-docx`, `pypdf` (spec §2 — openpyxl dropped, CSV via stdlib covers export needs; ladder rung 3).
- Every view except `accounts:login` requires an authenticated user (spec §7) — no signup flow.
- The 93-control ISO/IEC 27001:2022 Annex A catalog is the only preloaded/fixed data; `Asset`, `Threat`, `Risk`, `Evidence`, `PolicyDocument` are always user-created through real forms, never hardcoded (spec §1, §8).
- Visual design must reuse the exact Tailwind color/spacing/type tokens from `stitch_nexora_grc_suite_ui_ux/stitch_nexora_grc_suite_ui_ux/nexora_grc/DESIGN.md` and the per-page markup in the sibling `code.html` files as the structural reference (spec §5).
- `risk_score = likelihood × impact`; bucketing Low 1–4 / Medium 5–9 / High 10–15 / Critical 16–25 (spec §4, §6).
- Evidence `Overdue` is computed, never stored (spec §4, §6).
- Policy gap matching is keyword/length heuristic only — no ML (spec §11).
- One `tests.py` per app, logic-focused, using Django `TestCase` (spec §9).
- Repo must stay Render-deployable: env-driven `SECRET_KEY`/`DEBUG`, WhiteNoise, `Procfile` (spec §10).

---

### Task 1: Project scaffold, settings, base template shell, placeholder dashboard route

**Files:**
- Create: `requirements.txt`
- Create: `manage.py`, `grc_suite/__init__.py`, `grc_suite/settings.py`, `grc_suite/urls.py`, `grc_suite/wsgi.py`, `grc_suite/asgi.py` (via `django-admin startproject`)
- Create: `dashboard/` app (`__init__.py`, `apps.py`, `views.py`, `urls.py`, `templates/dashboard/index.html`)
- Create: `templates/base.html`, `templates/partials/nav.html`
- Create: `static/.gitkeep`, `media/.gitkeep`
- Test: `dashboard/tests.py`

**Interfaces:**
- Produces: URL name `dashboard:index` at `/` — every later task's nav links point here.
- Produces: `templates/base.html` blocks `{% block title %}`, `{% block content %}`, context var `active_page` (string, one of `dashboard`/`risk_register`/`soa_generator`/`evidence_tracker`/`policy_gap_analyzer`) used by `templates/partials/nav.html` to highlight the active sidebar item.

- [ ] **Step 1: Create venv and install Django**

```bash
python -m venv .venv
.venv/Scripts/pip install "Django>=5.0,<6"
```

- [ ] **Step 2: Scaffold the project**

```bash
.venv/Scripts/django-admin startproject grc_suite .
.venv/Scripts/python manage.py startapp dashboard
```

- [ ] **Step 3: Write `requirements.txt`**

```
Django>=5.0,<6
whitenoise>=6.6,<7
python-docx>=1.1,<2
pypdf>=5.1,<7
```

Run: `.venv/Scripts/pip install -r requirements.txt`

- [ ] **Step 4: Configure `grc_suite/settings.py`**

Replace the generated file's relevant sections:

```python
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-insecure-key-change-in-production")
DEBUG = os.environ.get("DEBUG", "True") == "True"
ALLOWED_HOSTS = os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "accounts",
    "core",
    "risk_register",
    "soa_generator",
    "evidence_tracker",
    "policy_gap_analyzer",
    "dashboard",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "grc_suite.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "grc_suite.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "dashboard:index"
LOGOUT_REDIRECT_URL = "accounts:login"
```

- [ ] **Step 5: Root `grc_suite/urls.py`**

```python
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("risks/", include("risk_register.urls")),
    path("soa/", include("soa_generator.urls")),
    path("evidence/", include("evidence_tracker.urls")),
    path("policy-gaps/", include("policy_gap_analyzer.urls")),
    path("", include("dashboard.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

- [ ] **Step 6: `dashboard/urls.py` and placeholder `dashboard/views.py`**

```python
# dashboard/urls.py
from django.urls import path
from . import views

app_name = "dashboard"
urlpatterns = [path("", views.index, name="index")]
```

```python
# dashboard/views.py
from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def index(request):
    return render(request, "dashboard/index.html", {"active_page": "dashboard"})
```

- [ ] **Step 7: `templates/partials/nav.html`**

```html
<nav class="w-[260px] h-screen fixed left-0 top-0 border-r border-outline-variant bg-surface flex flex-col py-margin-page z-50">
  <div class="px-gutter mb-stack-lg flex items-center gap-stack-sm">
    <div class="w-8 h-8 rounded-full bg-primary flex items-center justify-center text-on-primary font-bold">N</div>
    <div>
      <h1 class="font-headline-md text-headline-md font-bold text-primary">Nexora GRC</h1>
      <p class="font-body-sm text-body-sm text-on-surface-variant">Enterprise Suite</p>
    </div>
  </div>
  <ul class="flex-1 flex flex-col gap-1 overflow-y-auto">
    {% for slug, label, icon, url_name in nav_items %}
    <li>
      <a href="{% url url_name %}"
         class="flex items-center gap-stack-sm px-4 py-3 border-l-4 transition-all duration-200 ease-in-out
                {% if active_page == slug %}bg-primary-container text-on-primary-container border-primary font-bold{% else %}text-on-surface-variant hover:bg-surface-container-highest border-transparent{% endif %}">
        <span class="material-symbols-outlined">{{ icon }}</span>
        <span>{{ label }}</span>
      </a>
    </li>
    {% endfor %}
  </ul>
  <div class="mt-auto px-4 pt-4 border-t border-outline-variant/50">
    <form method="post" action="{% url 'accounts:logout' %}">
      {% csrf_token %}
      <button type="submit" class="w-full flex items-center gap-stack-sm px-4 py-2 text-on-surface-variant hover:bg-surface-container-highest transition-colors rounded text-left">
        <span class="material-symbols-outlined">logout</span>
        <span>Log out</span>
      </button>
    </form>
  </div>
</nav>
```

- [ ] **Step 8: `templates/base.html`**

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta content="width=device-width, initial-scale=1.0" name="viewport"/>
<title>{% block title %}Nexora GRC{% endblock %}</title>
<script src="https://cdn.tailwindcss.com?plugins=forms,container-queries"></script>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=JetBrains+Mono:wght@500&display=swap" rel="stylesheet"/>
<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap" rel="stylesheet"/>
<script>
  tailwind.config = {
    theme: {
      extend: {
        colors: {
          "on-tertiary": "#ffffff", "surface": "#f8f9ff", "error-container": "#ffdad6",
          "background": "#f8f9ff", "surface-dim": "#d0dbed", "tertiary-container": "#b05e3d",
          "on-surface": "#121c2a", "secondary-container": "#7bc2ff", "surface-container": "#e6eeff",
          "surface-container-low": "#eff4ff", "outline": "#6d7a77", "on-primary": "#ffffff",
          "surface-container-highest": "#d9e3f6", "on-secondary": "#ffffff", "outline-variant": "#bcc9c6",
          "on-surface-variant": "#3d4947", "secondary": "#006399", "on-background": "#121c2a",
          "on-error": "#ffffff", "error": "#ba1a1a", "primary-container": "#008378",
          "tertiary": "#924628", "surface-container-high": "#dee9fc", "on-error-container": "#93000a",
          "surface-container-lowest": "#ffffff", "on-primary-container": "#f4fffc",
          "surface-variant": "#d9e3f6", "primary": "#00685f"
        },
        spacing: { "stack-lg": "24px", "gutter": "24px", "sidebar-width": "260px", "margin-page": "32px", "stack-md": "16px", "stack-sm": "8px" },
        fontFamily: { "display": ["Inter"], "headline-lg": ["Inter"], "headline-md": ["Inter"], "headline-sm": ["Inter"], "body-lg": ["Inter"], "body-md": ["Inter"], "body-sm": ["Inter"], "label-md": ["JetBrains Mono"], "label-sm": ["JetBrains Mono"] },
        fontSize: {
          "display": ["36px", {"lineHeight": "44px", "letterSpacing": "-0.02em", "fontWeight": "700"}],
          "headline-lg": ["24px", {"lineHeight": "32px", "fontWeight": "600"}],
          "headline-md": ["20px", {"lineHeight": "28px", "fontWeight": "600"}],
          "headline-sm": ["16px", {"lineHeight": "24px", "fontWeight": "600"}],
          "body-lg": ["16px", {"lineHeight": "24px"}], "body-md": ["14px", {"lineHeight": "20px"}], "body-sm": ["12px", {"lineHeight": "16px"}],
          "label-md": ["12px", {"lineHeight": "16px", "fontWeight": "500"}]
        }
      }
    }
  }
</script>
<style>.material-symbols-outlined { font-variation-settings: 'FILL' 0, 'wght' 400, 'GRAD' 0, 'opsz' 24; }</style>
</head>
<body class="bg-background text-on-background font-body-md min-h-screen flex">
{% if user.is_authenticated %}
  {% include "partials/nav.html" with nav_items=nav_items %}
  <div class="flex-1 ml-[260px] flex flex-col min-h-screen">
    <header class="sticky top-0 z-40 border-b border-outline-variant bg-surface shadow-sm flex justify-between items-center h-16 px-gutter">
      <h2 class="font-display text-[24px] font-bold text-primary">{% block page_title %}{% endblock %}</h2>
      <div class="text-body-sm text-on-surface-variant">{{ user.username }}</div>
    </header>
    <main class="flex-1 p-margin-page max-w-[1440px] mx-auto w-full">
      {% if messages %}
        <ul class="mb-stack-md">
          {% for message in messages %}<li class="px-4 py-2 rounded-lg bg-surface-container text-on-surface mb-2">{{ message }}</li>{% endfor %}
        </ul>
      {% endif %}
      {% block content %}{% endblock %}
    </main>
  </div>
{% else %}
  {% block guest_content %}{% endblock %}
{% endif %}
</body>
</html>
```

Note: `nav_items` is provided by a context processor added in Task 2 (so every page gets it without repeating it per-view).

- [ ] **Step 9: `dashboard/templates/dashboard/index.html`**

```html
{% extends "base.html" %}
{% block title %}Dashboard - Nexora GRC{% endblock %}
{% block page_title %}Dashboard{% endblock %}
{% block content %}
<p class="text-on-surface-variant">Dashboard content lands in Task 13.</p>
{% endblock %}
```

- [ ] **Step 10: Write the redirect test**

```python
# dashboard/tests.py
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class DashboardAccessTests(TestCase):
    def test_anonymous_redirects_to_login(self):
        response = self.client.get(reverse("dashboard:index"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_authenticated_user_sees_dashboard(self):
        User.objects.create_user("demo", password="pass12345")
        self.client.login(username="demo", password="pass12345")
        response = self.client.get(reverse("dashboard:index"))
        self.assertEqual(response.status_code, 200)
```

This test references `accounts:login`, which doesn't exist yet — expected to fail until Task 2. Run it after Task 2 instead of now; for this task, just confirm the app boots.

- [ ] **Step 11: Verify the server boots**

Run: `.venv/Scripts/python manage.py migrate && .venv/Scripts/python manage.py runserver`
Expected: server starts with no errors (visiting `/` will 500 until `accounts` exists — that's fine, fixed in Task 2).

- [ ] **Step 12: Commit**

```bash
git add manage.py grc_suite requirements.txt dashboard templates static media .gitignore
git commit -m "Scaffold Django project, base template, and dashboard route"
```

---

### Task 2: `accounts` app — login/logout, nav context processor

**Files:**
- Create: `accounts/__init__.py`, `accounts/apps.py`, `accounts/urls.py`, `accounts/context_processors.py`, `accounts/templates/accounts/login.html`
- Modify: `grc_suite/settings.py` (register `accounts.context_processors.nav_items` in `TEMPLATES[0]["OPTIONS"]["context_processors"]`)
- Test: `accounts/tests.py`

**Interfaces:**
- Produces: URL names `accounts:login`, `accounts:logout`.
- Produces: context processor `nav_items` supplying `[(slug, label, icon, url_name), ...]` to every template (consumed by `templates/partials/nav.html` from Task 1).

- [ ] **Step 1: Scaffold the app**

```bash
.venv/Scripts/python manage.py startapp accounts
```

- [ ] **Step 2: Write the failing test**

```python
# accounts/tests.py
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class LoginTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("demo", password="pass12345")

    def test_login_page_renders(self):
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response.status_code, 200)

    def test_valid_login_redirects_to_dashboard(self):
        response = self.client.post(reverse("accounts:login"), {"username": "demo", "password": "pass12345"})
        self.assertRedirects(response, reverse("dashboard:index"))

    def test_invalid_login_shows_error(self):
        response = self.client.post(reverse("accounts:login"), {"username": "demo", "password": "wrong"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Please enter a correct")

    def test_logout_redirects_to_login(self):
        self.client.login(username="demo", password="pass12345")
        response = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(response, reverse("accounts:login"))
```

- [ ] **Step 3: Run test to verify it fails**

Run: `.venv/Scripts/python manage.py test accounts`
Expected: FAIL — `NoReverseMatch: 'accounts' is not a registered namespace`

- [ ] **Step 4: `accounts/urls.py`**

```python
from django.contrib.auth import views as auth_views
from django.urls import path

app_name = "accounts"
urlpatterns = [
    path("login/", auth_views.LoginView.as_view(template_name="accounts/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
]
```

- [ ] **Step 5: `accounts/templates/accounts/login.html`**

```html
{% extends "base.html" %}
{% block title %}Sign in - Nexora GRC{% endblock %}
{% block guest_content %}
<div class="min-h-screen w-full flex items-center justify-center bg-background">
  <div class="w-full max-w-sm bg-surface-container-lowest border border-outline-variant rounded-lg shadow-sm p-8">
    <h1 class="font-headline-lg text-headline-lg font-bold text-primary mb-1">Nexora GRC</h1>
    <p class="text-body-sm text-on-surface-variant mb-6">Sign in to continue</p>
    <form method="post">
      {% csrf_token %}
      {% if form.errors %}
        <p class="text-error text-body-sm mb-4">Please enter a correct username and password.</p>
      {% endif %}
      <label class="block text-body-sm font-bold mb-1" for="id_username">Username</label>
      <input class="w-full border border-outline-variant rounded-lg px-3 py-2 mb-4 focus:border-primary focus:outline-none" type="text" name="username" id="id_username" required>
      <label class="block text-body-sm font-bold mb-1" for="id_password">Password</label>
      <input class="w-full border border-outline-variant rounded-lg px-3 py-2 mb-6 focus:border-primary focus:outline-none" type="password" name="password" id="id_password" required>
      <button type="submit" class="w-full bg-primary text-on-primary py-2 px-4 rounded-lg font-headline-sm hover:opacity-90 transition-opacity">Sign in</button>
    </form>
  </div>
</div>
{% endblock %}
```

- [ ] **Step 6: `accounts/context_processors.py`**

```python
def nav_items(request):
    return {
        "nav_items": [
            ("dashboard", "Dashboard", "dashboard", "dashboard:index"),
            ("risk_register", "Risk Register", "security", "risk_register:list"),
            ("soa_generator", "SOA Generator", "settings_applications", "soa_generator:list"),
            ("evidence_tracker", "Evidence Tracker", "inventory_2", "evidence_tracker:list"),
            ("policy_gap_analyzer", "Policy Gap Analyzer", "rule_folder", "policy_gap_analyzer:upload"),
        ]
    }
```

- [ ] **Step 7: Register the context processor and app in `grc_suite/settings.py`**

Add `"accounts.context_processors.nav_items"` to the `context_processors` list from Task 1 Step 4, and confirm `"accounts"` is already in `INSTALLED_APPS` (it was added in Task 1).

- [ ] **Step 8: Run tests to verify they pass**

Run: `.venv/Scripts/python manage.py test accounts dashboard`
Expected: All PASS (the Task 1 dashboard test now resolves `accounts:login`).

- [ ] **Step 9: Create the real superuser account for manual testing**

Run: `.venv/Scripts/python manage.py createsuperuser` (interactive — pick any username/password locally).

- [ ] **Step 10: Commit**

```bash
git add accounts grc_suite/settings.py
git commit -m "Add accounts app with login/logout and shared nav context processor"
```

---

### Task 3: `core` app — Control/Asset/Threat models, admin, 93-control ISO catalog

**Files:**
- Create: `core/__init__.py`, `core/apps.py`, `core/models.py`, `core/admin.py`, `core/control_catalog_data.py`, `core/migrations/0001_initial.py` (generated), `core/migrations/0002_seed_controls.py` (data migration)
- Test: `core/tests.py`

**Interfaces:**
- Produces: `core.models.Control` (fields: `control_id` PK str, `theme` str, `clause` str, `description` text), `core.models.Asset` (`id`, `name`, `category`, `owner`, `criticality`, `created_at`), `core.models.Threat` (`id`, `description`, `category`) — consumed by every later app.

- [ ] **Step 1: Scaffold the app**

```bash
.venv/Scripts/python manage.py startapp core
```

- [ ] **Step 2: Write `core/models.py`**

```python
from django.db import models


class Control(models.Model):
    control_id = models.CharField(max_length=10, primary_key=True)
    theme = models.CharField(max_length=20)
    clause = models.CharField(max_length=200)
    description = models.TextField()

    class Meta:
        ordering = ["control_id"]

    def __str__(self):
        return f"{self.control_id} {self.clause}"


class Asset(models.Model):
    CRITICALITY_CHOICES = [("Low", "Low"), ("Medium", "Medium"), ("High", "High"), ("Critical", "Critical")]

    name = models.CharField(max_length=200)
    category = models.CharField(max_length=100, blank=True)
    owner = models.CharField(max_length=100, blank=True)
    criticality = models.CharField(max_length=10, choices=CRITICALITY_CHOICES, default="Medium")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Threat(models.Model):
    description = models.CharField(max_length=255)
    category = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ["description"]

    def __str__(self):
        return self.description
```

- [ ] **Step 3: Write `core/control_catalog_data.py`**

This is the full ISO/IEC 27001:2022 Annex A catalog (93 controls, 4 themes) used only by the data migration below.

```python
"""The 93-control ISO/IEC 27001:2022 Annex A catalog: (control_id, theme, clause, description)."""

ORG = "Organizational"
PEOPLE = "People"
PHYSICAL = "Physical"
TECH = "Technological"

CONTROLS = [
    ("A.5.1", ORG, "Policies for information security", "Top-level information security policy set and reviewed by management."),
    ("A.5.2", ORG, "Information security roles and responsibilities", "Security roles and responsibilities defined and allocated."),
    ("A.5.3", ORG, "Segregation of duties", "Conflicting duties and responsibilities kept separate to reduce misuse risk."),
    ("A.5.4", ORG, "Management responsibilities", "Management requires staff to apply security per policy and procedures."),
    ("A.5.5", ORG, "Contact with authorities", "Appropriate contacts with relevant authorities maintained."),
    ("A.5.6", ORG, "Contact with special interest groups", "Contacts with security forums and professional associations maintained."),
    ("A.5.7", ORG, "Threat intelligence", "Information on security threats collected and analyzed."),
    ("A.5.8", ORG, "Information security in project management", "Security integrated into project management regardless of project type."),
    ("A.5.9", ORG, "Inventory of information and other associated assets", "Assets and their owners identified and inventoried."),
    ("A.5.10", ORG, "Acceptable use of information and other associated assets", "Rules for acceptable use and handling of assets defined."),
    ("A.5.11", ORG, "Return of assets", "Assets returned by personnel on change or termination of employment."),
    ("A.5.12", ORG, "Classification of information", "Information classified according to confidentiality, integrity, availability and requirements."),
    ("A.5.13", ORG, "Labelling of information", "Labelling procedures developed and implemented per classification scheme."),
    ("A.5.14", ORG, "Information transfer", "Rules and procedures for information transfer between parties established."),
    ("A.5.15", ORG, "Access control", "Rules to control physical and logical access based on business requirements."),
    ("A.5.16", ORG, "Identity management", "Full lifecycle of identities managed."),
    ("A.5.17", ORG, "Authentication information", "Allocation and management of authentication information controlled."),
    ("A.5.18", ORG, "Access rights", "Access rights provisioned, reviewed, and revoked per access control policy."),
    ("A.5.19", ORG, "Information security in supplier relationships", "Processes to manage security risks from supplier use of assets."),
    ("A.5.20", ORG, "Addressing information security within supplier agreements", "Relevant security requirements established and agreed with each supplier."),
    ("A.5.21", ORG, "Managing information security in the ICT supply chain", "Security risks in the ICT products/services supply chain managed."),
    ("A.5.22", ORG, "Monitoring, review and change management of supplier services", "Supplier security practice and service delivery regularly monitored."),
    ("A.5.23", ORG, "Information security for use of cloud services", "Processes for acquisition, use and exit from cloud services defined."),
    ("A.5.24", ORG, "Information security incident management planning and preparation", "Roles, procedures, and tools for incident response planned in advance."),
    ("A.5.25", ORG, "Assessment and decision on information security events", "Events assessed and categorized as incidents or not."),
    ("A.5.26", ORG, "Response to information security incidents", "Incidents responded to per documented procedures."),
    ("A.5.27", ORG, "Learning from information security incidents", "Knowledge from incidents used to strengthen controls."),
    ("A.5.28", ORG, "Collection of evidence", "Procedures for identification, collection and preservation of incident evidence."),
    ("A.5.29", ORG, "Information security during disruption", "Security maintained at an appropriate level during disruption."),
    ("A.5.30", ORG, "ICT readiness for business continuity", "ICT readiness planned, implemented and tested against continuity objectives."),
    ("A.5.31", ORG, "Legal, statutory, regulatory and contractual requirements", "Legal, regulatory and contractual security requirements identified and met."),
    ("A.5.32", ORG, "Intellectual property rights", "Procedures to protect intellectual property rights implemented."),
    ("A.5.33", ORG, "Protection of records", "Records protected from loss, destruction, falsification and unauthorized access."),
    ("A.5.34", ORG, "Privacy and protection of PII", "Privacy and PII protection requirements identified and met."),
    ("A.5.35", ORG, "Independent review of information security", "Security approach independently reviewed at planned intervals."),
    ("A.5.36", ORG, "Compliance with policies, rules and standards for information security", "Compliance with security policy and standards regularly reviewed."),
    ("A.5.37", ORG, "Documented operating procedures", "Operating procedures for information processing facilities documented and available."),
    ("A.6.1", PEOPLE, "Screening", "Background verification checks carried out on candidates before hiring."),
    ("A.6.2", PEOPLE, "Terms and conditions of employment", "Employment agreements state personnel and organization security responsibilities."),
    ("A.6.3", PEOPLE, "Information security awareness, education and training", "Personnel receive appropriate awareness, education and training, updated regularly."),
    ("A.6.4", PEOPLE, "Disciplinary process", "A formalized disciplinary process for security policy violations communicated."),
    ("A.6.5", PEOPLE, "Responsibilities after termination or change of employment", "Security responsibilities remaining valid after termination defined and enforced."),
    ("A.6.6", PEOPLE, "Confidentiality or non-disclosure agreements", "Confidentiality agreements identified, documented and signed by relevant parties."),
    ("A.6.7", PEOPLE, "Remote working", "Security measures for personnel working remotely implemented."),
    ("A.6.8", PEOPLE, "Information security event reporting", "Mechanism for personnel to report observed or suspected events."),
    ("A.7.1", PHYSICAL, "Physical security perimeters", "Security perimeters defined and used to protect sensitive areas."),
    ("A.7.2", PHYSICAL, "Physical entry", "Secure areas protected by appropriate entry controls."),
    ("A.7.3", PHYSICAL, "Securing offices, rooms and facilities", "Physical security for offices, rooms and facilities designed and applied."),
    ("A.7.4", PHYSICAL, "Physical security monitoring", "Premises continuously monitored for unauthorized physical access."),
    ("A.7.5", PHYSICAL, "Protecting against physical and environmental threats", "Protection against natural disasters and environmental threats designed and applied."),
    ("A.7.6", PHYSICAL, "Working in secure areas", "Security measures for working in secure areas designed and applied."),
    ("A.7.7", PHYSICAL, "Clear desk and clear screen", "Clear desk rules for papers/media and clear screen rules defined."),
    ("A.7.8", PHYSICAL, "Equipment siting and protection", "Equipment sited and protected to reduce environmental and access risks."),
    ("A.7.9", PHYSICAL, "Security of assets off-premises", "Off-site assets protected considering the risks of working outside."),
    ("A.7.10", PHYSICAL, "Storage media", "Storage media managed through its lifecycle per classification scheme."),
    ("A.7.11", PHYSICAL, "Supporting utilities", "Facilities protected from power and utility failures."),
    ("A.7.12", PHYSICAL, "Cabling security", "Power and telecom cabling protected from interception, interference or damage."),
    ("A.7.13", PHYSICAL, "Equipment maintenance", "Equipment maintained correctly to ensure availability and integrity."),
    ("A.7.14", PHYSICAL, "Secure disposal or re-use of equipment", "Storage-containing equipment verified sensitive data removed before disposal or reuse."),
    ("A.8.1", TECH, "User endpoint devices", "Information on endpoint devices protected."),
    ("A.8.2", TECH, "Privileged access rights", "Allocation and use of privileged access rights restricted and managed."),
    ("A.8.3", TECH, "Information access restriction", "Access to information and application functions restricted per access policy."),
    ("A.8.4", TECH, "Access to source code", "Read/write access to source code, tools and libraries managed."),
    ("A.8.5", TECH, "Secure authentication", "Secure authentication technologies and procedures implemented per access control policy."),
    ("A.8.6", TECH, "Capacity management", "Use of resources monitored and adjusted per current/future capacity needs."),
    ("A.8.7", TECH, "Protection against malware", "Protection against malware implemented and supported by user awareness."),
    ("A.8.8", TECH, "Management of technical vulnerabilities", "Technical vulnerability information obtained, exposure evaluated, remediation applied."),
    ("A.8.9", TECH, "Configuration management", "Security configurations for hardware, software, services and networks established."),
    ("A.8.10", TECH, "Information deletion", "Information stored in systems and devices deleted when no longer required."),
    ("A.8.11", TECH, "Data masking", "Data masking used per access control policy and business requirements."),
    ("A.8.12", TECH, "Data leakage prevention", "Data leakage prevention measures applied to systems, networks and devices."),
    ("A.8.13", TECH, "Backup", "Backup copies of information and software maintained and tested regularly."),
    ("A.8.14", TECH, "Redundancy of information processing facilities", "Redundancy implemented to meet availability requirements."),
    ("A.8.15", TECH, "Logging", "Logs recording activities, exceptions, faults and events produced and reviewed."),
    ("A.8.16", TECH, "Monitoring activities", "Networks, systems and applications monitored for anomalous behavior."),
    ("A.8.17", TECH, "Clock synchronization", "Clocks of systems synchronized to approved time sources."),
    ("A.8.18", TECH, "Use of privileged utility programs", "Use of utility programs that could override controls restricted."),
    ("A.8.19", TECH, "Installation of software on operational systems", "Procedures to securely manage software installation on operational systems."),
    ("A.8.20", TECH, "Networks security", "Networks and network devices secured, managed and controlled."),
    ("A.8.21", TECH, "Security of network services", "Security mechanisms and service levels of network services identified and managed."),
    ("A.8.22", TECH, "Segregation of networks", "Groups of information services, users and systems segregated on networks."),
    ("A.8.23", TECH, "Web filtering", "Access to external websites managed to reduce exposure to malicious content."),
    ("A.8.24", TECH, "Use of cryptography", "Rules for effective use of cryptography, including key management, defined."),
    ("A.8.25", TECH, "Secure development life cycle", "Rules for secure development of software and systems established."),
    ("A.8.26", TECH, "Application security requirements", "Security requirements identified and specified when developing/acquiring applications."),
    ("A.8.27", TECH, "Secure system architecture and engineering principles", "Secure engineering principles established and applied to system development."),
    ("A.8.28", TECH, "Secure coding", "Secure coding principles applied to software development."),
    ("A.8.29", TECH, "Security testing in development and acceptance", "Security testing processes defined and implemented in development lifecycle."),
    ("A.8.30", TECH, "Outsourced development", "Outsourced system development directed, monitored and reviewed."),
    ("A.8.31", TECH, "Separation of development, test and production environments", "Development, testing and production environments separated and secured."),
    ("A.8.32", TECH, "Change management", "Changes to information processing facilities and systems subject to change control."),
    ("A.8.33", TECH, "Test information", "Test information appropriately selected, protected and managed."),
    ("A.8.34", TECH, "Protection of information systems during audit testing", "Audits and assessments planned to minimize disruption to operational systems."),
]
```

- [ ] **Step 4: `core/admin.py`**

```python
from django.contrib import admin
from .models import Asset, Control, Threat


@admin.register(Control)
class ControlAdmin(admin.ModelAdmin):
    list_display = ("control_id", "theme", "clause")
    list_filter = ("theme",)
    search_fields = ("control_id", "clause", "description")


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "owner", "criticality")
    list_filter = ("criticality",)


@admin.register(Threat)
class ThreatAdmin(admin.ModelAdmin):
    list_display = ("description", "category")
```

- [ ] **Step 5: Generate the schema migration**

Run: `.venv/Scripts/python manage.py makemigrations core`
Expected: creates `core/migrations/0001_initial.py`.

- [ ] **Step 6: Write the data migration `core/migrations/0002_seed_controls.py`**

```python
from django.db import migrations
from core.control_catalog_data import CONTROLS


def seed_controls(apps, schema_editor):
    Control = apps.get_model("core", "Control")
    Control.objects.bulk_create(
        [Control(control_id=cid, theme=theme, clause=clause, description=desc)
         for cid, theme, clause, desc in CONTROLS],
        ignore_conflicts=True,
    )


def unseed_controls(apps, schema_editor):
    Control = apps.get_model("core", "Control")
    Control.objects.filter(control_id__in=[c[0] for c in CONTROLS]).delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0001_initial")]
    operations = [migrations.RunPython(seed_controls, unseed_controls)]
```

- [ ] **Step 7: Write the failing test**

```python
# core/tests.py
from django.test import TestCase
from .models import Control


class ControlCatalogTests(TestCase):
    def test_catalog_has_93_controls(self):
        self.assertEqual(Control.objects.count(), 93)

    def test_theme_counts_match_iso_structure(self):
        self.assertEqual(Control.objects.filter(theme="Organizational").count(), 37)
        self.assertEqual(Control.objects.filter(theme="People").count(), 8)
        self.assertEqual(Control.objects.filter(theme="Physical").count(), 14)
        self.assertEqual(Control.objects.filter(theme="Technological").count(), 34)

    def test_known_control_present(self):
        control = Control.objects.get(control_id="A.5.1")
        self.assertEqual(control.clause, "Policies for information security")
```

- [ ] **Step 8: Run migrations and tests**

Run: `.venv/Scripts/python manage.py migrate && .venv/Scripts/python manage.py test core`
Expected: PASS (migrate loads all 93 rows; `manage.py test` runs migrations against a fresh test DB automatically, so the data migration also runs there).

- [ ] **Step 9: Commit**

```bash
git add core
git commit -m "Add core app: Control/Asset/Threat models and full ISO 27001:2022 Annex A catalog"
```

---

### Task 4: `core` — Asset & Threat CRUD (list/create/edit/delete)

**Files:**
- Create: `core/forms.py`, `core/urls.py`, `core/views.py`
- Create: `core/templates/core/asset_list.html`, `core/templates/core/asset_form.html`, `core/templates/core/threat_list.html`, `core/templates/core/threat_form.html`
- Modify: `grc_suite/urls.py` (add `path("assets/", include("core.urls"))`)
- Test: `core/tests.py` (extend)

**Interfaces:**
- Produces: URL names `core:asset_list`, `core:asset_create`, `core:asset_edit`, `core:asset_delete`, `core:threat_list`, `core:threat_create`, `core:threat_edit`, `core:threat_delete`. Consumed by `risk_register` forms (Task 6) as the "create asset/threat inline" links.

- [ ] **Step 1: Write the failing test**

```python
# core/tests.py (append)
from django.contrib.auth.models import User
from django.urls import reverse


class AssetCrudTests(TestCase):
    def setUp(self):
        User.objects.create_user("demo", password="pass12345")
        self.client.login(username="demo", password="pass12345")

    def test_create_asset(self):
        response = self.client.post(reverse("core:asset_create"), {
            "name": "Customer DB", "category": "Database", "owner": "Platform Team", "criticality": "High",
        })
        self.assertRedirects(response, reverse("core:asset_list"))
        self.assertTrue(Asset.objects.filter(name="Customer DB").exists())

    def test_asset_list_shows_created_asset(self):
        Asset.objects.create(name="Payment API", category="Service", owner="Payments", criticality="Critical")
        response = self.client.get(reverse("core:asset_list"))
        self.assertContains(response, "Payment API")
```

Add `from .models import Asset` to the top of `core/tests.py` if not already present.

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/Scripts/python manage.py test core.AssetCrudTests`
Expected: FAIL — `NoReverseMatch`.

- [ ] **Step 3: `core/forms.py`**

```python
from django import forms
from .models import Asset, Threat


class AssetForm(forms.ModelForm):
    class Meta:
        model = Asset
        fields = ["name", "category", "owner", "criticality"]


class ThreatForm(forms.ModelForm):
    class Meta:
        model = Threat
        fields = ["description", "category"]
```

- [ ] **Step 4: `core/views.py`**

```python
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from .forms import AssetForm, ThreatForm
from .models import Asset, Threat


@login_required
def asset_list(request):
    return render(request, "core/asset_list.html", {"active_page": "risk_register", "assets": Asset.objects.all()})


@login_required
def asset_form(request, pk=None):
    asset = get_object_or_404(Asset, pk=pk) if pk else None
    form = AssetForm(request.POST or None, instance=asset)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("core:asset_list")
    return render(request, "core/asset_form.html", {"active_page": "risk_register", "form": form, "asset": asset})


@login_required
def asset_delete(request, pk):
    get_object_or_404(Asset, pk=pk).delete()
    return redirect("core:asset_list")


@login_required
def threat_list(request):
    return render(request, "core/threat_list.html", {"active_page": "risk_register", "threats": Threat.objects.all()})


@login_required
def threat_form(request, pk=None):
    threat = get_object_or_404(Threat, pk=pk) if pk else None
    form = ThreatForm(request.POST or None, instance=threat)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("core:threat_list")
    return render(request, "core/threat_form.html", {"active_page": "risk_register", "form": form, "threat": threat})


@login_required
def threat_delete(request, pk):
    get_object_or_404(Threat, pk=pk).delete()
    return redirect("core:threat_list")
```

- [ ] **Step 5: `core/urls.py`**

```python
from django.urls import path
from . import views

app_name = "core"
urlpatterns = [
    path("", views.asset_list, name="asset_list"),
    path("new/", views.asset_form, name="asset_create"),
    path("<int:pk>/edit/", views.asset_form, name="asset_edit"),
    path("<int:pk>/delete/", views.asset_delete, name="asset_delete"),
    path("threats/", views.threat_list, name="threat_list"),
    path("threats/new/", views.threat_form, name="threat_create"),
    path("threats/<int:pk>/edit/", views.threat_form, name="threat_edit"),
    path("threats/<int:pk>/delete/", views.threat_delete, name="threat_delete"),
]
```

- [ ] **Step 6: Wire into `grc_suite/urls.py`**

Add `path("assets/", include("core.urls")),` above the `risks/` line.

- [ ] **Step 7: Templates**

```html
<!-- core/templates/core/asset_list.html -->
{% extends "base.html" %}
{% block title %}Assets - Nexora GRC{% endblock %}
{% block page_title %}Assets{% endblock %}
{% block content %}
<div class="flex justify-between items-center mb-stack-md">
  <p class="text-on-surface-variant">Assets referenced by the Risk Register.</p>
  <a href="{% url 'core:asset_create' %}" class="bg-primary text-on-primary px-4 py-2 rounded-lg font-headline-sm">+ Add Asset</a>
</div>
<div class="bg-surface-container-lowest border border-outline-variant rounded-lg shadow-sm overflow-x-auto">
  <table class="w-full text-body-md">
    <thead class="bg-surface-container-low text-label-md font-label-md uppercase text-on-surface-variant">
      <tr><th class="text-left p-3">Name</th><th class="text-left p-3">Category</th><th class="text-left p-3">Owner</th><th class="text-left p-3">Criticality</th><th class="p-3"></th></tr>
    </thead>
    <tbody>
      {% for asset in assets %}
      <tr class="border-t border-outline-variant hover:bg-surface-container-low">
        <td class="p-3">{{ asset.name }}</td>
        <td class="p-3">{{ asset.category }}</td>
        <td class="p-3">{{ asset.owner }}</td>
        <td class="p-3">{{ asset.criticality }}</td>
        <td class="p-3 text-right"><a href="{% url 'core:asset_edit' asset.pk %}" class="text-primary">Edit</a></td>
      </tr>
      {% empty %}
      <tr><td colspan="5" class="p-6 text-center text-on-surface-variant">No assets yet. Add your first asset to start tracking risk.</td></tr>
      {% endfor %}
    </tbody>
  </table>
</div>
{% endblock %}
```

```html
<!-- core/templates/core/asset_form.html -->
{% extends "base.html" %}
{% block title %}Asset - Nexora GRC{% endblock %}
{% block page_title %}{% if asset %}Edit Asset{% else %}Add Asset{% endif %}{% endblock %}
{% block content %}
<form method="post" class="bg-surface-container-lowest border border-outline-variant rounded-lg shadow-sm p-6 max-w-lg flex flex-col gap-4">
  {% csrf_token %}
  {% for field in form %}
  <div>
    <label class="block text-body-sm font-bold mb-1">{{ field.label }}</label>
    {{ field }}
    {% if field.errors %}<p class="text-error text-body-sm">{{ field.errors.0 }}</p>{% endif %}
  </div>
  {% endfor %}
  <button type="submit" class="bg-primary text-on-primary py-2 px-4 rounded-lg font-headline-sm w-fit">Save</button>
</form>
{% endblock %}
```

```html
<!-- core/templates/core/threat_list.html -->
{% extends "base.html" %}
{% block title %}Threats - Nexora GRC{% endblock %}
{% block page_title %}Threats{% endblock %}
{% block content %}
<div class="flex justify-between items-center mb-stack-md">
  <p class="text-on-surface-variant">Threats referenced by the Risk Register.</p>
  <a href="{% url 'core:threat_create' %}" class="bg-primary text-on-primary px-4 py-2 rounded-lg font-headline-sm">+ Add Threat</a>
</div>
<div class="bg-surface-container-lowest border border-outline-variant rounded-lg shadow-sm overflow-x-auto">
  <table class="w-full text-body-md">
    <thead class="bg-surface-container-low text-label-md font-label-md uppercase text-on-surface-variant">
      <tr><th class="text-left p-3">Description</th><th class="text-left p-3">Category</th><th class="p-3"></th></tr>
    </thead>
    <tbody>
      {% for threat in threats %}
      <tr class="border-t border-outline-variant hover:bg-surface-container-low">
        <td class="p-3">{{ threat.description }}</td>
        <td class="p-3">{{ threat.category }}</td>
        <td class="p-3 text-right"><a href="{% url 'core:threat_edit' threat.pk %}" class="text-primary">Edit</a></td>
      </tr>
      {% empty %}
      <tr><td colspan="3" class="p-6 text-center text-on-surface-variant">No threats yet.</td></tr>
      {% endfor %}
    </tbody>
  </table>
</div>
{% endblock %}
```

```html
<!-- core/templates/core/threat_form.html -->
{% extends "base.html" %}
{% block title %}Threat - Nexora GRC{% endblock %}
{% block page_title %}{% if threat %}Edit Threat{% else %}Add Threat{% endif %}{% endblock %}
{% block content %}
<form method="post" class="bg-surface-container-lowest border border-outline-variant rounded-lg shadow-sm p-6 max-w-lg flex flex-col gap-4">
  {% csrf_token %}
  {% for field in form %}
  <div>
    <label class="block text-body-sm font-bold mb-1">{{ field.label }}</label>
    {{ field }}
    {% if field.errors %}<p class="text-error text-body-sm">{{ field.errors.0 }}</p>{% endif %}
  </div>
  {% endfor %}
  <button type="submit" class="bg-primary text-on-primary py-2 px-4 rounded-lg font-headline-sm w-fit">Save</button>
</form>
{% endblock %}
```

Add a small default widget style so plain `{{ field }}` renders reasonably: append to `core/forms.py` a shared `__init__` isn't necessary — instead add this to `templates/base.html` right before `</head>` (applies globally via Tailwind's forms plugin already loaded in Task 1 Step 8's CDN URL, which auto-styles inputs/selects/textareas acceptably out of the box). No extra step needed.

- [ ] **Step 8: Run tests to verify they pass**

Run: `.venv/Scripts/python manage.py test core`
Expected: PASS

- [ ] **Step 9: Commit**

```bash
git add core grc_suite/urls.py
git commit -m "Add Asset and Threat CRUD views/templates to core app"
```

---

### Task 5: `risk_register` — Risk model with score/level logic

**Files:**
- Create: `risk_register/__init__.py`, `risk_register/apps.py`, `risk_register/models.py`, `risk_register/admin.py`
- Test: `risk_register/tests.py`

**Interfaces:**
- Produces: `risk_register.models.Risk` with `.risk_score` (int) and `.risk_level` (str) properties — consumed by Task 6 views/templates and Task 13 dashboard aggregation.

- [ ] **Step 1: Scaffold the app**

```bash
.venv/Scripts/python manage.py startapp risk_register
```

- [ ] **Step 2: Write the failing test**

```python
# risk_register/tests.py
from django.test import TestCase
from core.models import Asset, Threat
from .models import Risk


class RiskScoringTests(TestCase):
    def setUp(self):
        self.asset = Asset.objects.create(name="Customer DB", criticality="High")
        self.threat = Threat.objects.create(description="SQL Injection")

    def _risk(self, likelihood, impact):
        return Risk.objects.create(asset=self.asset, threat=self.threat, likelihood=likelihood, impact=impact)

    def test_score_is_likelihood_times_impact(self):
        self.assertEqual(self._risk(4, 5).risk_score, 20)

    def test_level_boundaries(self):
        self.assertEqual(self._risk(1, 4).risk_level, "Low")     # score 4
        self.assertEqual(self._risk(1, 5).risk_level, "Medium")  # score 5
        self.assertEqual(self._risk(2, 5).risk_level, "High")    # score 10
        self.assertEqual(self._risk(4, 4).risk_level, "Critical")  # score 16
```

- [ ] **Step 3: Run test to verify it fails**

Run: `.venv/Scripts/python manage.py test risk_register`
Expected: FAIL — `ModuleNotFoundError` / no such app registered yet.

- [ ] **Step 4: `risk_register/models.py`**

```python
from django.db import models
from core.models import Asset, Control, Threat

LIKELIHOOD_CHOICES = [(1, "1 - Rare"), (2, "2 - Unlikely"), (3, "3 - Possible"), (4, "4 - Likely"), (5, "5 - Almost Certain")]
IMPACT_CHOICES = [(1, "1 - Negligible"), (2, "2 - Minor"), (3, "3 - Moderate"), (4, "4 - Major"), (5, "5 - Severe")]
TREATMENT_CHOICES = [("Accept", "Accept"), ("Mitigate", "Mitigate"), ("Transfer", "Transfer"), ("Avoid", "Avoid")]


class Risk(models.Model):
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="risks")
    threat = models.ForeignKey(Threat, on_delete=models.CASCADE, related_name="risks")
    likelihood = models.PositiveSmallIntegerField(choices=LIKELIHOOD_CHOICES)
    impact = models.PositiveSmallIntegerField(choices=IMPACT_CHOICES)
    treatment = models.CharField(max_length=10, choices=TREATMENT_CHOICES, default="Mitigate")
    linked_controls = models.ManyToManyField(Control, blank=True, related_name="risks")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def risk_score(self):
        return self.likelihood * self.impact

    @property
    def risk_level(self):
        score = self.risk_score
        if score >= 16:
            return "Critical"
        if score >= 10:
            return "High"
        if score >= 5:
            return "Medium"
        return "Low"

    def __str__(self):
        return f"{self.asset} / {self.threat}"
```

- [ ] **Step 5: `risk_register/admin.py`**

```python
from django.contrib import admin
from .models import Risk


@admin.register(Risk)
class RiskAdmin(admin.ModelAdmin):
    list_display = ("asset", "threat", "risk_score", "risk_level", "treatment")
    list_filter = ("treatment",)
```

- [ ] **Step 6: Add `"risk_register"` to `INSTALLED_APPS`**

Already added in Task 1 Step 4 — confirm it's present.

- [ ] **Step 7: Generate and run migration**

Run: `.venv/Scripts/python manage.py makemigrations risk_register && .venv/Scripts/python manage.py migrate`

- [ ] **Step 8: Run tests to verify they pass**

Run: `.venv/Scripts/python manage.py test risk_register`
Expected: PASS

- [ ] **Step 9: Commit**

```bash
git add risk_register
git commit -m "Add risk_register app with Risk model and score/level logic"
```

---

### Task 6: `risk_register` — views, templates, CSV import/export

**Files:**
- Create: `risk_register/forms.py`, `risk_register/urls.py`, `risk_register/views.py`, `risk_register/csv_io.py`
- Create: `risk_register/templates/risk_register/risk_list.html`, `risk_register/templates/risk_register/risk_form.html`, `risk_register/templates/risk_register/risk_import.html`
- Modify: `grc_suite/urls.py` (already wired in Task 1 as `path("risks/", include("risk_register.urls"))`)
- Test: `risk_register/tests.py` (extend)

**Interfaces:**
- Produces: URL names `risk_register:list`, `risk_register:create`, `risk_register:edit`, `risk_register:delete`, `risk_register:export_csv`, `risk_register:import_csv`. Consumed by Task 13 dashboard nav/links and Task 15 README.
- Produces: `risk_register.csv_io.export_rows(queryset) -> list[list[str]]` and `risk_register.csv_io.import_rows(rows: list[dict]) -> tuple[int, list[str]]` (created count, error messages) — pure functions, independently testable.

- [ ] **Step 1: Write the failing tests**

```python
# risk_register/tests.py (append)
import io
from django.contrib.auth.models import User
from django.urls import reverse
from .csv_io import export_rows, import_rows


class RiskCsvTests(TestCase):
    def setUp(self):
        self.asset = Asset.objects.create(name="Customer DB", criticality="High")
        self.threat = Threat.objects.create(description="SQL Injection")
        Risk.objects.create(asset=self.asset, threat=self.threat, likelihood=4, impact=5)

    def test_export_rows_includes_header_and_data(self):
        rows = export_rows(Risk.objects.all())
        self.assertEqual(rows[0], ["Asset", "Threat", "Likelihood", "Impact", "Risk Score", "Risk Level", "Treatment"])
        self.assertEqual(rows[1][:2], ["Customer DB", "SQL Injection"])

    def test_import_rows_creates_risk_and_reuses_existing_asset(self):
        created, errors = import_rows([
            {"asset_name": "Customer DB", "threat_description": "SQL Injection", "likelihood": "3", "impact": "4", "treatment": "Mitigate"},
            {"asset_name": "New Asset", "threat_description": "New Threat", "likelihood": "2", "impact": "2", "treatment": "Accept"},
        ])
        self.assertEqual(created, 2)
        self.assertEqual(errors, [])
        self.assertEqual(Risk.objects.count(), 3)
        self.assertEqual(Asset.objects.filter(name="Customer DB").count(), 1)

    def test_import_rows_reports_bad_row_without_stopping(self):
        created, errors = import_rows([
            {"asset_name": "", "threat_description": "Missing asset name", "likelihood": "3", "impact": "4", "treatment": "Mitigate"},
            {"asset_name": "Good Asset", "threat_description": "Good Threat", "likelihood": "3", "impact": "4", "treatment": "Mitigate"},
        ])
        self.assertEqual(created, 1)
        self.assertEqual(len(errors), 1)


class RiskViewTests(TestCase):
    def setUp(self):
        User.objects.create_user("demo", password="pass12345")
        self.client.login(username="demo", password="pass12345")
        self.asset = Asset.objects.create(name="Customer DB", criticality="High")
        self.threat = Threat.objects.create(description="SQL Injection")

    def test_list_shows_empty_state(self):
        response = self.client.get(reverse("risk_register:list"))
        self.assertContains(response, "No risks yet")

    def test_create_risk(self):
        response = self.client.post(reverse("risk_register:create"), {
            "asset": self.asset.pk, "threat": self.threat.pk, "likelihood": 4, "impact": 5, "treatment": "Mitigate",
        })
        self.assertRedirects(response, reverse("risk_register:list"))
        self.assertEqual(Risk.objects.count(), 1)

    def test_export_csv_returns_csv_content_type(self):
        Risk.objects.create(asset=self.asset, threat=self.threat, likelihood=4, impact=5)
        response = self.client.get(reverse("risk_register:export_csv"))
        self.assertEqual(response["Content-Type"], "text/csv")
        self.assertIn(b"Customer DB", response.content)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/Scripts/python manage.py test risk_register`
Expected: FAIL — `ModuleNotFoundError: No module named 'risk_register.csv_io'`

- [ ] **Step 3: `risk_register/csv_io.py`**

```python
from core.models import Asset, Threat
from .models import IMPACT_CHOICES, LIKELIHOOD_CHOICES, Risk

HEADER = ["Asset", "Threat", "Likelihood", "Impact", "Risk Score", "Risk Level", "Treatment"]


def export_rows(queryset):
    rows = [HEADER]
    for risk in queryset:
        rows.append([risk.asset.name, risk.threat.description, str(risk.likelihood), str(risk.impact),
                     str(risk.risk_score), risk.risk_level, risk.treatment])
    return rows


def import_rows(rows):
    """rows: iterable of dicts with keys asset_name, threat_description, likelihood, impact, treatment.
    Returns (created_count, error_messages). A bad row is skipped and reported, not fatal."""
    created = 0
    errors = []
    valid_treatments = {choice[0] for choice in Risk._meta.get_field("treatment").choices}
    valid_scale = {str(choice[0]) for choice in LIKELIHOOD_CHOICES}
    for i, row in enumerate(rows, start=1):
        asset_name = (row.get("asset_name") or "").strip()
        threat_description = (row.get("threat_description") or "").strip()
        likelihood = (row.get("likelihood") or "").strip()
        impact = (row.get("impact") or "").strip()
        treatment = (row.get("treatment") or "Mitigate").strip()
        if not asset_name or not threat_description:
            errors.append(f"Row {i}: asset_name and threat_description are required.")
            continue
        if likelihood not in valid_scale or impact not in valid_scale:
            errors.append(f"Row {i}: likelihood/impact must be 1-5.")
            continue
        if treatment not in valid_treatments:
            errors.append(f"Row {i}: unknown treatment '{treatment}'.")
            continue
        asset, _ = Asset.objects.get_or_create(name=asset_name)
        threat, _ = Threat.objects.get_or_create(description=threat_description)
        Risk.objects.create(asset=asset, threat=threat, likelihood=int(likelihood), impact=int(impact), treatment=treatment)
        created += 1
    return created, errors
```

- [ ] **Step 4: `risk_register/forms.py`**

```python
from django import forms
from .models import Risk


class RiskForm(forms.ModelForm):
    class Meta:
        model = Risk
        fields = ["asset", "threat", "likelihood", "impact", "treatment", "linked_controls"]
        widgets = {"linked_controls": forms.CheckboxSelectMultiple}


class RiskImportForm(forms.Form):
    csv_file = forms.FileField()
```

- [ ] **Step 5: `risk_register/views.py`**

```python
import csv
import io

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from .csv_io import export_rows, import_rows
from .forms import RiskForm, RiskImportForm
from .models import Risk


@login_required
def risk_list(request):
    risks = Risk.objects.select_related("asset", "threat").all()
    level = request.GET.get("level")
    if level:
        risks = [r for r in risks if r.risk_level == level]
    return render(request, "risk_register/risk_list.html", {"active_page": "risk_register", "risks": risks, "selected_level": level})


@login_required
def risk_form(request, pk=None):
    risk = get_object_or_404(Risk, pk=pk) if pk else None
    form = RiskForm(request.POST or None, instance=risk)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("risk_register:list")
    return render(request, "risk_register/risk_form.html", {"active_page": "risk_register", "form": form, "risk": risk})


@login_required
def risk_delete(request, pk):
    get_object_or_404(Risk, pk=pk).delete()
    return redirect("risk_register:list")


@login_required
def export_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = "attachment; filename=risk_register.csv"
    writer = csv.writer(response)
    for row in export_rows(Risk.objects.select_related("asset", "threat").all()):
        writer.writerow(row)
    return response


@login_required
def import_csv(request):
    result = None
    if request.method == "POST":
        form = RiskImportForm(request.POST, request.FILES)
        if form.is_valid():
            text = io.TextIOWrapper(form.cleaned_data["csv_file"].file, encoding="utf-8")
            created, errors = import_rows(csv.DictReader(text))
            result = {"created": created, "errors": errors}
    else:
        form = RiskImportForm()
    return render(request, "risk_register/risk_import.html", {"active_page": "risk_register", "form": form, "result": result})
```

- [ ] **Step 6: `risk_register/urls.py`**

```python
from django.urls import path
from . import views

app_name = "risk_register"
urlpatterns = [
    path("", views.risk_list, name="list"),
    path("new/", views.risk_form, name="create"),
    path("<int:pk>/edit/", views.risk_form, name="edit"),
    path("<int:pk>/delete/", views.risk_delete, name="delete"),
    path("export.csv", views.export_csv, name="export_csv"),
    path("import/", views.import_csv, name="import_csv"),
]
```

- [ ] **Step 7: Templates**

```html
<!-- risk_register/templates/risk_register/risk_list.html -->
{% extends "base.html" %}
{% block title %}Risk Register - Nexora GRC{% endblock %}
{% block page_title %}Risk Register{% endblock %}
{% block content %}
<div class="flex justify-between items-center mb-stack-md">
  <p class="text-on-surface-variant">Manage and monitor risk profiles and treatment plans.</p>
  <div class="flex gap-2">
    <a href="{% url 'risk_register:import_csv' %}" class="border border-outline-variant px-4 py-2 rounded-lg font-headline-sm">Import CSV</a>
    <a href="{% url 'risk_register:export_csv' %}" class="border border-outline-variant px-4 py-2 rounded-lg font-headline-sm">Export CSV</a>
    <a href="{% url 'risk_register:create' %}" class="bg-primary text-on-primary px-4 py-2 rounded-lg font-headline-sm">+ Add Risk</a>
  </div>
</div>
<div class="bg-surface-container-lowest border border-outline-variant rounded-lg shadow-sm overflow-x-auto">
  <table class="w-full text-body-md">
    <thead class="bg-surface-container-low text-label-md font-label-md uppercase text-on-surface-variant">
      <tr>
        <th class="text-left p-3">Asset</th><th class="text-left p-3">Threat</th><th class="text-left p-3">Likelihood</th>
        <th class="text-left p-3">Impact</th><th class="text-left p-3">Score</th><th class="text-left p-3">Level</th>
        <th class="text-left p-3">Treatment</th><th class="p-3"></th>
      </tr>
    </thead>
    <tbody>
      {% for risk in risks %}
      <tr class="border-t border-outline-variant hover:bg-surface-container-low">
        <td class="p-3">{{ risk.asset.name }}</td>
        <td class="p-3">{{ risk.threat.description }}</td>
        <td class="p-3">{{ risk.get_likelihood_display }}</td>
        <td class="p-3">{{ risk.get_impact_display }}</td>
        <td class="p-3 font-label-md">{{ risk.risk_score }}</td>
        <td class="p-3">
          <span class="px-2 py-1 rounded-full text-label-md font-label-md
            {% if risk.risk_level == 'Critical' %}bg-error-container text-on-error-container
            {% elif risk.risk_level == 'High' %}bg-tertiary-container/20 text-tertiary
            {% elif risk.risk_level == 'Medium' %}bg-secondary-container/30 text-secondary
            {% else %}bg-surface-container-high text-outline{% endif %}">{{ risk.risk_level }}</span>
        </td>
        <td class="p-3">{{ risk.treatment }}</td>
        <td class="p-3 text-right"><a href="{% url 'risk_register:edit' risk.pk %}" class="text-primary">Edit</a></td>
      </tr>
      {% empty %}
      <tr><td colspan="8" class="p-6 text-center text-on-surface-variant">No risks yet. <a href="{% url 'risk_register:create' %}" class="text-primary">Add your first risk</a>.</td></tr>
      {% endfor %}
    </tbody>
  </table>
</div>
{% endblock %}
```

```html
<!-- risk_register/templates/risk_register/risk_form.html -->
{% extends "base.html" %}
{% block title %}Risk - Nexora GRC{% endblock %}
{% block page_title %}{% if risk %}Edit Risk{% else %}Add Risk{% endif %}{% endblock %}
{% block content %}
<p class="mb-4 text-body-sm text-on-surface-variant">
  Need a new asset or threat first? <a class="text-primary" href="{% url 'core:asset_create' %}">Add an asset</a> ·
  <a class="text-primary" href="{% url 'core:threat_create' %}">Add a threat</a>
</p>
<form method="post" class="bg-surface-container-lowest border border-outline-variant rounded-lg shadow-sm p-6 max-w-lg flex flex-col gap-4">
  {% csrf_token %}
  {% for field in form %}
  <div>
    <label class="block text-body-sm font-bold mb-1">{{ field.label }}</label>
    {{ field }}
    {% if field.errors %}<p class="text-error text-body-sm">{{ field.errors.0 }}</p>{% endif %}
  </div>
  {% endfor %}
  <button type="submit" class="bg-primary text-on-primary py-2 px-4 rounded-lg font-headline-sm w-fit">Save</button>
</form>
{% endblock %}
```

```html
<!-- risk_register/templates/risk_register/risk_import.html -->
{% extends "base.html" %}
{% block title %}Import Risks - Nexora GRC{% endblock %}
{% block page_title %}Import Risks{% endblock %}
{% block content %}
<p class="text-body-sm text-on-surface-variant mb-4">CSV columns: asset_name, threat_description, likelihood (1-5), impact (1-5), treatment (Accept/Mitigate/Transfer/Avoid).</p>
<form method="post" enctype="multipart/form-data" class="bg-surface-container-lowest border border-outline-variant rounded-lg shadow-sm p-6 max-w-lg flex flex-col gap-4">
  {% csrf_token %}
  {{ form.csv_file }}
  <button type="submit" class="bg-primary text-on-primary py-2 px-4 rounded-lg font-headline-sm w-fit">Import</button>
</form>
{% if result %}
<div class="mt-4">
  <p class="text-body-md">Created {{ result.created }} risk(s).</p>
  {% if result.errors %}
  <ul class="text-error text-body-sm mt-2">{% for error in result.errors %}<li>{{ error }}</li>{% endfor %}</ul>
  {% endif %}
</div>
{% endif %}
{% endblock %}
```

- [ ] **Step 8: Run tests to verify they pass**

Run: `.venv/Scripts/python manage.py test risk_register`
Expected: PASS

- [ ] **Step 9: Commit**

```bash
git add risk_register
git commit -m "Add risk register CRUD views, templates, and CSV import/export"
```

---

### Task 7: `soa_generator` — ControlApplicability model, toggle view

**Files:**
- Create: `soa_generator/__init__.py`, `soa_generator/apps.py`, `soa_generator/models.py`, `soa_generator/admin.py`, `soa_generator/forms.py`, `soa_generator/urls.py`, `soa_generator/views.py`
- Create: `soa_generator/templates/soa_generator/soa_list.html`
- Test: `soa_generator/tests.py`

**Interfaces:**
- Produces: `soa_generator.models.ControlApplicability` (OneToOne→`core.Control`) and helper `soa_generator.views.get_or_create_applicability(control)` (used by Task 8's docx export and Task 13's dashboard aggregation).
- Produces: URL names `soa_generator:list`, `soa_generator:update_control`.

- [ ] **Step 1: Scaffold the app**

```bash
.venv/Scripts/python manage.py startapp soa_generator
```

- [ ] **Step 2: Write the failing test**

```python
# soa_generator/tests.py
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from core.models import Control
from .models import ControlApplicability


class SoaTests(TestCase):
    def setUp(self):
        User.objects.create_user("demo", password="pass12345")
        self.client.login(username="demo", password="pass12345")
        self.control = Control.objects.get(control_id="A.5.1")

    def test_list_shows_all_controls(self):
        response = self.client.get(reverse("soa_generator:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "A.5.1")
        self.assertContains(response, "0 / 93")

    def test_update_control_marks_applicable(self):
        response = self.client.post(reverse("soa_generator:update_control", args=[self.control.pk]), {
            "applicable": "on", "status": "In progress", "justification": "Core ISMS requirement.",
        })
        self.assertRedirects(response, reverse("soa_generator:list"))
        applicability = ControlApplicability.objects.get(control=self.control)
        self.assertTrue(applicability.applicable)
        self.assertEqual(applicability.status, "In progress")

    def test_progress_reflects_applicable_count(self):
        ControlApplicability.objects.create(control=self.control, applicable=True, status="Implemented")
        response = self.client.get(reverse("soa_generator:list"))
        self.assertContains(response, "1 / 93")
```

- [ ] **Step 3: Run test to verify it fails**

Run: `.venv/Scripts/python manage.py test soa_generator`
Expected: FAIL — app/model don't exist yet.

- [ ] **Step 4: `soa_generator/models.py`**

```python
from django.db import models
from core.models import Control

STATUS_CHOICES = [("Not started", "Not started"), ("In progress", "In progress"), ("Implemented", "Implemented")]


class ControlApplicability(models.Model):
    control = models.OneToOneField(Control, on_delete=models.CASCADE, related_name="applicability")
    applicable = models.BooleanField(default=False)
    justification = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Not started")

    def __str__(self):
        return f"{self.control_id} applicability"
```

- [ ] **Step 5: `soa_generator/admin.py`**

```python
from django.contrib import admin
from .models import ControlApplicability

admin.site.register(ControlApplicability)
```

- [ ] **Step 6: `soa_generator/forms.py`**

```python
from django import forms
from .models import ControlApplicability


class ControlApplicabilityForm(forms.ModelForm):
    class Meta:
        model = ControlApplicability
        fields = ["applicable", "status", "justification"]
```

- [ ] **Step 7: `soa_generator/views.py`**

```python
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from core.models import Control
from .forms import ControlApplicabilityForm
from .models import ControlApplicability


def get_or_create_applicability(control):
    applicability, _ = ControlApplicability.objects.get_or_create(control=control)
    return applicability


@login_required
def soa_list(request):
    controls = Control.objects.select_related("applicability").all()
    rows = [(control, get_or_create_applicability(control)) for control in controls]
    applicable_count = sum(1 for _, a in rows if a.applicable)
    return render(request, "soa_generator/soa_list.html", {
        "active_page": "soa_generator", "rows": rows, "applicable_count": applicable_count, "total": controls.count(),
    })


@login_required
def update_control(request, pk):
    control = get_object_or_404(Control, pk=pk)
    applicability = get_or_create_applicability(control)
    form = ControlApplicabilityForm(request.POST, instance=applicability)
    if form.is_valid():
        form.save()
    return redirect("soa_generator:list")
```

Note: `ControlApplicabilityForm`'s `applicable` field is a `BooleanField` — an unchecked HTML checkbox sends no value at all, so `form.is_valid()` still succeeds and `applicable` correctly saves as `False`.

- [ ] **Step 8: `soa_generator/urls.py`**

```python
from django.urls import path
from . import views

app_name = "soa_generator"
urlpatterns = [
    path("", views.soa_list, name="list"),
    path("<str:pk>/update/", views.update_control, name="update_control"),
]
```

- [ ] **Step 9: `soa_generator/templates/soa_generator/soa_list.html`**

```html
{% extends "base.html" %}
{% block title %}SOA Generator - Nexora GRC{% endblock %}
{% block page_title %}Statement of Applicability{% endblock %}
{% block content %}
<div class="flex justify-between items-center mb-stack-md">
  <p class="text-on-surface-variant">Review and manage ISO 27001 controls for your assessment.</p>
  <div class="flex items-center gap-4">
    <span class="text-body-sm">Progress <span class="font-bold text-primary">{{ applicable_count }} / {{ total }}</span></span>
    <a href="{% url 'soa_generator:export_docx' %}" class="bg-primary text-on-primary px-4 py-2 rounded-lg font-headline-sm">Generate SOA Document</a>
  </div>
</div>
<div class="bg-surface-container-lowest border border-outline-variant rounded-lg shadow-sm overflow-x-auto">
  <table class="w-full text-body-md">
    <thead class="bg-surface-container-low text-label-md font-label-md uppercase text-on-surface-variant">
      <tr><th class="text-left p-3">Control ID</th><th class="text-left p-3">Clause</th><th class="text-left p-3">Applicable</th><th class="text-left p-3">Status</th><th class="text-left p-3">Justification</th></tr>
    </thead>
    <tbody>
      {% for control, applicability in rows %}
      <tr class="border-t border-outline-variant hover:bg-surface-container-low align-top">
        <td class="p-3 font-label-md text-primary">{{ control.control_id }}</td>
        <td class="p-3">{{ control.clause }}</td>
        <form method="post" action="{% url 'soa_generator:update_control' control.pk %}">
          {% csrf_token %}
          <td class="p-3"><input type="checkbox" name="applicable" {% if applicability.applicable %}checked{% endif %}></td>
          <td class="p-3">
            <select name="status" class="border border-outline-variant rounded p-1">
              {% for value, label in applicability.STATUS_CHOICES %}
              <option value="{{ value }}" {% if applicability.status == value %}selected{% endif %}>{{ label }}</option>
              {% endfor %}
            </select>
          </td>
          <td class="p-3 flex gap-2">
            <input type="text" name="justification" value="{{ applicability.justification }}" class="border border-outline-variant rounded p-1 flex-1">
            <button type="submit" class="text-primary text-body-sm">Save</button>
          </td>
        </form>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</div>
{% endblock %}
```

`ControlApplicabilityForm` doesn't expose `STATUS_CHOICES` on the instance by default — add `STATUS_CHOICES = STATUS_CHOICES` as a class attribute on the `ControlApplicability` model (next to the module-level constant) so `applicability.STATUS_CHOICES` works in the template:

```python
# soa_generator/models.py — amend the class body
class ControlApplicability(models.Model):
    STATUS_CHOICES = STATUS_CHOICES
    control = models.OneToOneField(Control, on_delete=models.CASCADE, related_name="applicability")
    ...
```

- [ ] **Step 10: Generate and run migration**

Run: `.venv/Scripts/python manage.py makemigrations soa_generator && .venv/Scripts/python manage.py migrate`

- [ ] **Step 11: Wire URLs**

`grc_suite/urls.py` already includes `path("soa/", include("soa_generator.urls"))` from Task 1. The template references `soa_generator:export_docx`, which is added in Task 8 — until then this page will raise `NoReverseMatch`, so do Task 8 immediately after this one before manually verifying in a browser (the automated tests below don't touch that link).

- [ ] **Step 12: Run tests to verify they pass**

Run: `.venv/Scripts/python manage.py test soa_generator`
Expected: PASS

- [ ] **Step 13: Commit**

```bash
git add soa_generator
git commit -m "Add SOA generator app with ControlApplicability toggle view"
```

---

### Task 8: `soa_generator` — DOCX export

**Files:**
- Modify: `soa_generator/views.py`, `soa_generator/urls.py`
- Create: `soa_generator/docx_export.py`
- Test: `soa_generator/tests.py` (extend)

**Interfaces:**
- Produces: `soa_generator.docx_export.build_soa_document(rows) -> docx.Document` where `rows` is `[(Control, ControlApplicability), ...]`. Produces URL name `soa_generator:export_docx`.

- [ ] **Step 1: Write the failing test**

```python
# soa_generator/tests.py (append)
import io
from docx import Document


class SoaExportTests(TestCase):
    def setUp(self):
        User.objects.create_user("demo", password="pass12345")
        self.client.login(username="demo", password="pass12345")
        control = Control.objects.get(control_id="A.5.1")
        ControlApplicability.objects.create(control=control, applicable=True, status="Implemented", justification="Core requirement.")

    def test_export_returns_valid_docx_with_control_row(self):
        response = self.client.get(reverse("soa_generator:export_docx"))
        self.assertEqual(response["Content-Type"], "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        document = Document(io.BytesIO(response.content))
        table_text = "\n".join(cell.text for table in document.tables for row in table.rows for cell in row.cells)
        self.assertIn("A.5.1", table_text)
        self.assertIn("Implemented", table_text)
```

Add `from core.models import Control` to the top of `soa_generator/tests.py` if not already imported.

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/Scripts/python manage.py test soa_generator.SoaExportTests`
Expected: FAIL — `NoReverseMatch`.

- [ ] **Step 3: `soa_generator/docx_export.py`**

```python
from datetime import datetime
from docx import Document


def build_soa_document(rows):
    document = Document()
    document.add_heading("Statement of Applicability", level=1)
    document.add_paragraph(f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    table = document.add_table(rows=1, cols=5)
    table.style = "Light Grid Accent 1"
    header = table.rows[0].cells
    for i, title in enumerate(["Control ID", "Clause", "Applicable", "Status", "Justification"]):
        header[i].text = title
    for control, applicability in rows:
        cells = table.add_row().cells
        cells[0].text = control.control_id
        cells[1].text = control.clause
        cells[2].text = "Yes" if applicability.applicable else "No"
        cells[3].text = applicability.status
        cells[4].text = applicability.justification
    return document
```

- [ ] **Step 4: Add the view**

```python
# soa_generator/views.py (append)
import io
from django.http import HttpResponse
from .docx_export import build_soa_document


@login_required
def export_docx(request):
    controls = Control.objects.select_related("applicability").all()
    rows = [(control, get_or_create_applicability(control)) for control in controls]
    document = build_soa_document(rows)
    buffer = io.BytesIO()
    document.save(buffer)
    response = HttpResponse(buffer.getvalue(), content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    response["Content-Disposition"] = "attachment; filename=statement_of_applicability.docx"
    return response
```

- [ ] **Step 5: Add the URL**

```python
# soa_generator/urls.py — add before the closing bracket
    path("export.docx", views.export_docx, name="export_docx"),
```

- [ ] **Step 6: Run tests to verify they pass**

Run: `.venv/Scripts/python manage.py test soa_generator`
Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add soa_generator
git commit -m "Add SOA docx export"
```

---

### Task 9: `evidence_tracker` — Evidence model with overdue logic

**Files:**
- Create: `evidence_tracker/__init__.py`, `evidence_tracker/apps.py`, `evidence_tracker/models.py`, `evidence_tracker/admin.py`
- Test: `evidence_tracker/tests.py`

**Interfaces:**
- Produces: `evidence_tracker.models.Evidence` with `.display_status` property (`Pending`/`Collected`/`Reviewed`/`Overdue`) — consumed by Task 10 views/templates and Task 13 dashboard.

- [ ] **Step 1: Scaffold the app**

```bash
.venv/Scripts/python manage.py startapp evidence_tracker
```

- [ ] **Step 2: Write the failing test**

```python
# evidence_tracker/tests.py
import datetime
from django.test import TestCase
from core.models import Control
from .models import Evidence


class EvidenceStatusTests(TestCase):
    def setUp(self):
        self.control = Control.objects.get(control_id="A.5.1")

    def _evidence(self, due_delta_days, status="Pending"):
        return Evidence.objects.create(
            control=self.control, description="Test evidence", due_date=datetime.date.today() + datetime.timedelta(days=due_delta_days), status=status,
        )

    def test_future_due_date_is_pending(self):
        self.assertEqual(self._evidence(5).display_status, "Pending")

    def test_past_due_date_is_overdue(self):
        self.assertEqual(self._evidence(-1).display_status, "Overdue")

    def test_collected_past_due_date_is_not_overdue(self):
        self.assertEqual(self._evidence(-1, status="Collected").display_status, "Collected")

    def test_reviewed_past_due_date_is_not_overdue(self):
        self.assertEqual(self._evidence(-1, status="Reviewed").display_status, "Reviewed")
```

- [ ] **Step 3: Run test to verify it fails**

Run: `.venv/Scripts/python manage.py test evidence_tracker`
Expected: FAIL — app doesn't exist yet.

- [ ] **Step 4: `evidence_tracker/models.py`**

```python
from django.db import models
from django.utils import timezone
from core.models import Control

STATUS_CHOICES = [("Pending", "Pending"), ("Collected", "Collected"), ("Reviewed", "Reviewed")]


class Evidence(models.Model):
    control = models.ForeignKey(Control, on_delete=models.CASCADE, related_name="evidence_items")
    description = models.CharField(max_length=255)
    owner = models.CharField(max_length=100, blank=True)
    due_date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="Pending")
    file_ref = models.FileField(upload_to="evidence/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["due_date"]

    @property
    def display_status(self):
        if self.status in ("Collected", "Reviewed"):
            return self.status
        if self.due_date < timezone.localdate():
            return "Overdue"
        return self.status

    def __str__(self):
        return f"{self.control_id}: {self.description}"
```

- [ ] **Step 5: `evidence_tracker/admin.py`**

```python
from django.contrib import admin
from .models import Evidence


@admin.register(Evidence)
class EvidenceAdmin(admin.ModelAdmin):
    list_display = ("control", "description", "owner", "due_date", "status")
    list_filter = ("status",)
```

- [ ] **Step 6: Generate and run migration**

Run: `.venv/Scripts/python manage.py makemigrations evidence_tracker && .venv/Scripts/python manage.py migrate`

- [ ] **Step 7: Run tests to verify they pass**

Run: `.venv/Scripts/python manage.py test evidence_tracker`
Expected: PASS

- [ ] **Step 8: Commit**

```bash
git add evidence_tracker
git commit -m "Add evidence_tracker app with Evidence model and overdue logic"
```

---

### Task 10: `evidence_tracker` — views, templates, CSV export

**Files:**
- Create: `evidence_tracker/forms.py`, `evidence_tracker/urls.py`, `evidence_tracker/views.py`
- Create: `evidence_tracker/templates/evidence_tracker/evidence_list.html`, `evidence_tracker/templates/evidence_tracker/evidence_form.html`
- Test: `evidence_tracker/tests.py` (extend)

**Interfaces:**
- Produces: URL names `evidence_tracker:list`, `evidence_tracker:create`, `evidence_tracker:edit`, `evidence_tracker:delete`, `evidence_tracker:export_csv`. Produces `evidence_tracker.views.audit_readiness_percent() -> int` — consumed by Task 13 dashboard.

- [ ] **Step 1: Write the failing tests**

```python
# evidence_tracker/tests.py (append)
from django.contrib.auth.models import User
from django.urls import reverse
from soa_generator.models import ControlApplicability
from .views import audit_readiness_percent


class EvidenceViewTests(TestCase):
    def setUp(self):
        User.objects.create_user("demo", password="pass12345")
        self.client.login(username="demo", password="pass12345")

    def test_list_shows_empty_state(self):
        response = self.client.get(reverse("evidence_tracker:list"))
        self.assertContains(response, "No evidence")

    def test_create_evidence(self):
        response = self.client.post(reverse("evidence_tracker:create"), {
            "control": self.control.pk, "description": "MFA config screenshot", "owner": "IT",
            "due_date": "2026-12-01", "status": "Pending",
        })
        self.assertRedirects(response, reverse("evidence_tracker:list"))
        self.assertEqual(Evidence.objects.count(), 1)

    def test_export_csv(self):
        Evidence.objects.create(control=self.control, description="Backup logs", due_date="2026-01-01", status="Collected")
        response = self.client.get(reverse("evidence_tracker:export_csv"))
        self.assertEqual(response["Content-Type"], "text/csv")
        self.assertIn(b"Backup logs", response.content)


class AuditReadinessTests(TestCase):
    def test_zero_applicable_controls_is_zero_percent(self):
        self.assertEqual(audit_readiness_percent(), 0)

    def test_percent_is_collected_or_reviewed_over_applicable(self):
        control_a = Control.objects.get(control_id="A.5.1")
        control_b = Control.objects.get(control_id="A.5.2")
        ControlApplicability.objects.create(control=control_a, applicable=True)
        ControlApplicability.objects.create(control=control_b, applicable=True)
        Evidence.objects.create(control=control_a, description="Evidence A", due_date="2026-01-01", status="Collected")
        Evidence.objects.create(control=control_b, description="Evidence B", due_date="2026-01-01", status="Pending")
        self.assertEqual(audit_readiness_percent(), 50)
```

Add `self.control = Control.objects.get(control_id="A.5.1")` to `EvidenceViewTests.setUp`, and add `from core.models import Control` to the imports.

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/Scripts/python manage.py test evidence_tracker`
Expected: FAIL — `NoReverseMatch` / `ImportError`.

- [ ] **Step 3: `evidence_tracker/forms.py`**

```python
from django import forms
from .models import Evidence


class EvidenceForm(forms.ModelForm):
    class Meta:
        model = Evidence
        fields = ["control", "description", "owner", "due_date", "status", "file_ref"]
        widgets = {"due_date": forms.DateInput(attrs={"type": "date"})}
```

- [ ] **Step 4: `evidence_tracker/views.py`**

```python
import csv
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from soa_generator.models import ControlApplicability
from .forms import EvidenceForm
from .models import Evidence


def audit_readiness_percent():
    applicable_ids = ControlApplicability.objects.filter(applicable=True).values_list("control_id", flat=True)
    applicable_total = len(applicable_ids)
    if not applicable_total:
        return 0
    collected = Evidence.objects.filter(control_id__in=applicable_ids, status__in=["Collected", "Reviewed"]).values("control_id").distinct().count()
    return round(collected / applicable_total * 100)


@login_required
def evidence_list(request):
    items = list(Evidence.objects.select_related("control").all())
    return render(request, "evidence_tracker/evidence_list.html", {
        "active_page": "evidence_tracker", "items": items, "readiness": audit_readiness_percent(),
    })


@login_required
def evidence_form(request, pk=None):
    evidence = get_object_or_404(Evidence, pk=pk) if pk else None
    form = EvidenceForm(request.POST or None, request.FILES or None, instance=evidence)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("evidence_tracker:list")
    return render(request, "evidence_tracker/evidence_form.html", {"active_page": "evidence_tracker", "form": form, "evidence": evidence})


@login_required
def evidence_delete(request, pk):
    get_object_or_404(Evidence, pk=pk).delete()
    return redirect("evidence_tracker:list")


@login_required
def export_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = "attachment; filename=evidence.csv"
    writer = csv.writer(response)
    writer.writerow(["Control", "Description", "Owner", "Due Date", "Status"])
    for item in Evidence.objects.select_related("control").all():
        writer.writerow([item.control_id, item.description, item.owner, item.due_date, item.display_status])
    return response
```

- [ ] **Step 5: `evidence_tracker/urls.py`**

```python
from django.urls import path
from . import views

app_name = "evidence_tracker"
urlpatterns = [
    path("", views.evidence_list, name="list"),
    path("new/", views.evidence_form, name="create"),
    path("<int:pk>/edit/", views.evidence_form, name="edit"),
    path("<int:pk>/delete/", views.evidence_delete, name="delete"),
    path("export.csv", views.export_csv, name="export_csv"),
]
```

- [ ] **Step 6: Templates**

```html
<!-- evidence_tracker/templates/evidence_tracker/evidence_list.html -->
{% extends "base.html" %}
{% block title %}Evidence Tracker - Nexora GRC{% endblock %}
{% block page_title %}Evidence Tracker{% endblock %}
{% block content %}
<div class="bg-surface-container-lowest border border-outline-variant rounded-lg shadow-sm p-6 mb-stack-md">
  <div class="flex justify-between items-center mb-2">
    <h3 class="font-headline-md text-headline-md">Audit Readiness</h3>
    <span class="text-2xl font-bold text-primary">{{ readiness }}%</span>
  </div>
  <div class="w-full bg-surface-container-high rounded-full h-2">
    <div class="bg-primary h-2 rounded-full" style="width: {{ readiness }}%"></div>
  </div>
</div>
<div class="flex justify-between items-center mb-stack-md">
  <p class="text-on-surface-variant">Track evidence collection against applicable controls.</p>
  <div class="flex gap-2">
    <a href="{% url 'evidence_tracker:export_csv' %}" class="border border-outline-variant px-4 py-2 rounded-lg font-headline-sm">Export</a>
    <a href="{% url 'evidence_tracker:create' %}" class="bg-primary text-on-primary px-4 py-2 rounded-lg font-headline-sm">+ Add Evidence</a>
  </div>
</div>
<div class="bg-surface-container-lowest border border-outline-variant rounded-lg shadow-sm overflow-x-auto">
  <table class="w-full text-body-md">
    <thead class="bg-surface-container-low text-label-md font-label-md uppercase text-on-surface-variant">
      <tr><th class="text-left p-3">Control</th><th class="text-left p-3">Description</th><th class="text-left p-3">Owner</th><th class="text-left p-3">Due</th><th class="text-left p-3">Status</th><th class="p-3"></th></tr>
    </thead>
    <tbody>
      {% for item in items %}
      <tr class="border-t border-outline-variant hover:bg-surface-container-low {% if item.display_status == 'Overdue' %}border-l-4 border-l-error{% endif %}">
        <td class="p-3 font-label-md text-primary">{{ item.control_id }}</td>
        <td class="p-3">{{ item.description }}</td>
        <td class="p-3">{{ item.owner }}</td>
        <td class="p-3">{{ item.due_date }}</td>
        <td class="p-3">
          <span class="px-2 py-1 rounded-full text-label-md font-label-md
            {% if item.display_status == 'Overdue' %}bg-error-container text-on-error-container
            {% elif item.display_status == 'Collected' or item.display_status == 'Reviewed' %}bg-primary-container/20 text-primary
            {% else %}bg-surface-container-high text-outline{% endif %}">{{ item.display_status }}</span>
        </td>
        <td class="p-3 text-right"><a href="{% url 'evidence_tracker:edit' item.pk %}" class="text-primary">Edit</a></td>
      </tr>
      {% empty %}
      <tr><td colspan="6" class="p-6 text-center text-on-surface-variant">No evidence tracked yet. <a href="{% url 'evidence_tracker:create' %}" class="text-primary">Add the first item</a>.</td></tr>
      {% endfor %}
    </tbody>
  </table>
</div>
{% endblock %}
```

```html
<!-- evidence_tracker/templates/evidence_tracker/evidence_form.html -->
{% extends "base.html" %}
{% block title %}Evidence - Nexora GRC{% endblock %}
{% block page_title %}{% if evidence %}Edit Evidence{% else %}Add Evidence{% endif %}{% endblock %}
{% block content %}
<form method="post" enctype="multipart/form-data" class="bg-surface-container-lowest border border-outline-variant rounded-lg shadow-sm p-6 max-w-lg flex flex-col gap-4">
  {% csrf_token %}
  {% for field in form %}
  <div>
    <label class="block text-body-sm font-bold mb-1">{{ field.label }}</label>
    {{ field }}
    {% if field.errors %}<p class="text-error text-body-sm">{{ field.errors.0 }}</p>{% endif %}
  </div>
  {% endfor %}
  <button type="submit" class="bg-primary text-on-primary py-2 px-4 rounded-lg font-headline-sm w-fit">Save</button>
</form>
{% endblock %}
```

- [ ] **Step 7: Run tests to verify they pass**

Run: `.venv/Scripts/python manage.py test evidence_tracker`
Expected: PASS

- [ ] **Step 8: Commit**

```bash
git add evidence_tracker
git commit -m "Add evidence tracker CRUD views, templates, CSV export, and audit-readiness calc"
```

---

### Task 11: `policy_gap_analyzer` — models, text extraction, keyword matcher

**Files:**
- Create: `policy_gap_analyzer/__init__.py`, `policy_gap_analyzer/apps.py`, `policy_gap_analyzer/models.py`, `policy_gap_analyzer/admin.py`, `policy_gap_analyzer/extraction.py`, `policy_gap_analyzer/matcher.py`
- Test: `policy_gap_analyzer/tests.py`

**Interfaces:**
- Produces: `policy_gap_analyzer.extraction.extract_text(filename: str, data: bytes) -> str` (empty string on unreadable input, never raises — ported from the old project's `upload_checker.extract_text`).
- Produces: `policy_gap_analyzer.matcher.control_keyword(control) -> str` and `policy_gap_analyzer.matcher.match_status(control, raw_text) -> tuple[str, str]` (`("Covered"|"Partial"|"Missing", snippet)`).
- Produces: `policy_gap_analyzer.models.PolicyDocument`, `policy_gap_analyzer.models.PolicyGap` — consumed by Task 12 views and Task 13 dashboard.

- [ ] **Step 1: Scaffold the app**

```bash
.venv/Scripts/python manage.py startapp policy_gap_analyzer
```

- [ ] **Step 2: Write the failing tests**

```python
# policy_gap_analyzer/tests.py
from django.test import TestCase
from core.models import Control
from .extraction import extract_text
from .matcher import control_keyword, match_status


class ExtractionTests(TestCase):
    def test_txt_decodes_utf8(self):
        self.assertEqual(extract_text("policy.txt", "Access control policy".encode("utf-8")), "Access control policy")

    def test_unreadable_file_returns_empty_string(self):
        self.assertEqual(extract_text("broken.pdf", b"not a real pdf"), "")

    def test_unknown_extension_returns_empty_string(self):
        self.assertEqual(extract_text("notes.xyz", b"whatever"), "")


class MatcherTests(TestCase):
    def setUp(self):
        self.control = Control.objects.get(control_id="A.5.1")  # clause: "Policies for information security"

    def test_keyword_is_last_significant_word_of_clause(self):
        self.assertEqual(control_keyword(self.control), "security")

    def test_missing_when_keyword_absent(self):
        status, snippet = match_status(self.control, "This document is about payroll only.")
        self.assertEqual(status, "Missing")
        self.assertEqual(snippet, "")

    def test_partial_when_keyword_present_but_document_short(self):
        status, snippet = match_status(self.control, "Our information security approach is brief.")
        self.assertEqual(status, "Partial")
        self.assertIn("security", snippet)

    def test_covered_when_keyword_present_and_document_long(self):
        long_text = "Our information security policy. " + ("Detail. " * 60)
        status, snippet = match_status(self.control, long_text)
        self.assertEqual(status, "Covered")
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `.venv/Scripts/python manage.py test policy_gap_analyzer`
Expected: FAIL — app doesn't exist yet.

- [ ] **Step 4: `policy_gap_analyzer/extraction.py`**

```python
"""Extracts text from uploaded policy documents. Untrusted input: any failure degrades
to an empty string so the caller can skip the file, never take the page down."""

import io
import docx
from pypdf import PdfReader


def extract_text(filename, data):
    lower = filename.lower()
    try:
        if lower.endswith((".txt", ".md")):
            return data.decode("utf-8", errors="replace")
        if lower.endswith(".pdf"):
            reader = PdfReader(io.BytesIO(data))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        if lower.endswith(".docx"):
            document = docx.Document(io.BytesIO(data))
            return "\n".join(paragraph.text for paragraph in document.paragraphs)
    except Exception:
        return ""
    return ""
```

- [ ] **Step 5: `policy_gap_analyzer/matcher.py`**

```python
"""Keyword/length heuristic gap matcher — ported from the pre-Django project's
policy_checker.py pass/stub/fail logic. Not ML: a document that merely mentions a
control's keyword scores Partial unless it's long enough to look like a real policy."""

import re

STUB_THRESHOLD = 400
_STOPWORDS = {"of", "and", "the", "for", "to", "in", "on", "a", "an", "or", "with", "during", "other"}


def control_keyword(control):
    words = re.findall(r"[a-zA-Z]+", control.clause.lower())
    significant = [w for w in words if w not in _STOPWORDS]
    return significant[-1] if significant else control.clause.lower()


def match_status(control, raw_text):
    keyword = control_keyword(control)
    text_lower = raw_text.lower()
    idx = text_lower.find(keyword)
    if idx == -1:
        return "Missing", ""
    snippet = raw_text[max(0, idx - 80):idx + len(keyword) + 80].strip()
    status = "Covered" if len(raw_text) >= STUB_THRESHOLD else "Partial"
    return status, snippet
```

- [ ] **Step 6: `policy_gap_analyzer/models.py`**

```python
from django.db import models
from core.models import Control


class PolicyDocument(models.Model):
    name = models.CharField(max_length=255)
    uploaded_file = models.FileField(upload_to="policies/")
    raw_text = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class PolicyGap(models.Model):
    STATUS_CHOICES = [("Covered", "Covered"), ("Partial", "Partial"), ("Missing", "Missing")]

    control = models.ForeignKey(Control, on_delete=models.CASCADE, related_name="gaps")
    policy = models.ForeignKey(PolicyDocument, on_delete=models.CASCADE, related_name="gaps")
    match_status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    matched_snippet = models.TextField(blank=True)
    analyzed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["match_status", "control_id"]
```

- [ ] **Step 7: `policy_gap_analyzer/admin.py`**

```python
from django.contrib import admin
from .models import PolicyDocument, PolicyGap

admin.site.register(PolicyDocument)
admin.site.register(PolicyGap)
```

- [ ] **Step 8: Generate and run migration**

Run: `.venv/Scripts/python manage.py makemigrations policy_gap_analyzer && .venv/Scripts/python manage.py migrate`

- [ ] **Step 9: Run tests to verify they pass**

Run: `.venv/Scripts/python manage.py test policy_gap_analyzer`
Expected: PASS

- [ ] **Step 10: Commit**

```bash
git add policy_gap_analyzer
git commit -m "Add policy_gap_analyzer app: extraction + keyword-match logic ported from old project"
```

---

### Task 12: `policy_gap_analyzer` — upload, analyze, results views

**Files:**
- Create: `policy_gap_analyzer/forms.py`, `policy_gap_analyzer/urls.py`, `policy_gap_analyzer/views.py`
- Create: `policy_gap_analyzer/templates/policy_gap_analyzer/upload.html`, `policy_gap_analyzer/templates/policy_gap_analyzer/results.html`
- Test: `policy_gap_analyzer/tests.py` (extend)

**Interfaces:**
- Produces: URL names `policy_gap_analyzer:upload`, `policy_gap_analyzer:results` (query param `?policy=<id>`). Produces `policy_gap_analyzer.views.applicable_controls_queryset()` (falls back to all 93 controls if none marked applicable yet) — consumed by Task 13 dashboard's "open gaps" count.

- [ ] **Step 1: Write the failing test**

```python
# policy_gap_analyzer/tests.py (append)
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from .models import PolicyDocument, PolicyGap


class UploadAndAnalyzeTests(TestCase):
    def setUp(self):
        User.objects.create_user("demo", password="pass12345")
        self.client.login(username="demo", password="pass12345")

    def test_upload_extracts_text_and_redirects_to_results(self):
        long_text = "Our information security policy. Access control rules apply. " + ("Detail. " * 60)
        upload = SimpleUploadedFile("policy.txt", long_text.encode("utf-8"), content_type="text/plain")
        response = self.client.post(reverse("policy_gap_analyzer:upload"), {"name": "Security Policy", "uploaded_file": upload})
        document = PolicyDocument.objects.get(name="Security Policy")
        self.assertRedirects(response, reverse("policy_gap_analyzer:results") + f"?policy={document.pk}")
        self.assertIn("information security policy", document.raw_text)

    def test_results_page_shows_gap_counts(self):
        document = PolicyDocument.objects.create(name="Security Policy", uploaded_file=SimpleUploadedFile("p.txt", b"irrelevant text"), raw_text="irrelevant text about nothing")
        response = self.client.get(reverse("policy_gap_analyzer:results") + f"?policy={document.pk}")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(PolicyGap.objects.filter(policy=document).exists())
        self.assertContains(response, "Missing")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/Scripts/python manage.py test policy_gap_analyzer.UploadAndAnalyzeTests`
Expected: FAIL — `NoReverseMatch`.

- [ ] **Step 3: `policy_gap_analyzer/forms.py`**

```python
from django import forms
from .models import PolicyDocument


class PolicyDocumentForm(forms.ModelForm):
    class Meta:
        model = PolicyDocument
        fields = ["name", "uploaded_file"]
```

- [ ] **Step 4: `policy_gap_analyzer/views.py`**

```python
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from core.models import Control
from soa_generator.models import ControlApplicability
from .extraction import extract_text
from .forms import PolicyDocumentForm
from .matcher import match_status
from .models import PolicyDocument, PolicyGap


def applicable_controls_queryset():
    applicable_ids = ControlApplicability.objects.filter(applicable=True).values_list("control_id", flat=True)
    if not applicable_ids:
        return Control.objects.all()
    return Control.objects.filter(control_id__in=applicable_ids)


@login_required
def upload(request):
    if request.method == "POST":
        form = PolicyDocumentForm(request.POST, request.FILES)
        if form.is_valid():
            document = form.save(commit=False)
            uploaded = request.FILES["uploaded_file"]
            document.raw_text = extract_text(uploaded.name, uploaded.read())
            uploaded.seek(0)
            document.save()
            return redirect(f"/policy-gaps/results/?policy={document.pk}")
    else:
        form = PolicyDocumentForm()
    return render(request, "policy_gap_analyzer/upload.html", {"active_page": "policy_gap_analyzer", "form": form, "documents": PolicyDocument.objects.all()})


@login_required
def results(request):
    document = get_object_or_404(PolicyDocument, pk=request.GET.get("policy"))
    PolicyGap.objects.filter(policy=document).delete()
    gaps = []
    for control in applicable_controls_queryset():
        status, snippet = match_status(control, document.raw_text)
        gaps.append(PolicyGap.objects.create(control=control, policy=document, match_status=status, matched_snippet=snippet))
    counts = {status: sum(1 for g in gaps if g.match_status == status) for status in ["Missing", "Partial", "Covered"]}
    return render(request, "policy_gap_analyzer/results.html", {
        "active_page": "policy_gap_analyzer", "document": document, "gaps": gaps, "counts": counts,
    })
```

- [ ] **Step 5: `policy_gap_analyzer/urls.py`**

```python
from django.urls import path
from . import views

app_name = "policy_gap_analyzer"
urlpatterns = [
    path("", views.upload, name="upload"),
    path("results/", views.results, name="results"),
]
```

- [ ] **Step 6: Templates**

```html
<!-- policy_gap_analyzer/templates/policy_gap_analyzer/upload.html -->
{% extends "base.html" %}
{% block title %}Policy Gap Analyzer - Nexora GRC{% endblock %}
{% block page_title %}Policy Gap Analyzer{% endblock %}
{% block content %}
<p class="text-on-surface-variant mb-stack-md">Upload a policy document (PDF, DOCX, or TXT) to compare it against your applicable controls.</p>
<form method="post" enctype="multipart/form-data" class="bg-surface-container-lowest border border-dashed border-outline-variant rounded-lg p-8 flex flex-col gap-4 max-w-lg">
  {% csrf_token %}
  {% for field in form %}
  <div>
    <label class="block text-body-sm font-bold mb-1">{{ field.label }}</label>
    {{ field }}
    {% if field.errors %}<p class="text-error text-body-sm">{{ field.errors.0 }}</p>{% endif %}
  </div>
  {% endfor %}
  <button type="submit" class="bg-primary text-on-primary py-2 px-4 rounded-lg font-headline-sm w-fit">Upload &amp; Analyze</button>
</form>
{% if documents %}
<div class="mt-stack-lg">
  <h3 class="font-headline-md text-headline-md mb-2">Previous uploads</h3>
  <ul class="flex flex-col gap-2">
    {% for document in documents %}
    <li><a class="text-primary" href="{% url 'policy_gap_analyzer:results' %}?policy={{ document.pk }}">{{ document.name }}</a> — {{ document.uploaded_at|date:"Y-m-d H:i" }}</li>
    {% endfor %}
  </ul>
</div>
{% endif %}
{% endblock %}
```

```html
<!-- policy_gap_analyzer/templates/policy_gap_analyzer/results.html -->
{% extends "base.html" %}
{% block title %}Gap Analysis Results - Nexora GRC{% endblock %}
{% block page_title %}Gap Analysis Results{% endblock %}
{% block content %}
<h3 class="font-headline-md text-headline-md mb-4">{{ document.name }}</h3>
<div class="grid grid-cols-3 gap-stack-md mb-stack-lg">
  <div class="bg-surface-container-lowest border-l-4 border-error border border-outline-variant rounded-lg p-4"><p class="text-label-md uppercase text-on-surface-variant">Missing</p><p class="text-3xl font-bold">{{ counts.Missing }}</p></div>
  <div class="bg-surface-container-lowest border-l-4 border-tertiary border border-outline-variant rounded-lg p-4"><p class="text-label-md uppercase text-on-surface-variant">Partial</p><p class="text-3xl font-bold">{{ counts.Partial }}</p></div>
  <div class="bg-surface-container-lowest border-l-4 border-primary border border-outline-variant rounded-lg p-4"><p class="text-label-md uppercase text-on-surface-variant">Covered</p><p class="text-3xl font-bold">{{ counts.Covered }}</p></div>
</div>
<div class="bg-surface-container-lowest border border-outline-variant rounded-lg shadow-sm overflow-x-auto">
  <table class="w-full text-body-md">
    <thead class="bg-surface-container-low text-label-md font-label-md uppercase text-on-surface-variant">
      <tr><th class="text-left p-3">Control ID</th><th class="text-left p-3">Clause</th><th class="text-left p-3">Status</th><th class="text-left p-3">Matched snippet</th></tr>
    </thead>
    <tbody>
      {% for gap in gaps %}
      <tr class="border-t border-outline-variant hover:bg-surface-container-low">
        <td class="p-3 font-label-md text-primary">{{ gap.control_id }}</td>
        <td class="p-3">{{ gap.control.clause }}</td>
        <td class="p-3">
          <span class="px-2 py-1 rounded-full text-label-md font-label-md
            {% if gap.match_status == 'Missing' %}bg-error-container text-on-error-container
            {% elif gap.match_status == 'Partial' %}bg-tertiary-container/20 text-tertiary
            {% else %}bg-primary-container/20 text-primary{% endif %}">{{ gap.match_status }}</span>
        </td>
        <td class="p-3 text-body-sm text-on-surface-variant">{{ gap.matched_snippet|default:"—" }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</div>
{% endblock %}
```

- [ ] **Step 7: Run tests to verify they pass**

Run: `.venv/Scripts/python manage.py test policy_gap_analyzer`
Expected: PASS

- [ ] **Step 8: Commit**

```bash
git add policy_gap_analyzer
git commit -m "Add policy gap analyzer upload/analyze/results views and templates"
```

---

### Task 13: `dashboard` — real aggregation

**Files:**
- Modify: `dashboard/views.py`, `dashboard/templates/dashboard/index.html`
- Test: `dashboard/tests.py` (extend)

**Interfaces:**
- Consumes: `Risk.risk_level` (Task 5), `soa_generator.get_or_create_applicability`/`ControlApplicability` (Task 7), `evidence_tracker.views.audit_readiness_percent` (Task 10), `policy_gap_analyzer.models.PolicyGap` (Task 11).

- [ ] **Step 1: Write the failing test**

```python
# dashboard/tests.py (append)
from core.models import Asset, Control, Threat
from risk_register.models import Risk
from soa_generator.models import ControlApplicability
from evidence_tracker.models import Evidence
from policy_gap_analyzer.models import PolicyDocument, PolicyGap


class DashboardAggregationTests(TestCase):
    def setUp(self):
        User.objects.create_user("demo", password="pass12345")
        self.client.login(username="demo", password="pass12345")
        asset = Asset.objects.create(name="Customer DB", criticality="High")
        threat = Threat.objects.create(description="SQL Injection")
        Risk.objects.create(asset=asset, threat=threat, likelihood=4, impact=5)  # Critical, score 20
        Risk.objects.create(asset=asset, threat=threat, likelihood=1, impact=2)  # Low, score 2
        control = Control.objects.get(control_id="A.5.1")
        ControlApplicability.objects.create(control=control, applicable=True, status="Implemented")
        Evidence.objects.create(control=control, description="Evidence", due_date="2026-01-01", status="Collected")
        document = PolicyDocument.objects.create(name="Doc", raw_text="irrelevant")
        PolicyGap.objects.create(control=control, policy=document, match_status="Missing")

    def test_dashboard_shows_real_counts(self):
        response = self.client.get(reverse("dashboard:index"))
        self.assertContains(response, "2")     # total risks
        self.assertContains(response, "100%")  # audit readiness (1/1 applicable collected)
        self.assertContains(response, "1")     # open gaps (Missing)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/Scripts/python manage.py test dashboard.DashboardAggregationTests`
Expected: FAIL — placeholder template doesn't render these numbers.

- [ ] **Step 3: `dashboard/views.py`**

```python
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from core.models import Control
from risk_register.models import Risk
from soa_generator.models import ControlApplicability
from evidence_tracker.models import Evidence
from evidence_tracker.views import audit_readiness_percent
from policy_gap_analyzer.models import PolicyGap


@login_required
def index(request):
    risks = list(Risk.objects.all())
    severity_counts = {level: sum(1 for r in risks if r.risk_level == level) for level in ["Critical", "High", "Medium", "Low"]}

    applicable = ControlApplicability.objects.filter(applicable=True)
    applicable_total = applicable.count()
    implemented = applicable.filter(status="Implemented").count()
    soa_completion = round(implemented / applicable_total * 100) if applicable_total else 0

    open_gaps = PolicyGap.objects.filter(match_status__in=["Missing", "Partial"]).count()

    needs_attention = []
    for evidence in Evidence.objects.select_related("control").all():
        if evidence.display_status == "Overdue":
            needs_attention.append(f"Overdue evidence: {evidence.description} ({evidence.control_id})")
    for risk in risks:
        if risk.risk_level in ("Critical", "High"):
            needs_attention.append(f"{risk.risk_level} risk: {risk.threat} on {risk.asset}")
    needs_attention = needs_attention[:5]

    return render(request, "dashboard/index.html", {
        "active_page": "dashboard",
        "total_risks": len(risks),
        "severity_counts": severity_counts,
        "soa_completion": soa_completion,
        "audit_readiness": audit_readiness_percent(),
        "open_gaps": open_gaps,
        "needs_attention": needs_attention,
        "has_data": bool(risks or applicable_total or Evidence.objects.exists()),
    })
```

- [ ] **Step 4: `dashboard/templates/dashboard/index.html`**

```html
{% extends "base.html" %}
{% block title %}Dashboard - Nexora GRC{% endblock %}
{% block page_title %}Dashboard{% endblock %}
{% block content %}
{% if not has_data %}
<div class="bg-surface-container-lowest border border-outline-variant rounded-lg p-8 text-center mb-stack-lg">
  <p class="text-headline-sm font-bold mb-2">No data yet</p>
  <p class="text-on-surface-variant mb-4">Add an <a class="text-primary" href="{% url 'core:asset_create' %}">asset</a>, a <a class="text-primary" href="{% url 'risk_register:create' %}">risk</a>, mark controls applicable in the <a class="text-primary" href="{% url 'soa_generator:list' %}">SOA Generator</a>, or upload a policy in the <a class="text-primary" href="{% url 'policy_gap_analyzer:upload' %}">Gap Analyzer</a> to see real numbers here.</p>
</div>
{% endif %}
<div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-stack-md mb-stack-lg">
  <div class="bg-surface-container-lowest border border-outline-variant rounded-lg p-4 shadow-sm">
    <h3 class="font-headline-sm text-headline-sm mb-4">Total Risks</h3>
    <div class="text-3xl font-bold mb-2">{{ total_risks }}</div>
    <div class="flex gap-2 text-body-sm">
      <span class="text-error font-medium">{{ severity_counts.Critical }} Crit</span>
      <span class="text-tertiary font-medium">{{ severity_counts.High }} High</span>
      <span class="text-secondary font-medium">{{ severity_counts.Medium }} Med</span>
      <span class="text-outline font-medium">{{ severity_counts.Low }} Low</span>
    </div>
  </div>
  <div class="bg-surface-container-lowest border border-outline-variant rounded-lg p-4 shadow-sm">
    <h3 class="font-headline-sm text-headline-sm mb-4">SOA Completion</h3>
    <div class="text-3xl font-bold">{{ soa_completion }}%</div>
  </div>
  <div class="bg-surface-container-lowest border border-outline-variant rounded-lg p-4 shadow-sm">
    <h3 class="font-headline-sm text-headline-sm mb-4">Audit Readiness</h3>
    <div class="text-3xl font-bold">{{ audit_readiness }}%</div>
  </div>
  <div class="bg-surface-container-lowest border border-outline-variant rounded-lg p-4 shadow-sm">
    <h3 class="font-headline-sm text-headline-sm mb-4">Open Policy Gaps</h3>
    <div class="text-3xl font-bold">{{ open_gaps }}</div>
  </div>
</div>
<div class="bg-surface-container-lowest border border-outline-variant rounded-lg p-6 shadow-sm">
  <h3 class="font-headline-md text-headline-md mb-4">Needs Attention</h3>
  {% if needs_attention %}
  <ul class="flex flex-col gap-3">
    {% for item in needs_attention %}<li class="text-body-md border-b border-outline-variant pb-2">{{ item }}</li>{% endfor %}
  </ul>
  {% else %}
  <p class="text-on-surface-variant">Nothing needs attention right now.</p>
  {% endif %}
</div>
{% endblock %}
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `.venv/Scripts/python manage.py test`
Expected: All PASS across every app.

- [ ] **Step 6: Commit**

```bash
git add dashboard
git commit -m "Wire dashboard to real cross-module aggregation"
```

---

### Task 14: `seed_example_data` management command

**Files:**
- Create: `core/management/__init__.py`, `core/management/commands/__init__.py`, `core/management/commands/seed_example_data.py`
- Test: `core/tests.py` (extend)

**Interfaces:**
- Produces: `python manage.py seed_example_data` — optional, never invoked by app code or other tests.

- [ ] **Step 1: Write the failing test**

```python
# core/tests.py (append)
from django.core.management import call_command
from risk_register.models import Risk


class SeedExampleDataTests(TestCase):
    def test_command_creates_example_records(self):
        call_command("seed_example_data")
        self.assertGreater(Asset.objects.count(), 0)
        self.assertGreater(Risk.objects.count(), 0)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/Scripts/python manage.py test core.SeedExampleDataTests`
Expected: FAIL — command doesn't exist.

- [ ] **Step 3: `core/management/commands/seed_example_data.py`**

```python
import datetime
from django.core.management.base import BaseCommand
from core.models import Asset, Control, Threat
from risk_register.models import Risk
from soa_generator.models import ControlApplicability
from evidence_tracker.models import Evidence


class Command(BaseCommand):
    help = "Loads a small, clearly-labeled example dataset so a fresh install isn't empty. Optional — safe to skip or delete afterward."

    def handle(self, *args, **options):
        asset, _ = Asset.objects.get_or_create(name="[Example] Customer Database", defaults={"category": "Database", "owner": "Platform Team", "criticality": "High"})
        threat, _ = Threat.objects.get_or_create(description="[Example] SQL injection via public API", defaults={"category": "Application"})
        Risk.objects.get_or_create(asset=asset, threat=threat, defaults={"likelihood": 3, "impact": 4, "treatment": "Mitigate"})

        control = Control.objects.get(control_id="A.5.15")  # Access control
        ControlApplicability.objects.get_or_create(control=control, defaults={"applicable": True, "status": "In progress", "justification": "[Example] Core access control requirement."})
        Evidence.objects.get_or_create(control=control, description="[Example] Access review log", defaults={"owner": "IT", "due_date": datetime.date.today() + datetime.timedelta(days=14), "status": "Pending"})

        self.stdout.write(self.style.SUCCESS("Example data loaded. Delete the [Example]-prefixed rows anytime via the admin or the app's own delete actions."))
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/Scripts/python manage.py test core`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add core/management
git commit -m "Add optional seed_example_data management command"
```

---

### Task 15: Deployment readiness, README, cleanup of old files

**Files:**
- Create: `Procfile`, `.gitignore`, `README.md`
- Delete: `runtime.txt` not needed (skip); confirm old Streamlit-era files (`app.py`, `pages/`, `src/`, old `data/`, old `.streamlit/`, old `requirements.txt`, old `tests/`) stay deleted (they already show as `D` in `git status` from before this plan started — this task's commit finalizes that removal alongside the new project).

**Interfaces:** None (config/docs only).

- [ ] **Step 1: `.gitignore`**

```
.venv/
__pycache__/
*.pyc
db.sqlite3
/media/
/staticfiles/
.env
```

- [ ] **Step 2: `Procfile`**

```
web: python manage.py migrate --noinput && python manage.py collectstatic --noinput && gunicorn grc_suite.wsgi
```

- [ ] **Step 3: Add `gunicorn` to `requirements.txt`**

```
gunicorn>=21,<23
```

Run: `.venv/Scripts/pip install -r requirements.txt`

- [ ] **Step 4: `README.md`**

```markdown
# Nexora GRC Suite

A working Django GRC web app: risk register, Statement of Applicability (SOA) generator,
evidence tracker, and policy gap analyzer, tied together through a shared 93-control
ISO/IEC 27001:2022 Annex A catalog. Bring your own assets, risks, and policy documents —
nothing is hardcoded to a fictional company.

## Run locally

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt
.venv/Scripts/python manage.py migrate
.venv/Scripts/python manage.py createsuperuser
.venv/Scripts/python manage.py runserver
```

Visit `http://127.0.0.1:8000`, log in with the superuser account you just created.

Optional: `.venv/Scripts/python manage.py seed_example_data` loads a few `[Example]`-prefixed
rows so the dashboard isn't empty on first look. Delete them anytime.

## Run tests

```bash
.venv/Scripts/python manage.py test
```

## Deploy to Render (free tier)

1. Push this repo to GitHub.
2. On Render: New → Web Service → connect the repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: (leave default — the `Procfile` handles it)
5. Add environment variables: `SECRET_KEY` (any long random string), `DEBUG=False`,
   `ALLOWED_HOSTS=<your-service>.onrender.com`.
6. Deploy. Then open a shell on the service (or a one-off job) and run
   `python manage.py createsuperuser` to create your login.

SQLite persists on Render's disk for the life of the free-tier instance — fine for a demo,
not for production data retention.

## Architecture

- `core` — shared reference catalog (93 ISO 27001:2022 Annex A controls) + Asset/Threat.
- `risk_register` — risk scoring (likelihood × impact) and treatment tracking.
- `soa_generator` — per-control applicability/justification + DOCX export.
- `evidence_tracker` — evidence collection against applicable controls, overdue tracking.
- `policy_gap_analyzer` — upload a policy doc, keyword-match it against applicable controls.
- `dashboard` — aggregates real counts from the four modules above.
```

- [ ] **Step 5: Confirm old files are gone and commit everything**

```bash
git status
git add -A
git commit -m "Add deployment config (Procfile, gunicorn), README, and finalize removal of old Streamlit project"
```

- [ ] **Step 6: Final full-suite verification**

Run: `.venv/Scripts/python manage.py test`
Expected: All tests across all 7 apps PASS.

Run: `.venv/Scripts/python manage.py check --deploy`
Expected: Only expected warnings about `DEBUG=True` locally (fine for dev; `DEBUG=False` is set via env var on Render per the README).

---

## Post-plan manual steps (not automatable by an agent)

- Actually creating a Render account and clicking "New Web Service" — README documents the exact steps.
- Picking a real `SECRET_KEY` value for production and setting it as a Render environment variable.
