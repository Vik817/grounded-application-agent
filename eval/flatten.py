"""Flatten every judged claim in results/*.json into two sheets:
labels.csv (for blind hand-labeling: no judge label or evidence) and judge_key.csv.

Refuses to overwrite labels.csv once you've started filling it in; pass --force to override.
"""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVAL = ROOT / "eval"
LABELS, KEY = EVAL / "labels.csv", EVAL / "judge_key.csv"


def has_work(path: Path) -> bool:
    if not path.exists():
        return False
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return any(r.get("my_label", "").strip() or r.get("note", "").strip() for r in csv.DictReader(fh))


def main():
    if has_work(LABELS) and "--force" not in sys.argv:
        sys.exit(f"{LABELS} already has labels in it. Not overwriting (use --force to replace it).")

    rows, key = [], []
    for f in sorted((ROOT / "results").glob("*.json")):
        d = json.loads(f.read_text())
        for i, c in enumerate(d["verdict"]["claims"]):
            cid = f"{f.stem}-{i:02d}"
            rows.append({"id": cid, "source_tag": c["source_tag"], "claim": c["claim"], "my_label": "", "note": ""})
            key.append({"id": cid, "judge_label": c["label"].strip().lower()})
    if not rows:
        sys.exit("No claims found in results/*.json")

    # utf-8-sig so Excel/Numbers show curly quotes and dashes correctly
    for path, data in [(LABELS, rows), (KEY, key)]:
        with open(path, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=data[0].keys())
            w.writeheader()
            w.writerows(data)

    files = len({r["id"].rsplit("-", 1)[0] for r in rows})
    print(f"wrote {len(rows)} claims from {files} result files")
    print(f"label: {'all of them' if len(rows) <= 40 else 'at least 30'}")


if __name__ == "__main__":
    main()
