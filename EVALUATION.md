# Reproducing the evaluation

From the repository root, run the benchmark and compare it with the checked-in report.

~~~sh
python3 -m evidence_match benchmark > /tmp/evidence-matching-report.json
diff -u benchmarks/reference.json /tmp/evidence-matching-report.json
~~~

A successful comparison produces no diff. There is no random seed to choose. The corpus, proposal order, reference labels and policy are fixed and there are no external services. The tests also compare the complete report with the checked-in snapshot.

## Unit of evaluation

One decision is one profile × one requirement. Each of the eight synthetic profiles is evaluated on all four requirements, even when it has no proposal for a requirement. Each cell in [labels.json](examples/labels.json) lists the original note IDs that establish that the person performed the task. An empty list means the available notes do not establish it. It makes no claim about the person's actual capability.

Seventeen cells have evidence and fifteen have none. The notes, proposals and labels were authored for this demonstration, with deliberate edge cases. They are stored separately so a reviewer can challenge a label, inspect a proposal, or replay a policy independently. The authoring process provides neither a held-out test set nor independent annotation.

## Comparisons

- **Keyword search** reads every note in the profile and confirms a requirement if a configured term appears. It has access to notes the extractor may have missed.
- **Proposal only** confirms each profile/requirement pair for which at least one proposal exists. This controls for proposal coverage when measuring what verification adds.
- **Verified** accepts a proposal when its quote matches the full original note in that profile and the action matches the requirement policy. It returns review for every other cell.

A positive prediction is `supported`. Precision is TP / (TP + FP), recall is TP / (TP + FN), and F1 is 2TP / (2TP + FP + FN). Counts are pooled across the full matrix before calculating metrics. A zero denominator produces JSON `null`. Citation precision is computed separately over distinct accepted notes within each cell. Its numerator counts notes listed as acceptable for that cell. On this fixture 13 of the 14 cited notes support the requirement according to the reference labels.

## Errors worth inspecting

| Profile | Requirement | Observed behavior | Why it matters |
| --- | --- | --- | --- |
| bay-04 | Calibration | Confirmed a note about calibrating a sensor on a virtual twin. | A real quote can describe the right action in the wrong environment. |
| bay-05 | Calibration | Sent checking a probe against a certified reference and adjusting its offset to review. | Equivalent work can be described without the verb “calibrated.” |
| bay-05 | Shipment records | Sent line-by-line comparison and resolution of discrepancies to review. | The narrow action rule misses a valid paraphrase. |
| bay-08 | Operator guide | Rejected an altered proposal quote even though the original note supports the requirement. | The source check works as designed, but the overall pipeline loses a valid match. |
| bay-08 | Rollback | Sent the requirement to review because the extractor supplied no proposal. | Verification alone cannot recover omitted evidence. |

Inspect any row with `python3 -m evidence_match demo bay-04`, substituting the profile ID. The [notes](examples/profiles.json), [proposal replay](examples/proposals.json) and [full report](benchmarks/reference.json) expose the intermediate records.

## Changing the fixture

Copy the three files under `examples/` into another directory and use `python3 -m evidence_match --data-dir PATH benchmark`. Profile IDs and note IDs must be unique. Every profile needs an explicit reference label for every requirement, and each reference note must belong to that profile. A proposal may deliberately cite an invalid note or quote to exercise a rejection. The `demo` command works with only `profiles.json` and `proposals.json`.

For policy changes, inspect changed decisions before updating the snapshot. A higher F1 on these 32 examples only measures agreement on this fixture.
