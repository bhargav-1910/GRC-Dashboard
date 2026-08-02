import json
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

from src.technical_checker import check_technical, explain_technical, explain_technical_answer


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

    answer_reason = explain_technical_answer(mfa_control, config)
    assert answer_reason is not None and "answered no" in answer_reason
    assert "mfa_enabled" not in answer_reason, "user-facing text must not leak the config key"

    pw_control = next(c for c in registry if c["id"] == "password_policy")
    assert explain_technical_answer(pw_control, {**config, "password_min_length": 4}) is not None
    assert "below the required 12" in explain_technical_answer(pw_control, {**config, "password_min_length": 4})
    assert explain_technical_answer(pw_control, config) is None

    print("OK:", statuses)


if __name__ == "__main__":
    main()
