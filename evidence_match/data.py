"""Load the public corpus. Demo execution never opens the reference labels."""

import json
from pathlib import Path

from .matching import Proposal, REQUIREMENTS

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def text_field(record, key):
    if not isinstance(record, dict):
        raise ValueError(f"Expected an object with field {key}")
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Expected nonempty text for {key}")
    return value


def rows(value, name):
    if not isinstance(value, list):
        raise ValueError(f"{name} must be a JSON array")
    return value


def load_inputs(directory):
    profiles = {}
    seen_notes = set()
    for profile in rows(read_json(directory / "profiles.json"), "profiles"):
        key = text_field(profile, "id")
        if key in profiles:
            raise ValueError(f"Duplicate profile: {key}")
        notes = {}
        for note in rows(profile.get("notes"), "notes"):
            ref = text_field(note, "id")
            if ref in seen_notes:
                raise ValueError(f"Duplicate note ID: {ref}")
            seen_notes.add(ref)
            notes[ref] = text_field(note, "text")
        profiles[key] = notes

    proposals = []
    for row in rows(read_json(directory / "proposals.json"), "proposals"):
        proposal = Proposal(**{k: text_field(row, k) for k in ("profile", "requirement", "note", "quote")})
        if proposal.profile not in profiles or proposal.requirement not in REQUIREMENTS:
            raise ValueError("Proposal references an unknown profile or requirement")
        proposals.append(proposal)
    return profiles, proposals


def load_labels(directory, profiles):
    labels = read_json(directory / "labels.json")
    if not isinstance(labels, dict) or not profiles or set(labels) != set(profiles):
        raise ValueError("Reference labels must cover the entire nonempty corpus")
    for profile, row in labels.items():
        if not isinstance(row, dict) or set(row) != set(REQUIREMENTS):
            raise ValueError(f"Incomplete reference matrix: {profile}")
        for refs in row.values():
            if not isinstance(refs, list) or not all(isinstance(ref, str) and ref in profiles[profile] for ref in refs):
                raise ValueError(f"Invalid reference citation for {profile}")
    return labels
