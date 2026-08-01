"""Loads the control registry + mock config, runs both checkers, and merges everything
into the rows/summary the dashboard renders. The only module that combines policy and
technical results -- the single source of truth for what the dashboard shows.
"""

import json
import os

from .policy_checker import check_policies, explain_policy
from .technical_checker import check_technical, explain_technical


def run(base_dir=None):
    base_dir = base_dir or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(base_dir, "data")

    with open(os.path.join(data_dir, "control_registry.json"), encoding="utf-8") as f:
        registry = json.load(f)
    with open(os.path.join(data_dir, "mock_config.json"), encoding="utf-8") as f:
        config = json.load(f)
    policies_dir = os.path.join(data_dir, "policies")

    policy_statuses = check_policies(registry, policies_dir)
    technical_statuses = check_technical(registry, config)

    rows = []
    for control in registry:
        cid = control["id"]
        rows.append({
            "id": cid,
            "name": control["name"],
            "iso": control["iso"],
            "soc2": control["soc2"],
            "nist": control["nist"],
            "policy_status": policy_statuses[cid],
            "technical_status": technical_statuses[cid],
            "policy_reason": explain_policy(control, policies_dir),
            "technical_reason": explain_technical(control, config),
        })

    total = len(rows)
    both_pass = sum(1 for r in rows if r["policy_status"] == "pass" and r["technical_status"] == "pass")
    summary = {
        "total": total,
        # Both-pass rule, PRD FR-3. Never hardcode this -- always derive it from rows.
        "overall_percent": round(both_pass / total * 100),
        "passing": sum(1 for r in rows if r["technical_status"] == "pass"),
        "red_flags": sum(1 for r in rows if r["technical_status"] == "fail"),
        "needs_review": sum(1 for r in rows if r["policy_status"] == "stub"),
    }
    return rows, summary
