import json
import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")


def main():
    with open(os.path.join(DATA, "control_registry.json"), encoding="utf-8") as f:
        registry = json.load(f)
    assert len(registry) == 10, f"expected 10 controls, got {len(registry)}"
    required_keys = {
        "id", "name", "iso", "soc2", "nist",
        "policy_keyword", "policy_file", "config_key", "config_rule",
    }
    for control in registry:
        missing = required_keys - control.keys()
        assert not missing, f"{control.get('id')} missing keys: {missing}"

    with open(os.path.join(DATA, "mock_config.json"), encoding="utf-8") as f:
        config = json.load(f)
    for control in registry:
        assert control["config_key"] in config, f"config missing key {control['config_key']}"

    policies_dir = os.path.join(DATA, "policies")
    files = sorted(os.listdir(policies_dir))
    expected_files = [
        "access_control_policy.md", "backup_policy.md", "encryption_policy.md",
        "logging_policy.md", "malware_policy.md", "monitoring_policy.md",
        "password_policy.md", "vulnerability_policy.md",
    ]
    assert files == expected_files, f"unexpected policy files: {files}"
    assert "mfa_policy.md" not in files, "mfa_policy.md must not exist (intentional gap)"

    with open(os.path.join(policies_dir, "backup_policy.md"), encoding="utf-8") as f:
        backup_text = f.read()
    assert "backup" in backup_text.lower()
    assert len(backup_text) < 400, "backup_policy.md must be a short stub"

    full_policy_checks = [
        ("access_control_policy.md", "access control"),
        ("logging_policy.md", "logging"),
        ("monitoring_policy.md", "monitoring"),
        ("password_policy.md", "password"),
        ("vulnerability_policy.md", "vulnerability"),
        ("malware_policy.md", "malware"),
    ]
    for filename, keyword in full_policy_checks:
        with open(os.path.join(policies_dir, filename), encoding="utf-8") as f:
            text = f.read()
        assert keyword in text.lower(), f"{filename} missing keyword '{keyword}'"
        assert len(text) >= 400, f"{filename} should be a full policy (>= 400 chars), got {len(text)}"

    with open(os.path.join(policies_dir, "encryption_policy.md"), encoding="utf-8") as f:
        enc_text = f.read().lower()
    assert "encryption at rest" in enc_text
    assert "encryption in transit" in enc_text
    assert len(enc_text) >= 400

    print("OK: data layer matches PRD section 6")


if __name__ == "__main__":
    main()
