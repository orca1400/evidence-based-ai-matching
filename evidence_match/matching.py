"""A small decision layer over untrusted, replayable extraction proposals."""

import re
from dataclasses import dataclass
from typing import Dict, Iterable, Mapping, Optional, Tuple


@dataclass(frozen=True)
class Requirement:
    statement: str
    mention: str
    action: str


# An intentionally narrow public policy for a fictional depot pilot.
# "mention" also defines the keyword baseline, which can read every note.
REQUIREMENTS = {
    "calibration": Requirement(
        "Personally calibrate a physical sensor or probe.",
        r"\b(sensor|probe|calibration)\b",
        r"^I calibrated (?:a|an|the) (?:\w+ ){0,3}(?:sensor|probe)\b",
    ),
    "rollback": Requirement(
        "Personally rehearse a release rollback.",
        r"\b(rollback|fallback procedure)\b",
        r"^I (?:rehearsed the rollback|tested the fallback procedure by restoring the previous release)\b",
    ),
    "guide": Requirement(
        "Write an operating or handover guide for operators.",
        r"\b(operator guide|handover guide)\b",
        r"^I (?:wrote|authored) (?:a|an|the) (?:operator guide|handover guide for the operators)\b",
    ),
    "ledger": Requirement(
        "Personally reconcile shipment records.",
        r"\b(ledger|manifest)\b",
        r"^I reconciled the shipment ledger\b",
    ),
}


@dataclass(frozen=True)
class Proposal:
    profile: str
    requirement: str
    note: str
    quote: str


@dataclass(frozen=True)
class Citation:
    note: str
    quote: str


@dataclass(frozen=True)
class Rejection:
    note: str
    reason: str
    original_text: Optional[str] = None


@dataclass(frozen=True)
class Decision:
    status: str
    citations: Tuple[Citation, ...]
    rejections: Tuple[Rejection, ...]


def verify(profile: str, notes: Mapping[str, str], proposals: Iterable[Proposal]) -> Dict[str, Decision]:
    """Accept only a matching action in a complete note owned by this profile."""
    evidence = {key: {} for key in REQUIREMENTS}
    rejected = {key: [] for key in REQUIREMENTS}
    for proposal in proposals:
        if proposal.profile != profile:
            continue
        key = proposal.requirement
        if key not in REQUIREMENTS:
            raise ValueError(f"Unknown requirement: {key}")
        original = notes.get(proposal.note)
        if original is None:
            reason = "note_outside_profile"
        elif proposal.quote != original:
            reason = "quote_does_not_match_full_note"
        elif not re.search(REQUIREMENTS[key].action, original, re.IGNORECASE):
            reason = "action_not_established"
        else:
            evidence[key][proposal.note] = Citation(proposal.note, original)
            continue
        rejected[key].append(Rejection(proposal.note, reason, original))

    return {
        key: Decision(
            "supported" if evidence[key] else "needs_review",
            tuple(evidence[key].values()),
            tuple(rejected[key]),
        )
        for key in REQUIREMENTS
    }


def keyword_baseline(notes: Mapping[str, str]) -> Dict[str, bool]:
    return {
        key: any(re.search(rule.mention, text, re.IGNORECASE) for text in notes.values())
        for key, rule in REQUIREMENTS.items()
    }
