"""Source contracts for VAK delivery scope and official evidence locators.

These checks cover the installed instruction contract, not model adherence or
the render/readback of a user's actual documents.
"""
from pathlib import Path

import pytest


SKILL = Path(__file__).resolve().parents[1] / "src.codex/skills/vak-dissertation-review"


def text(path):
    return " ".join((SKILL / path).read_text(encoding="utf-8").split())


@pytest.mark.parametrize(("output", "format_check"), [
    ("DOCX", "native equation content/editability"),
    ("PDF", "actual clickable link regions in each final PDF"),
    ("XLSX", "actual native hyperlink destinations"),
    ("HTML source catalogue", "Test the actual delivered folder after relocation"),
])
def test_requested_file_format_uses_its_own_readback(output, format_check):
    skill = text("SKILL.md")
    assert "For any agreed file output, read" in skill
    assert "Verify the exact final deliverables against their applicable format checks" in skill
    assert format_check in text("references/deliverables-and-pipeline.md"), output


def test_advisory_text_and_non_docx_output_do_not_require_docx_assembly():
    skill = text("SKILL.md")
    assert "Run DOCX assembly only for a requested DOCX" in skill
    assert "Advisory text alone does not require a document build" in skill
    assert "only when DOCX output is requested" not in skill


def test_full_submission_package_has_an_offline_source_set_but_partial_scope_does_not():
    delivery = text("references/deliverables-and-pipeline.md")
    assert "For an agreed full submission package, include the portable offline source set." in delivery
    assert "A single-format or explicitly partial request does not imply an offline source set" in delivery
    assert "available and transferable applicable current/historical acts" in delivery


def test_normative_evidence_requires_page_and_clause_when_paginated():
    anchors = text("references/verification-discipline.md")
    norms = text("references/vak-norms.md")
    assert "the exact location of the claim or object" in anchors
    assert "For **each** supporting source" in anchors
    assert "both the published page and the exact clause or section" in anchors
    assert "the exact clause or section and the official link" in anchors
    assert "Do not invent a page or declare the dependent conclusion verified" in anchors
    assert "use the locator requirements in proof under every note" in norms
