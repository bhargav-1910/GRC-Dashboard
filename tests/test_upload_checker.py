import io
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

from src.policy_checker import STUB_THRESHOLD
from src.upload_checker import (
    check_policies_from_uploads,
    explain_policy_from_uploads,
    extract_text,
)

REGISTRY = [
    {"id": "mfa", "name": "Multi-factor authentication", "policy_keyword": "multi-factor"},
    {"id": "backup", "name": "Information backup", "policy_keyword": "backup"},
    {"id": "logging", "name": "Logging", "policy_keyword": "logging"},
]

LONG_MFA = "Multi-factor authentication is required for every account. " * 20
SHORT_BACKUP = "Backups happen."


def test_extract_text():
    assert extract_text("policy.txt", b"hello world") == "hello world"
    assert extract_text("policy.md", "# Heading\nbody".encode("utf-8")) == "# Heading\nbody"
    # Unsupported extension and unparseable content both degrade to None, never raise.
    assert extract_text("policy.xlsx", b"anything") is None
    assert extract_text("broken.pdf", b"this is not a pdf") is None
    assert extract_text("broken.docx", b"this is not a docx") is None

    # Real .docx round-trip, generated in memory rather than committed as a fixture.
    import docx
    buffer = io.BytesIO()
    document = docx.Document()
    document.add_paragraph("Encryption in transit is enforced everywhere.")
    document.save(buffer)
    extracted = extract_text("real.docx", buffer.getvalue())
    assert extracted is not None
    assert "Encryption in transit" in extracted


def test_status_matching():
    documents = [("mfa.md", LONG_MFA), ("backup.md", SHORT_BACKUP)]
    statuses = check_policies_from_uploads(REGISTRY, documents)
    assert statuses["mfa"] == "pass", statuses
    assert statuses["backup"] == "stub", statuses
    assert statuses["logging"] == "fail", statuses

    # Keyword matching is case-insensitive and spans every uploaded document.
    assert check_policies_from_uploads(REGISTRY, [("x.md", "LOGGING " + "x" * 500)])["logging"] == "pass"

    # No uploads at all -> everything fails, no special-casing needed.
    assert set(check_policies_from_uploads(REGISTRY, []).values()) == {"fail"}

    # When several documents mention a keyword, the longest one decides the status.
    both = [("short.md", "backup"), ("long.md", "backup " + "y" * STUB_THRESHOLD)]
    assert check_policies_from_uploads(REGISTRY, both)["backup"] == "pass"


def test_explanations():
    documents = [("mfa.md", LONG_MFA), ("backup.md", SHORT_BACKUP)]
    assert explain_policy_from_uploads(REGISTRY[0], documents) is None

    backup_reason = explain_policy_from_uploads(REGISTRY[1], documents)
    assert backup_reason is not None and "backup.md" in backup_reason

    logging_reason = explain_policy_from_uploads(REGISTRY[2], documents)
    assert logging_reason is not None and "logging" in logging_reason.lower()


def main():
    test_extract_text()
    test_status_matching()
    test_explanations()
    print("OK: upload checker")


if __name__ == "__main__":
    main()
