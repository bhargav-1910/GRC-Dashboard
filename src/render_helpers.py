"""Pure presentation helpers for app.py -- status badge markup and the overall-%
donut. Kept separate from app.py so the percent-to-color/gradient math is
unit-testable without a Streamlit runtime.
"""

STATUS_LABELS = {
    "pass": ("badge-green", "Pass"),
    "stub": ("badge-amber", "Stub"),
    "fail": ("badge-red", "Fail"),
}


def status_badge_html(status):
    css_class, label = STATUS_LABELS[status]
    return f'<span class="badge {css_class}">{label}</span>'


def donut_color(percent):
    if percent >= 80:
        return "#22c55e"
    if percent >= 50:
        return "#f59e0b"
    return "#ef4444"


def donut_style(percent):
    percent = max(0, min(100, percent))
    color = donut_color(percent)
    return f"background: conic-gradient({color} 0% {percent}%, #334155 {percent}% 100%);"
