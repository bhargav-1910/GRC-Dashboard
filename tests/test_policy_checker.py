import json
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

from src.policy_checker import check_policies, explain_policy


def main():
    with open(os.path.join(BASE, "data", "control_registry.json"), encoding="utf-8") as f:
        registry = json.load(f)
    policies_dir = os.path.join(BASE, "data", "policies")

    statuses = check_policies(registry, policies_dir)

    assert statuses["mfa"] == "fail", statuses["mfa"]
    assert statuses["backup"] == "stub", statuses["backup"]
    for cid in [
        "access_control", "password_policy", "logging", "monitoring",
        "encryption_rest", "encryption_transit", "vuln_mgmt", "malware",
    ]:
        assert statuses[cid] == "pass", f"{cid} expected pass, got {statuses[cid]}"

    mfa_control = next(c for c in registry if c["id"] == "mfa")
    reason = explain_policy(mfa_control, policies_dir)
    assert reason is not None and "mfa_policy.md" in reason

    backup_control = next(c for c in registry if c["id"] == "backup")
    reason = explain_policy(backup_control, policies_dir)
    assert reason is not None and "stub" in reason.lower()

    access_control = next(c for c in registry if c["id"] == "access_control")
    assert explain_policy(access_control, policies_dir) is None

    print("OK:", statuses)


if __name__ == "__main__":
    main()
