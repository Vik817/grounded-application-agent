# Grounded Application Agent

A multi-agent pipeline that drafts tailored resume bullets for a job posting, using
only a candidate's own inventory of accomplishments and skills, and an evaluation of
how well an LLM judge catches claims that stretch the truth.

The interesting part isn't the writing. It's the verification: **can an LLM reliably
tell when a resume claim is overstated?** This repo measures that against blind
human labels.

## How it works

```
job posting ─▶ matcher ─▶ writer ─▶ verifier ─▶ labeled claims (JSON)
                  │           │          │
                  └── inventory (accomplishments + skills, with ratings) ──┘
```

| Agent | Job |
|---|---|
| **Matcher** | Maps each job requirement to inventory entry IDs, or `NO MATCH` |
| **Writer** | Drafts 3–5 bullets using only matched entries; tags each bullet with its source ID |
| **Verifier** (LLM judge) | Splits bullets into claims and labels each `supported`, `overstated` or `unsupported` against the cited source, with quoted evidence |

Built with Python and [Google ADK](https://adk.dev/), running as a fixed workflow
(a sequential agent with shared session state). The verifier returns
Pydantic-structured output so results can be scored in code.

**Design choices**
- **A fixed workflow, not an autonomous orchestrator.** The steps never change, so a
  pipeline makes fewer, more predictable model calls.
- **Source tags on every bullet,** so the verifier checks one entry instead of
  searching the whole inventory.
- **The judge stays on one model, with no fallback,** so scores are comparable across runs.
- **Retries with exponential backoff** for provider 503/429 errors, and a resumable
  batch runner.

## Quickstart

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
echo 'GOOGLE_API_KEY="your-key"' > my_agent/.env    # Gemini key from Google AI Studio
```

Put an inventory in `data/` [a sample inventory with made-up entries is in
`data/sample_inventory.md`], and job postings as text files in `postings/`.

```bash
adk web --port 8000                  # interactive: paste a posting
python [run_batch.py]                # batch: writes results/<posting>.json
python eval/flatten.py               # builds the blind labeling sheet
python eval/score.py                 # compares your labels with the judge's
```

The free Gemini tier allows about 20 requests per model per day, which is about 6
postings, since each posting takes 3 or more calls.

## Repo layout

```
my_agent/agent.py      matcher, writer, verifier + pipeline
[run_batch.py]         batch runner (resumable)
eval/LABELING.md       labeling guide used for human labels
eval/rubric_v2.md      verifier rubric (v2 / v2.1)
eval/flatten.py        claims → blind labeling sheet
eval/verify_v2.py      re-labels the saved claims with a new judge version
eval/score.py          agreement, grounding rates, caught/missed claims
```

Raw outputs (`results/`) and label sheets (`eval/*.csv`) aren't committed, because
they quote a real inventory. Only aggregate scores are published here.

## Evaluation

**Method.** 21 claims generated for 2 job postings were hand-labeled blind (the
judge's labels and evidence were hidden) against the inventory *as written*,
following `eval/LABELING.md`. The key rule: label what the source supports, not
what might be true. The inventory was frozen for every comparison.

### Baseline (v1, Dec 20, 2026)

| Metric | Result |
|---|---|
| Judge agreement with human labels | 17/21 (81%) |
| True grounding rate (human labels) | 12/21 (57%) |
| Judge-reported grounding rate | 16/21 (76%) |
| Bad claims the judge caught | 5 of 9 |
| Judge false alarms | 0 of 12 |

**Finding:** the judge was reliable when it flagged a claim (no false alarms) but
too lenient: it passed 4 of 9 inflated claims, which overstated the grounding rate
by 19 points. The misses were count inflation (one client → "stakeholders") and
verb/role inflation (wording that implies more ownership or leadership than the
source shows).

**On the labels themselves:** first-pass agreement was 13/21 (62%). Re-checking
each label against the inventory as written changed 4 of my labels, because I'd
marked claims "supported" from knowledge the inventory didn't contain. That's the
same leniency the judge showed. Those re-checks also surfaced gaps and
inconsistencies in the source data.

### Judge iterations (same 21 claims, same model, frozen inventory)

| Version | Bad claims caught | False alarms | Agreement |
|---|---|---|---|
| v1 (baseline) | 5 of 9 | 0 of 12 | 17/21 |
| v2 (overstatement rubric) | 7 of 9 | 5 of 12 | 13/21 |
| v2.1 (+ citation rule aligned with labeling guide) | 5 of 9 | 0 of 12 | 16/21 |

- **v2** added a rubric listing specific kinds of overstatement (count, verb
  strength, role, status, qualifiers, guardrails, skill rating). It caught more
  inflated claims but added false alarms.
- **v2.1** fixed a conflict between the rubric and the labeling guide. A claim with
  the wrong source ID but true elsewhere in the inventory is now labeled on its
  merits and flagged as a citation error. That small wording change moved the whole
  judge back toward leniency.
- Rubric examples were deliberately kept out of the test set, to avoid giving the
  judge the answers.

### Limitations

- Small sample: 2 postings and 21 claims (limited by the free-tier quota). One claim
  moves a rate by several points.
- **Each judge version was run once.** Run-to-run variance hasn't been measured, so
  some of the differences between versions may be noise.
- No held-out evaluation yet: the v2 rubric was written after studying these same claims.
- One labeler, who is also the subject of the claims. A written tie-break rule ("if
  you couldn't defend it word for word in an interview, it isn't supported") was used
  to guard against generous labeling.
- A few judge labels were seen before blind labeling began.

### Next steps

1. Repeat runs per judge version, and report ranges instead of single numbers.
2. Score the chosen judge on a held-out posting with fresh labels.
3. Improve the writer (v3) and measure its grounding rate with the chosen judge.
4. Move from the deprecated sequential agent to ADK graph workflows, which can mix
   agent and plain-code steps (e.g., computing scores in code).