# How YORA AI matches a candidate to a job

In a YORA evaluation, a candidate had installed accounting software. The job required experience using that software for bookkeeping. The product name appeared on both sides, the candidate’s evidence was genuine, and the matcher still gave too much credit. That error raises the question behind YORA AI. **What work does the evidence actually establish?**

I develop YORA AI with recruiters. I work on the product workflow, implementation and evaluation. This case study follows a requirement from a job ad to the judgment a recruiter can inspect. The application is the place to see that workflow. [YORA AI](https://yoraai.app)

## How the deployed application works

Architecture checked against the production release serving YORA AI on **9 December 2026**. The diagram shows how information moves through the application. A recruiter opening an existing assessment may be reading a previously prepared result.

```mermaid
flowchart TD
    J["Job description"] --> E["Extract requirements with an LLM"]
    E --> V["Locate supporting passages in the ad"]
    V --> K["Map requirements to catalog concepts"]
    C["CV evidence and profile entries"] --> P["Build a structured candidate profile"]
    K --> M["Assess each requirement against the profile"]
    P --> M
    M --> D["Requirement judgments and supporting evidence"]
    S["Prepared assessments for a matching profile snapshot"] --> R["Recruiter view"]
    D --> R
    R --> H["Inspect details or record a confirmation"]
```

**Extraction and assessment answer different questions.** On the job side, an extracted requirement carries its source passage and position in the ad. The application checks that the passage exists. On the candidate side, evidence can come from a CV passage or a manually entered profile fact. The project matcher then evaluates the structured requirement against compatible evidence. An exact quotation can establish that a passage exists while leaving the required activity, duration or level unresolved.

**An unsupported claim and an unassessable requirement need different explanations.** A recruiter may see a partial match, a requirement with no supporting profile evidence, or one the system cannot assess. For a task the matcher cannot map to its catalog, adding more candidate text alone may change nothing. This distinction helps locate the failure in the representation of the job before attributing a gap to the candidate.

**Reuse has a boundary.** Several candidates can be assessed against the same extracted job requirements. A candidate judgment depends on the profile as well. The application can read prepared results for the relevant project and profile snapshot, apply recorded confirmations, and show supporting detail when the recruiter opens an assessment. This avoids repeating extraction for routine review while allowing the judgment to change as the evidence changes.

## What the experiments taught me

The following findings come from historical internal evaluations. Each used a specified comparison and reference set. None measured hiring outcomes.

| Investigation | How it was tested | Finding and engineering consequence |
| --- | --- | --- |
| Can a matcher recognize equivalent work across different wording? **November 2026** | Compared lexical matching with a bounded set of semantic concepts. Development cases and a frozen synthetic holdout were separate. Scored the selected evidence link and the requirement status independently. | On the **14-case frozen synthetic holdout**, F1 for exact requirement-to-evidence links rose from **0.444** (lexical) to **0.727** (bounded semantic matching). The small sample used predefined expectations without independent recruiter labels. It cannot establish production accuracy. One link to general field-sales experience was defensible, yet the judgment overstated fit for a specialized sales task. A correct citation and a correct status need separate tests. |
| Is the model or the shortlist responsible for a mapping error? **November 2026** | Gave two models the same previously extracted requirements and the same shortlist. The controlled shortlist included known reference concepts. Then checked whether a shortlist assembled without those references could retrieve them. | The unaided shortlist missed expected concepts. The model comparison could inform which model to use *given the options*. It could not justify deploying that shortlist for new ads. Retrieval coverage needed its own evaluation. |
| Do improvements transfer to unfamiliar jobs? **December 2026** | Replayed stored extractions across variants. Used new ads, fictional CVs and reference judgments set before the run. Findings from the first transfer set informed corrections; a separate final set checked the result. | On the new sets, improvements on the selected judgments came from language-level assessment. Evidence for a broader improvement in occupational task matching was still missing. The software-installation example above remained a false full match on the first transfer set. |

The December reference judgments were prepared and cross-checked with agent assistance. Recruiter judgments on those cases are a separate source of evidence. In development I use Codex and Claude Code to investigate bounded questions, implement changes and exercise counterexamples. I own the decision about what a comparison supports and which changes to ship.

## What I show in a product walkthrough

I start with a single requirement in a job ad, open its assessment and trace the judgment back to the available evidence. The interesting question is what would justify a stronger result. For the bookkeeping example, that would be evidence of doing bookkeeping with the software. Another mention of the product name would add little. I then use the experiments above to explain how I would tell an extraction error, a missing catalog concept and an overly generous judgment apart.

## Optional offline example

The small Python example illustrates one idea from the product. A genuine quote can still provide insufficient evidence. It uses fictional depot notes, handwritten extraction proposals and four action rules. Its two outcomes and benchmark scores apply only to that exercise. It does not run YORA’s extractor, catalog or production matcher.

Run it from the repository root with Python 3.9 or later.

```sh
python3 -m evidence_match demo bay-01
python3 -m evidence_match benchmark
python3 -m unittest discover -s tests -v
```

Inspect the rollback decision. Watching a rehearsal produces a genuine citation and a reason for review. The evaluation notes cover the precision–recall trade-off and the cases the verifier gets wrong. [Demo evaluation](EVALUATION.md) · [Reproducible results](benchmarks/reference.json) · [Python implementation](evidence_match/matching.py)
