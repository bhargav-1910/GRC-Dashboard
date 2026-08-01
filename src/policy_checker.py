"""Evaluates whether each control has a written policy, based on data/policies/*.md."""

import os

STUB_THRESHOLD = 400  # chars; PRD S5.3 pass/stub/fail thresholds


def check_policies(registry, policies_dir):
    return {control["id"]: _evaluate(control, policies_dir) for control in registry}


def explain_policy(control, policies_dir):
    status = _evaluate(control, policies_dir)
    if status == "pass":
        return None
    if status == "fail":
        path = os.path.join(policies_dir, control["policy_file"])
        if not os.path.isfile(path):
            return f"Policy fail: no policy document found (`{control['policy_file']}` does not exist)."
        return f"Policy fail: `{control['policy_keyword']}` not found in `{control['policy_file']}`."
    return (
        f"Policy stub: `{control['policy_keyword']}` found in `{control['policy_file']}`, "
        f"but the document is only a placeholder (under {STUB_THRESHOLD} characters)."
    )


def _evaluate(control, policies_dir):
    path = os.path.join(policies_dir, control["policy_file"])
    if not os.path.isfile(path):
        return "fail"
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if control["policy_keyword"].lower() not in text.lower():
        return "fail"
    return "stub" if len(text) < STUB_THRESHOLD else "pass"
