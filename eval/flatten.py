"""Flatten every judged claim in results/*.json into two sheets:
labels.csv (for blind hand-labeling: no judge label or evidence) and judge_key.csv.

Append-only for labels.csv: claims already in the sheet (and your labels/notes on them) are kept
exactly as they are, and only claims from new result files are added as blank rows at the bottom.
judge_key.csv is rebuilt from results/ each run (it holds nothing you typed).
"""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVAL = ROOT / "eval"
LABELS, KEY = EVAL / "labels.csv", EVAL / "judge_key.csv"
FIELDS = ["id", "source_tag", "claim", "my_label", "note"]


def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def write_csv(path: Path, fields: list[str], rows: list[dict]):
    # utf-8-sig so Excel/Numbers show curly quotes and dashes correctly
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main():
    existing = read_csv(LABELS)
    by_id = {r["id"]: r for r in existing}

    claims, key = [], []
    for f in sorted((ROOT / "results").glob("*.json")):
        for i, c in enumerate(json.loads(f.read_text())["verdict"]["claims"]):
            cid = f"{f.stem}-{i:02d}"
            claims.append({"id": cid, "source_tag": c["source_tag"], "claim": c["claim"], "my_label": "", "note": ""})
            key.append({"id": cid, "judge_label": c["label"].strip().lower()})
    if not claims:
        sys.exit("No claims found in results/*.json")

    # A result file that was deleted and regenerated reuses the same ids for different claims.
    # Your label would then sit on the wrong claim, so stop instead of guessing.
    changed = [c["id"] for c in claims if c["id"] in by_id and by_id[c["id"]]["claim"].strip() != c["claim"].strip()]
    if changed:
        sys.exit("These ids now hold different claim text than labels.csv, probably a regenerated result file:\n"
                 + "\n".join(f"  {i}" for i in changed)
                 + "\nNothing was written. Remove those rows from labels.csv (or restore the old result file) and rerun.")

    new = [c for c in claims if c["id"] not in by_id]
    if new or not LABELS.exists():
        write_csv(LABELS, FIELDS, existing + new)
    write_csv(KEY, ["id", "judge_label"], key)

    orphans = [r["id"] for r in existing if r["id"] not in {c["id"] for c in claims}]
    total = len(existing) + len(new)
    labeled = sum(bool(r.get("my_label", "").strip()) for r in existing)
    print(f"kept {len(existing)} existing rows ({labeled} labeled), added {len(new)} new claims -> {total} total")
    if new:
        files = sorted({c["id"].rsplit("-", 1)[0] for c in new})
        print(f"new claims from: {', '.join(files)}")
    if orphans:
        print(f"note: {len(orphans)} rows in labels.csv have no result file anymore (left in place): {orphans}")
    print(f"label: {'all of them' if total <= 40 else 'at least 30'}")


if __name__ == "__main__":
    main()
