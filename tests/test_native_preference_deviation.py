"""Model-free contract for deviations from preference, separate from launch admission."""
from pathlib import Path
import json
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
CLI = [
    sys.executable, "-B", str(ROOT / "scripts/resolve-agents-mode.py"),
    "--provider", "codex", "--repo-root", str(ROOT), "--host-controls", "explicit",
    "--task-class", "critical-design", "--role", "computational-scientist", "--json",
]
REASON = "The current host inventory lists Sol but not the preferred Astra."
REQUIRED = "E_ORDINARY_NATIVE_PREFERENCE_DEVIATION_REASON_REQUIRED"


def select(model, effort, *args, rationale="Review the accepted scientific evidence."):
    result = subprocess.run(
        [*CLI, "--ordinary-native-action", "resolve", "--caller-rationale", rationale,
         "--approved-scope-json", '{"read":true}', "--requested-model", model,
         "--requested-effort", effort, *args],
        cwd=ROOT, capture_output=True, encoding="utf-8", check=True,
    )
    return json.loads(result.stdout)


@pytest.mark.parametrize("flags", [(), ("--preference-deviation-reason", " "),
                                  ("--reported-model", "gpt-6.2-sol")])
def test_admitted_nonpreferred_selection_needs_a_reason(flags):
    result = select("gpt-6.2-sol", "xhigh", *flags)
    assert result["stableId"] == REQUIRED
    assert result["configurationDiagnostic"]["preferredModel"] == "gpt-6.3-astra"
    assert "invocation" not in result
    assert result["fallback"] == "none"


def test_equal_reason_text_and_unavailable_preference_do_not_create_false_refusals():
    result = select("gpt-6.2-sol", "xhigh", "--reported-model", "gpt-6.2-sol",
                    "--preference-deviation-reason", REASON, rationale=REASON)
    assert result["status"] == "resolved"
    assert result["invocation"]["model"] == "gpt-6.2-sol"
    assert result["preferenceDeviation"] == {
        "preferredModel": "gpt-6.3-astra", "preferredEffort": "high", "reason": REASON,
    }
    assert "preferenceDeviationChoices" not in result


def test_preference_does_not_grant_approval_and_effort_changes_need_a_reason():
    extra = select("gpt-6.3-astra", "xhigh", "--preference-deviation-reason", REASON)
    assert extra["configurationDiagnostic"]["stage"] == "model-launch-policy"
    assert select("gpt-6.3-astra", "xhigh", "--user-approved-launch")["stableId"] == REQUIRED
    same = select("gpt-6.3-astra", "high", "--user-approved-launch")
    assert same["status"] == "resolved"
    assert "preferenceDeviation" not in same


def test_offered_deviation_reasons_are_advisory_and_use_the_same_argument():
    result = subprocess.run(
        [*CLI, "--ordinary-native-action", "describe"],
        cwd=ROOT, capture_output=True, encoding="utf-8", check=True,
    )
    description = json.loads(result.stdout)
    assert description["status"] == "available"
    choices = description["preferenceDeviationChoices"]
    reasons = {row["id"]: row["value"] for row in choices}
    assert tuple(reasons) == ("task-fit", "independent-review", "user-preference")
    assert len(choices) == len(reasons) == len(set(reasons.values()))
    assert all(value.strip() for value in reasons.values())

    missing = select("gpt-6.2-sol", "xhigh")
    assert missing["status"] == "denied"
    assert missing["stableId"] == REQUIRED
    assert missing["fallback"] == "none"
    assert "invocation" not in missing
    assert missing["configurationDiagnostic"]["preferenceDeviationChoices"] == choices

    selected = select("gpt-6.2-sol", "xhigh", "--preference-deviation-reason", reasons["task-fit"])
    assert selected["status"] == "resolved"
    assert selected["preferenceDeviation"]["reason"] == reasons["task-fit"]
    assert "preferenceDeviationChoices" not in selected

    denied = select("gpt-6.3-astra", "xhigh", "--preference-deviation-reason", reasons["user-preference"])
    assert denied["status"] == "denied"
    assert denied["configurationDiagnostic"]["stage"] == "model-launch-policy"
    assert "preferenceDeviationChoices" not in denied["configurationDiagnostic"]
    assert "invocation" not in denied



def test_consultant_review_recovers_an_admissible_astra_deviation_with_an_offered_reason():
    cli = [*CLI, "--task-class", "review", "--role", "consultant"]

    def run(*args):
        result = subprocess.run(
            [*cli, *args], cwd=ROOT, capture_output=True, encoding="utf-8", check=True,
        )
        return json.loads(result.stdout)

    description = run("--ordinary-native-action", "describe")
    assert description["status"] == "available"
    assert (description["defaultModel"], description["defaultEffort"]) == ("gpt-6.2-sol", "high")

    select_astra = (
        "--ordinary-native-action", "resolve", "--caller-rationale", "Review the proposed design.",
        "--approved-scope-json", '{"read":true}', "--requested-model", "gpt-6.3-astra",
        "--requested-effort", "xhigh",
    )
    # This models a separate caller approval; no host launch or provider is exercised.
    missing = run(*select_astra, "--user-approved-launch")
    assert missing["status"] == "denied"
    assert missing["stableId"] == REQUIRED
    assert missing["fallback"] == "none"
    assert "invocation" not in missing
    diag = missing["configurationDiagnostic"]
    assert diag["stage"] == "preference-deviation"
    assert (diag["preferredModel"], diag["preferredEffort"]) == ("gpt-6.2-sol", "high")
    assert (diag["requestedModel"], diag["requestedEffort"]) == ("gpt-6.3-astra", "xhigh")

    choices = diag["preferenceDeviationChoices"]
    assert choices == description["preferenceDeviationChoices"]
    reasons = {row["id"]: row["value"] for row in choices}
    assert tuple(reasons) == ("task-fit", "independent-review", "user-preference")
    assert len(choices) == len(reasons) == len(set(reasons.values()))
    assert all(value.strip() for value in reasons.values())

    chosen_text = reasons["independent-review"]
    chosen = run(*select_astra, "--user-approved-launch", "--preference-deviation-reason", chosen_text)
    assert chosen["status"] == "resolved"
    assert chosen["callerRationale"] == "Review the proposed design."
    assert chosen["preferenceDeviation"]["reason"] == chosen_text
    assert (chosen["invocation"]["model"], chosen["invocation"]["reasoningEffort"]) == ("gpt-6.3-astra", "xhigh")
    assert "preferenceDeviationChoices" not in chosen

    no_approval = run(*select_astra, "--preference-deviation-reason", reasons["user-preference"])
    assert no_approval["status"] == "denied"
    assert no_approval["configurationDiagnostic"]["stage"] == "model-launch-policy"
    assert "preferenceDeviationChoices" not in no_approval["configurationDiagnostic"]
    assert "invocation" not in no_approval
