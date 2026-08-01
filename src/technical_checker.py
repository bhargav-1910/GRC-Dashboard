"""Evaluates whether each control is technically enforced, based on data/mock_config.json."""

import json


def check_technical(registry, config):
    return {control["id"]: _evaluate(control, config) for control in registry}


def explain_technical(control, config):
    if _evaluate(control, config) == "pass":
        return None
    key = control["config_key"]
    if key not in config:
        return f"Technical fail: '{key}' is not present in the system config."
    return f"Technical fail: `{key}` is `{json.dumps(config[key])}` in system config."


def _evaluate(control, config):
    key = control["config_key"]
    if key not in config:
        return "fail"
    value = config[key]
    rule = control["config_rule"]
    if rule["type"] == "boolean_true":
        return "pass" if value is True else "fail"
    if rule["type"] == "min":
        return "pass" if isinstance(value, (int, float)) and not isinstance(value, bool) and value >= rule["value"] else "fail"
    return "fail"
