"""Loads the control registry + mock config, runs both checkers, and merges everything
into the rows/summary the dashboard renders. merge_results() is the single source of
truth for the both-pass math, shared by the file-driven sample assessment and the
interactive upload-driven one.
"""

import json
import os

from .policy_checker import check_policies, explain_policy
from .technical_checker import check_technical, explain_technical


def _base_dir(base_dir=None):
    return base_dir or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_registry(base_dir=None):
    path = os.path.join(_base_dir(base_dir), "data", "control_registry.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def merge_results(registry, policy_statuses, policy_reasons, technical_statuses, technical_reasons):
    """Combine both lenses into the rows/summary the dashboard renders.

    All four status/reason arguments are dicts keyed by control id, so this works
    the same whether they came from files on disk or from a user's form + uploads.
    """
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
            "policy_reason": policy_reasons[cid],
            "technical_reason": technical_reasons[cid],
        })

    total = len(rows)
    both_pass = sum(1 for r in rows if r["policy_status"] == "pass" and r["technical_status"] == "pass")
    summary = {
        "total": total,
        # Both-pass rule, PRD FR-3. Never hardcode this -- always derive it from rows.
        "overall_percent": round(both_pass / total * 100) if total else 0,
        "passing": sum(1 for r in rows if r["technical_status"] == "pass"),
        "red_flags": sum(1 for r in rows if r["technical_status"] == "fail"),
        "needs_review": sum(1 for r in rows if r["policy_status"] == "stub"),
    }
    return rows, summary


def run(base_dir=None):
    base = _base_dir(base_dir)
    data_dir = os.path.join(base, "data")

    registry = load_registry(base)
    with open(os.path.join(data_dir, "mock_config.json"), encoding="utf-8") as f:
        config = json.load(f)
    policies_dir = os.path.join(data_dir, "policies")

    return merge_results(
        registry,
        policy_statuses=check_policies(registry, policies_dir),
        policy_reasons={c["id"]: explain_policy(c, policies_dir) for c in registry},
        technical_statuses=check_technical(registry, config),
        technical_reasons={c["id"]: explain_technical(c, config) for c in registry},
    )
