import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

from src.evaluate import load_registry, merge_results, run

# The two controls that fail both lenses, plus the one policy stub.
EXPECTED_EXCEPTIONS = {
    "mfa": ("fail", "fail"),
    "backup": ("stub", "fail"),
    "third_party_security": ("fail", "fail"),
}


def main():
    rows, summary = run(BASE)

    assert len(rows) == 24, len(rows)
    by_id = {r["id"]: r for r in rows}
    for cid, row in by_id.items():
        expected = EXPECTED_EXCEPTIONS.get(cid, ("pass", "pass"))
        actual = (row["policy_status"], row["technical_status"])
        assert actual == expected, f"{cid}: {actual} != {expected}"

    assert summary["total"] == 24
    assert summary["passing"] == 21, summary["passing"]
    assert summary["red_flags"] == 3, summary["red_flags"]
    assert summary["needs_review"] == 1, summary["needs_review"]
    # 21 of 24 controls pass BOTH lenses -> 87.5 -> 88.
    assert summary["overall_percent"] == 88, summary["overall_percent"]
    assert set(summary) == {"total", "overall_percent", "passing", "red_flags", "needs_review"}

    assert by_id["mfa"]["technical_reason"] is not None
    assert by_id["mfa"]["policy_reason"] is not None
    assert by_id["access_control"]["policy_reason"] is None
    assert by_id["access_control"]["technical_reason"] is None

    # load_registry returns the raw registry, usable without touching the checkers.
    registry = load_registry(BASE)
    assert len(registry) == 24
    assert {c["id"] for c in registry} == set(by_id)

    # merge_results is input-source agnostic: hand it synthetic statuses and it
    # must do the same math the file-driven path does.
    two = registry[:2]
    ids = [c["id"] for c in two]
    fake_rows, fake_summary = merge_results(
        two,
        {ids[0]: "pass", ids[1]: "stub"},
        {ids[0]: None, ids[1]: "policy is a stub"},
        {ids[0]: "pass", ids[1]: "fail"},
        {ids[0]: None, ids[1]: "config says off"},
    )
    assert len(fake_rows) == 2
    assert fake_summary == {
        "total": 2, "overall_percent": 50, "passing": 1, "red_flags": 1, "needs_review": 1,
    }, fake_summary
    assert fake_rows[1]["policy_reason"] == "policy is a stub"
    assert fake_rows[1]["technical_reason"] == "config says off"
    assert fake_rows[0]["name"] == two[0]["name"]

    print("OK:", summary)


if __name__ == "__main__":
    main()
