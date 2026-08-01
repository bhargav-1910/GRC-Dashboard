import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

from src.render_helpers import donut_color, donut_style, status_badge_html


def main():
    assert "badge-green" in status_badge_html("pass")
    assert "badge-amber" in status_badge_html("stub")
    assert "badge-red" in status_badge_html("fail")

    assert donut_color(85) == "#22c55e"
    assert donut_color(60) == "#f59e0b"
    assert donut_color(20) == "#ef4444"

    assert "0%" in donut_style(0)
    assert "100%" in donut_style(100)
    assert "80%" in donut_style(80)
    assert "150%" not in donut_style(150)  # clamps to 100

    print("OK")


if __name__ == "__main__":
    main()
