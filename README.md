

## Eval results (baseline, Dec 20, 2026)

21 claims generated for 2 job postings, hand-labeled blind against the source
inventory using `eval/LABELING.md`, then compared to the LLM verifier's labels.

| Metric | Result |
|---|---|
| Judge agreement with human labels | 17/21 (81%) |
| True grounding rate (human labels) | 12/21 (57%) |
| Judge-reported grounding rate | 16/21 (76%) |
| Bad claims the judge caught | 5 of 9 |
| Judge false alarms | 0 of 12 |

**Finding:** the judge is reliably right when it flags a claim, but too lenient:
it passed 4 of 9 inflated claims, overstating the grounding rate by 19 points.
Misses were count inflation (one client → "stakeholders") and verb/role inflation.
First-pass agreement was 13/21 (62%); after re-checking each label against the
inventory as written, 4 of my labels changed, since they relied on knowledge the
inventory didn't contain. That revision also surfaced gaps in the source data itself.

**Finding:** the aggregate grounding rates match, but only because the judge's
errors cancel: it passed 4 of 5 overstated/unsupported claims and wrongly flagged
4 supported ones. Most misses were [pattern]. Per-claim agreement, not aggregate
rates, is what shows whether a judge can be trusted.

**Limitations:** small sample (2 postings, limited by free-tier quota), one
labeler, and a few judge labels were seen before blind labeling.

**Next:** add an explicit overstatement rubric to the verifier and re-run it on
the same saved bullets to measure the change in agreement.


### P1. Grounded application agent (personal project, Dec 2026) ✅ baseline / 🔲 v2
- Multi-agent pipeline in Python on Google ADK: matcher → writer → verifier
  (SequentialAgent, shared session state, Pydantic-structured verifier output).
  Retries with exponential backoff for provider 503/429 errors; resumable batch runner.
- **Eval (measured Dec 20, 2026):** 21 claims hand-labeled blind with a written
  labeling guide. Judge agreed on 17/21 (81%), with zero false alarms, but passed
  4 of 9 inflated claims, so reported grounding (76%) overstated true grounding (57%).
  Re-checking labels against the source also surfaced gaps in my own inventory.
- **Interview story:** "The aggregate said my judge was perfect; per-claim labels
  showed it was missing 4 of 5 inflated claims." Typical miss: [pattern].
- **Design decisions:** fixed workflow over autonomous orchestrator (steps never
  change); source tags on bullets so the verifier checks one entry, not the whole
  inventory; judge kept on a single model (no fallback) so scores stay comparable.
- ⚠️ Pending: v2 verifier rubric → re-score on the same bullets (fills X → Y).


### Judge iterations (same 21 claims, same model, frozen inventory)

| Version | Bad claims caught | False alarms | Agreement |
|---|---|---|---|
| v1 (baseline) | 5 of 9 | 0 of 12 | 17/21 |
| v2 (overstatement rubric) | 7 of 9 | 5 of 12 | 13/21 |
| v2.1 (+ citation rule aligned with labeling guide) | 5 of 9 | 0 of 12 | 16/21 |

A stricter rubric raised the catch rate but added false alarms. A small wording fix
then moved the whole judge back toward leniency. Each version was run once, so
run-to-run variance is unmeasured, and some of these differences may be noise.
Rubric examples were kept out of the test set.

**Next steps (not done):** repeated runs per version, a held-out posting,
then improve the writer (v3) and measure it with the chosen judge.