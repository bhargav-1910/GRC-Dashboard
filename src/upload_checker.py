"""Policy checking against user-uploaded documents.

Same pass/stub/fail rules as policy_checker.py, but the corpus is whatever the
user uploaded rather than data/policies/. A control passes if ANY uploaded
document mentions its keyword, which matches how real organisations write
consolidated policies covering several controls at once.
"""

import io

from .policy_checker import STUB_THRESHOLD


def extract_text(filename, data):
    """Text of an uploaded file, or None if it can't be read.

    Uploaded files are an untrusted input: a corrupt or mislabelled document must
    degrade to None so the caller can skip it, never take the page down.
    """
    lower = filename.lower()
    try:
        if lower.endswith((".txt", ".md")):
            return data.decode("utf-8", errors="replace")
        if lower.endswith(".pdf"):
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(data))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        if lower.endswith(".docx"):
            import docx

            document = docx.Document(io.BytesIO(data))
            return "\n".join(paragraph.text for paragraph in document.paragraphs)
    except Exception:
        return None
    return None


def check_policies_from_uploads(registry, documents):
    return {control["id"]: _evaluate(control, documents) for control in registry}


def explain_policy_from_uploads(control, documents):
    status = _evaluate(control, documents)
    if status == "pass":
        return None
    keyword = control["policy_keyword"]
    if status == "fail":
        return f"Policy fail: no uploaded document mentions `{keyword}`."
    filename, text = _best_match(control, documents)
    return (
        f"Policy stub: `{keyword}` appears in `{filename}`, but that document is only "
        f"{len(text)} characters — under the {STUB_THRESHOLD}-character bar for a real policy."
    )


def _matches(control, documents):
    keyword = control["policy_keyword"].lower()
    return [(name, text) for name, text in documents if keyword in text.lower()]


def _best_match(control, documents):
    """The longest document mentioning this keyword -- the strongest evidence available."""
    return max(_matches(control, documents), key=lambda pair: len(pair[1]))


def _evaluate(control, documents):
    matches = _matches(control, documents)
    if not matches:
        return "fail"
    _, text = _best_match(control, documents)
    return "pass" if len(text) >= STUB_THRESHOLD else "stub"
