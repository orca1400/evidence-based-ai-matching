"""Compare decisions and citations with explicit, independently editable labels."""

from .matching import REQUIREMENTS, keyword_baseline, verify


def ratio(numerator, denominator):
    return round(numerator / denominator, 4) if denominator else None


def metrics(counts):
    tp, fp, fn = counts["tp"], counts["fp"], counts["fn"]
    return {
        **counts,
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
    }


def benchmark(profiles, proposals, labels):
    methods = ("keyword_baseline", "proposal_only", "verified")
    counts = {method: dict(tp=0, fp=0, fn=0, tn=0) for method in methods}
    proposed_pairs = {(p.profile, p.requirement) for p in proposals}
    returned_citations = 0
    correct_citations = 0
    errors = []

    for profile, notes in profiles.items():
        results = verify(profile, notes, proposals)
        mentions = keyword_baseline(notes)
        for key in REQUIREMENTS:
            gold_notes = labels[profile][key]
            result = results[key]
            supported = result.status == "supported"
            predictions = {
                "keyword_baseline": mentions[key],
                "proposal_only": (profile, key) in proposed_pairs,
                "verified": supported,
            }
            for method, predicted in predictions.items():
                if predicted:
                    outcome = "tp" if gold_notes else "fp"
                else:
                    outcome = "fn" if gold_notes else "tn"
                counts[method][outcome] += 1

            for citation in result.citations:
                returned_citations += 1
                correct_citations += citation.note in gold_notes

            if supported != bool(gold_notes):
                errors.append({
                    "profile": profile,
                    "requirement": key,
                    "predicted": result.status,
                    "reference_notes": gold_notes,
                    "cited_notes": [citation.note for citation in result.citations],
                })

    return {
        "profiles": len(profiles),
        "decisions": len(profiles) * len(REQUIREMENTS),
        **{method: metrics(counts[method]) for method in methods},
        "verified_citations": {
            "reference_supported": correct_citations,
            "returned": returned_citations,
            "precision": ratio(correct_citations, returned_citations),
        },
        "verified_errors": errors,
    }
