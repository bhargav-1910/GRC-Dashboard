import json
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

from src.technical_checker import check_technical, explain_technical


def load(name):
    with open(os.path.join(BASE, "data", name), encoding="utf-8") as f:
        return json.load(f)


def main():
    registry = load("control_registry.json")
    config = load("mock_config.json")
    statuses = check_technical(registry, config)

    expected_fail = {"mfa", "backup", "third_party_security"}
    for control in registry:
        cid = control["id"]
        if cid in expected_fail:
            assert statuses[cid] == "fail", f"{cid} expected fail, got {statuses[cid]}"
        else:
            assert statuses[cid] == "pass", f"{cid} expected pass, got {statuses[cid]}"

    mfa_control = next(c for c in registry if c["id"] == "mfa")
    reason = explain_technical(mfa_control, config)
    assert reason is not None and "mfa_enabled" in reason

    access_control = next(c for c in registry if c["id"] == "access_control")
    assert explain_technical(access_control, config) is None

    missing_key_control = {**mfa_control, "config_key": "does_not_exist"}
    assert check_technical([missing_key_control], config)["mfa"] == "fail"

    print("OK:", statuses)


if __name__ == "__main__":
    main()
