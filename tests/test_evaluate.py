import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

from src.evaluate import run

EXPECTED = {
    "mfa": ("fail", "fail"),
    "access_control": ("pass", "pass"),
    "password_policy": ("pass", "pass"),
    "logging": ("pass", "pass"),
    "monitoring": ("pass", "pass"),
    "encryption_rest": ("pass", "pass"),
    "encryption_transit": ("pass", "pass"),
    "backup": ("stub", "fail"),
    "vuln_mgmt": ("pass", "pass"),
    "malware": ("pass", "pass"),
}


def main():
    rows, summary = run(BASE)

    assert len(rows) == 10
    by_id = {r["id"]: r for r in rows}
    for cid, (policy, technical) in EXPECTED.items():
        row = by_id[cid]
        assert row["policy_status"] == policy, f"{cid} policy: {row['policy_status']} != {policy}"
        assert row["technical_status"] == technical, f"{cid} technical: {row['technical_status']} != {technical}"

    assert summary["total"] == 10
    assert summary["passing"] == 8, summary["passing"]
    assert summary["red_flags"] == 2, summary["red_flags"]
    assert summary["needs_review"] == 1, summary["needs_review"]
    # 8 of 10 controls pass BOTH lenses (all except mfa and backup) -> 80%,
    # per the both-pass rule in PRD FR-3. (PRD S10 prose says "~70%" but
    # flags that as approximate -- the exact computed value is trusted here.)
    assert summary["overall_percent"] == 80, summary["overall_percent"]
    assert set(summary) == {"total", "overall_percent", "passing", "red_flags", "needs_review"}

    assert by_id["mfa"]["technical_reason"] is not None
    assert by_id["mfa"]["policy_reason"] is not None
    assert by_id["access_control"]["policy_reason"] is None
    assert by_id["access_control"]["technical_reason"] is None

    print("OK:", summary)


if __name__ == "__main__":
    main()
