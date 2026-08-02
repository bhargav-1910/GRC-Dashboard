import json
import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")


def main():
    with open(os.path.join(DATA, "control_registry.json"), encoding="utf-8") as f:
        registry = json.load(f)
    assert len(registry) == 24, f"expected 24 controls, got {len(registry)}"
    required_keys = {
        "id", "name", "iso", "soc2", "nist",
        "policy_keyword", "policy_file", "config_key", "config_rule",
    }
    ids = [c["id"] for c in registry]
    assert len(ids) == len(set(ids)), "duplicate control ids"
    config_keys = [c["config_key"] for c in registry]
    assert len(config_keys) == len(set(config_keys)), "duplicate config_key"
    rule_types = {c["config_rule"]["type"] for c in registry}
    assert rule_types <= {"boolean_true", "min"}, (
        f"unknown config_rule type {rule_types - {'boolean_true', 'min'}} — "
        "update the interactive page's widget dispatch and technical_checker together"
    )
    for control in registry:
        missing = required_keys - control.keys()
        assert not missing, f"{control.get('id')} missing keys: {missing}"

    with open(os.path.join(DATA, "mock_config.json"), encoding="utf-8") as f:
        config = json.load(f)
    for control in registry:
        assert control["config_key"] in config, f"config missing key {control['config_key']}"

    policies_dir = os.path.join(DATA, "policies")
    files = sorted(os.listdir(policies_dir))
    expected_files = sorted([
        "access_control_policy.md", "backup_policy.md", "encryption_policy.md",
        "logging_policy.md", "malware_policy.md", "monitoring_policy.md",
        "password_policy.md", "vulnerability_policy.md",
        "asset_inventory_policy.md", "incident_response_policy.md",
        "secure_disposal_policy.md", "change_management_policy.md",
        "network_segmentation_policy.md", "physical_access_policy.md",
        "security_awareness_policy.md", "data_classification_policy.md",
        "remote_access_policy.md", "least_privilege_policy.md",
        "clock_sync_policy.md", "secure_development_policy.md",
        "capacity_management_policy.md",
    ])
    assert files == expected_files, f"unexpected policy files: {files}"
    # The two intentional gaps: these controls name a policy file that does not exist.
    assert "mfa_policy.md" not in files, "mfa_policy.md must not exist (intentional gap)"
    assert "third_party_policy.md" not in files, "third_party_policy.md must not exist (intentional gap)"

    with open(os.path.join(policies_dir, "backup_policy.md"), encoding="utf-8") as f:
        backup_text = f.read()
    assert "backup" in backup_text.lower()
    assert len(backup_text) < 400, "backup_policy.md must be a short stub"

    # Every control except the two intentional gaps and the one stub must have a
    # real policy file that contains its keyword and clears the 400-char bar.
    gaps = {"mfa", "third_party_security"}
    for control in registry:
        if control["id"] in gaps or control["id"] == "backup":
            continue
        path = os.path.join(policies_dir, control["policy_file"])
        with open(path, encoding="utf-8") as f:
            text = f.read()
        keyword = control["policy_keyword"].lower()
        assert keyword in text.lower(), f"{control['policy_file']} missing keyword '{keyword}'"
        assert len(text) >= 400, f"{control['policy_file']} should be >= 400 chars, got {len(text)}"

    with open(os.path.join(policies_dir, "encryption_policy.md"), encoding="utf-8") as f:
        enc_text = f.read().lower()
    assert "encryption at rest" in enc_text
    assert "encryption in transit" in enc_text

    print("OK: data layer has 24 controls")


if __name__ == "__main__":
    main()
