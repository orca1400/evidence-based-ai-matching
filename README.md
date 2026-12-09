# Evidence-based AI matching

At YORA AI, I worked on a recruiting workflow built around one question. **Which sentence in a candidate’s profile supports a particular job requirement?** A recruiter needs to see what the person actually did. In the product, we kept extracted claims linked to their source text and evaluated requirement extraction against reference judgments. My engineering decision was to treat an extracted claim as a proposal and check its evidence before confirming a match.

This Python case study lets you inspect that decision in a fictional freight depot. One note says, *“I watched a rollback rehearsal from the control room.”* The quote is genuine. It establishes observation, while the requirement calls for personally rehearsing a rollback. The demo sends it to a reviewer with the original sentence and the reason.

## What verification changed

On **32 synthetic decisions**, verification reduced false confirmations from **13 to 1**. It also sent **three additional genuinely supported cases** to review. These figures come from the public demo. The product work at YORA supplied the engineering question.

| Method | Correct confirmations | False confirmations | Missed confirmations | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Keyword search across all notes | 17 | 12 | 0 | 58.6% | 100.0% | 73.9% |
| Accept every proposed match | 16 | 13 | 1 | 55.2% | 94.1% | 69.6% |
| Verify the same proposals | 13 | 1 | 4 | 92.9% | 76.5% | 83.9% |

**Precision** asks how many confirmations were justified. Checking the same proposals raised it from 16/29 to 13/14. **Recall** asks how many of the 17 supported requirements the system found. It fell from 16/17 to 13/17. The remaining false confirmation involved someone who calibrated a *virtual* sensor, and the requirement specified physical equipment. [All five errors](EVALUATION.md) · [Benchmark output](benchmarks/reference.json)

## Try one decision

From the repository root, run the demo with Python 3.9 or later. It uses only the standard library.

~~~sh
python3 -m evidence_match demo bay-01
~~~

Find the `rollback` decision. Its status is `needs_review`, and the rejection pairs `action_not_established` with the original note. For an altered quote, try `bay-08` and inspect `guide`. The CLI shows the text held in that profile. A missing or out-of-profile note has `original_text: null`.

## Architecture

~~~mermaid
flowchart TD
    P["Replayed extraction proposals"] --> V["Check note ownership and exact quote"]
    N["Original notes grouped by profile"] --> V
    V -->|Verified source| A["Check action against requirement"]
    V -->|Source check failed| R["Record rejection reason"]
    A -->|Action established| C["Keep citation"]
    A -->|Insufficient evidence| R
    C --> D["Decision per requirement with audit trail"]
    R --> D
    Q["All requirements for this profile"] --> D
    D --> U["Reviewer sees supported or needs_review"]
    D --> B["Offline benchmark"]
    L["Reference labels and acceptable note IDs"] --> B
~~~

The extractor boundary is a file of handwritten proposals. Replaying it lets you compare policies on identical inputs without model access. The verifier checks that the note belongs to the profile, that the quote matches the full sentence, and that the sentence describes the required action. A requirement with no accepted evidence goes to review. Only the benchmark reads the reference labels. [Decision rules](evidence_match/matching.py) · [Synthetic inputs](examples/) · [Evaluation code](evidence_match/evaluation.py)

## Reproduce the results

~~~sh
python3 -m evidence_match benchmark
python3 -m unittest discover -s tests -v
~~~

The eight profiles, four requirements, rules and labels were authored for this example. The score measures agreement on this fixture. For a pilot, I would ask domain reviewers to label unseen examples independently, replay actual extractor outputs and measure both false confirmations and review workload. Longer documents would also need source spans and surrounding context.

## My role and use of coding agents

My responsibilities at YORA AI include product development, technical decisions and evaluation. I decide which claims need a source, what counts as sufficient evidence and which errors warrant a change. For this public case study I used a coding agent to draft the implementation, tests and documentation and run the checks. I am responsible for the evaluation design and the decision to release it.
