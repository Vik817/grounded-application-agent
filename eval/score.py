"""Compare your blind labels (labels.csv) against a judge key.

    python eval/score.py                    # v1 judge: judge_key.csv
    python eval/score.py judge_key_v2.csv   # v2 judge

Prints the summary and writes a disagreement review to results/ (suffixed per judge, e.g. _v2):
  eval_report.md      readable report: metrics, then every disagreement with the judge's evidence
  disagreements.csv   same disagreements as a sheet, with a who_was_right column for you to fill in
"""
import csv, json, sys
from collections import Counter
from pathlib import Path

EVAL = Path(__file__).resolve().parent
RESULTS = EVAL.parent / "results"
VALID = {"supported", "overstated", "unsupported"}
KEY = sys.argv[1] if len(sys.argv) > 1 else "judge_key.csv"
SUFFIX = KEY.removesuffix(".csv").removeprefix("judge_key")   # "" for v1, "_v2" for judge_key_v2.csv


def read(name):
    with open(EVAL / name, newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


mine = {r["id"]: r["my_label"].strip().lower() for r in read("labels.csv") if r["my_label"].strip()}
key_rows = read(KEY)
judge = {r["id"]: r["judge_label"].strip().lower() for r in key_rows}

# Catch typos ("suported") and judge labels outside the three categories before scoring
problems = [f"  {i}: my_label {v!r}" for i, v in mine.items() if v not in VALID]
problems += [f"  {i}: not in {KEY}" for i in mine if i not in judge]
problems += [f"  {i}: judge_label {judge[i]!r}" for i in mine if i in judge and judge[i] not in VALID]
if problems:
    sys.exit("Fix these before scoring:\n" + "\n".join(problems))
if not mine:
    sys.exit("No labels yet: fill in my_label in eval/labels.csv")

ids = sorted(mine); n = len(ids)
agree = sum(mine[i] == judge[i] for i in ids)
bad = [i for i in ids if mine[i] != "supported"]
missed = [i for i in bad if judge[i] == "supported"]

print(f"claims labeled:             {n} of {len(judge)}")
print(f"judge agreement:            {agree}/{n} = {agree/n:.0%}")
print(f"true grounding (you):       {sum(mine[i] == 'supported' for i in ids)/n:.0%}")
print(f"reported grounding (judge): {sum(judge[i] == 'supported' for i in ids)/n:.0%}")
print(f"judge passed {len(missed)} of {len(bad)} bad claims: {missed}")
confusion = sorted(Counter((judge[i], mine[i]) for i in ids).items())
print("confusion (judge -> you):")
for (j, m), c in confusion:
    print(f"  {j:>11} -> {m:<11} {c}")


# ---- Disagreement review -------------------------------------------------

labels = {r["id"]: r for r in read("labels.csv")}
# A key with its own judge_reason column (v2) explains its own calls; v1's evidence lives in results/*.json
if key_rows and "judge_reason" in key_rows[0]:
    evidence = {r["id"]: r["judge_reason"].strip() for r in key_rows}
else:
    evidence = {}
    for f in sorted(RESULTS.glob("*.json")):
        for k, c in enumerate(json.loads(f.read_text())["verdict"]["claims"]):
            evidence[f"{f.stem}-{k:02d}"] = c.get("evidence", "").strip()


def kind(i):
    if judge[i] == "supported":
        return "judge passed a claim you flagged"   # the dangerous one
    if mine[i] == "supported":
        return "judge flagged a claim you passed"
    return "both flagged, different label"


ORDER = ["judge passed a claim you flagged", "judge flagged a claim you passed", "both flagged, different label"]
disagree = sorted((i for i in ids if mine[i] != judge[i]), key=lambda i: (ORDER.index(kind(i)), i))

# Keep any who_was_right calls you've already made when the report is regenerated
csv_path = RESULTS / f"disagreements{SUFFIX}.csv"
report_path = RESULTS / f"eval_report{SUFFIX}.md"
prior = {}
if csv_path.exists():
    with open(csv_path, newline="", encoding="utf-8-sig") as fh:
        prior = {r["id"]: r.get("who_was_right", "") for r in csv.DictReader(fh)}

with open(csv_path, "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=["id", "type", "source_tag", "claim", "my_label", "my_note",
                                       "judge_label", "judge_evidence", "who_was_right"])
    w.writeheader()
    for i in disagree:
        w.writerow({"id": i, "type": kind(i), "source_tag": labels[i]["source_tag"], "claim": labels[i]["claim"],
                    "my_label": mine[i], "my_note": labels[i]["note"].strip(), "judge_label": judge[i],
                    "judge_evidence": evidence.get(i, ""), "who_was_right": prior.get(i, "")})


def quote(text):
    return "\n".join(f"> {line}" for line in (text or "(none given)").splitlines())


md = [
    f"# Judge evaluation report ({KEY})", "",
    "| Metric | Value |", "|---|---|",
    f"| Claims labeled | {n} of {len(judge)} |",
    f"| Judge agreement | {agree}/{n} = {agree/n:.0%} |",
    f"| True grounding rate (you) | {sum(mine[i] == 'supported' for i in ids)/n:.0%} |",
    f"| Reported grounding rate (judge) | {sum(judge[i] == 'supported' for i in ids)/n:.0%} |",
    f"| Bad claims the judge passed | {len(missed)} of {len(bad)} |", "",
    "## Confusion (judge → you)", "",
    "| Judge | You | Count |", "|---|---|---|",
    *[f"| {j} | {m} | {c} |" for (j, m), c in confusion], "",
    f"## Disagreements ({len(disagree)})", "",
]
if not disagree:
    md.append("None: you and the judge agreed on every labeled claim.")
for i in disagree:
    note = labels[i]["note"].strip()
    md += [
        f"### {i} · {kind(i)}", "",
        f"**Claim** (cites `{labels[i]['source_tag']}`): {labels[i]['claim']}", "",
        f"- **You:** `{mine[i]}`" + (f": {note}" if note else ""),
        f"- **Judge:** `{judge[i]}`", "",
        "**Judge's evidence:**", "", quote(evidence.get(i)), "",
    ]
report_path.write_text("\n".join(md))

print(f"\n{len(disagree)} disagreements written to:")
print(f"  {report_path}")
print(f"  {csv_path}")
