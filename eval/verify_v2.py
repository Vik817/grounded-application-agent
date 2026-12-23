"""Re-judge claims in results/*.json with rubric_v2 against the frozen inventory baselines.

    python eval/verify_v2.py                 # every results file
    python eval/verify_v2.py generalist      # only results/generalist.json (names or stems, any number)

Merges into eval/judge_key_v2.csv (id, judge_label, judge_reason): rows for files you didn't run are kept,
and a failed call never overwrites labels that were already good. Score it with:
    python eval/score.py judge_key_v2.csv
"""
import asyncio, csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))                     # so `my_agent` imports when run as python eval/verify_v2.py

from dotenv import load_dotenv
load_dotenv(ROOT / "my_agent" / ".env")           # API key: plain `python` doesn't load it like `adk run` does

from pydantic import BaseModel
from google.adk.agents.llm_agent import LlmAgent
from google.adk.runners import InMemoryRunner
from google.genai import types
from my_agent.agent import MODEL                  # same Gemini model + retries as v1

# Frozen snapshots, so later inventory edits don't change what v2 is judged against
ACCOMPLISHMENTS = (ROOT / "data" / "accomplishment_inventory_baseline.md").read_text()
SKILLS = (ROOT / "data" / "skills_inventory_baseline.md").read_text()
RUBRIC = (ROOT / "eval" / "rubric_v2.md").read_text()
OUT = ROOT / "eval" / "judge_key_v2.csv"
VALID = {"supported", "overstated", "unsupported"}


class Label(BaseModel):
    index: int
    label: str      # supported | overstated | unsupported
    reason: str

class Labels(BaseModel):
    labels: list[Label]


verifier_v2 = LlmAgent(
    name="verifier_v2", model=MODEL,
    generate_content_config=types.GenerateContentConfig(temperature=0.1),
    instruction=f"{RUBRIC}\n\nLabel every numbered claim in the user message. "
                f"Return exactly one label per index, using only: supported, overstated, unsupported."
                f"\n\nACCOMPLISHMENT_INVENTORY:\n{ACCOMPLISHMENTS}\n\nSKILLS_INVENTORY:\n{SKILLS}",
    output_schema=Labels, output_key="labels",
)
runner = InMemoryRunner(agent=verifier_v2, app_name="verify_v2")


async def label(claims):
    text = "\n".join(f"{i}. [{c['source_tag']}] {c['claim']}" for i, c in enumerate(claims))
    s = await runner.session_service.create_session(app_name=runner.app_name, user_id="eval")
    msg = types.Content(role="user", parts=[types.Part(text=text)])
    async for _ in runner.run_async(user_id="eval", session_id=s.id, new_message=msg):
        pass
    s = await runner.session_service.get_session(app_name=runner.app_name, user_id="eval", session_id=s.id)
    out = s.state["labels"]
    return json.loads(out) if isinstance(out, str) else out


def check_indices(name, raw, n):
    """Warn if the model's raw indices aren't exactly 0..n-1 (count, gaps, duplicates, out of range)."""
    idx = [l["index"] for l in raw]
    problems = []
    if len(idx) != n:
        problems.append(f"returned {len(idx)} labels for {n} claims")
    if dups := sorted({i for i in idx if idx.count(i) > 1}):
        problems.append(f"duplicate indices {dups}")
    if extra := sorted(i for i in set(idx) if not 0 <= i < n):
        problems.append(f"out-of-range indices {extra}")
    if gaps := sorted(set(range(n)) - set(idx)):
        problems.append(f"missing indices {gaps}")
    for p in problems:
        print(f"  WARNING {name}: {p}")


def pick_files(args):
    files = sorted((ROOT / "results").glob("*.json"))
    if not args:
        return files
    wanted = {Path(a).stem for a in args}
    unknown = wanted - {f.stem for f in files}
    if unknown:
        sys.exit(f"No results file for: {', '.join(sorted(unknown))}. "
                 f"Available: {', '.join(f.stem for f in files)}")
    return [f for f in files if f.stem in wanted]


async def main():
    files = pick_files(sys.argv[1:])
    prior = {}
    if OUT.exists():
        with open(OUT, newline="", encoding="utf-8-sig") as fh:
            prior = {r["id"]: r for r in csv.DictReader(fh)}
    rows = dict(prior)                            # start from the existing key; update only what we run

    for n_file, f in enumerate(files):
        if n_file:
            await asyncio.sleep(5)                # stay under per-minute limits
        claims = json.loads(f.read_text())["verdict"]["claims"]
        try:
            result = await label(claims)
            raw = result["labels"]
            check_indices(f.name, raw, len(claims))
            by_idx = {l["index"]: l for l in raw}
        except Exception as e:                    # rate limit, disconnect, bad JSON: keep going
            print(f"FAILED {f.name}: {type(e).__name__}: {e}")
            by_idx = {}

        kept = 0
        for i in range(len(claims)):
            cid = f"{f.stem}-{i:02d}"
            l = by_idx.get(i, {})
            lab = str(l.get("label", "missing")).strip().lower()
            if lab not in VALID:
                if prior.get(cid, {}).get("judge_label") in VALID:
                    kept += 1                     # don't replace a good earlier label with a failure
                    continue
                print(f"  {cid}: label {lab!r}, needs a rerun or a manual fix")
            rows[cid] = {"id": cid, "judge_label": lab, "judge_reason": l.get("reason", "")}
        note = f" (kept {kept} earlier labels)" if kept else ""
        print(f"done {f.name}: {sum(i in by_idx for i in range(len(claims)))}/{len(claims)} labeled{note}")

    with open(OUT, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=["id", "judge_label", "judge_reason"], extrasaction="ignore")
        w.writeheader()
        w.writerows(rows[k] for k in sorted(rows))
    bad = sum(r["judge_label"] not in VALID for r in rows.values())
    print(f"wrote {len(rows)} labels to {OUT}" + (f", {bad} still need a rerun" if bad else ", all valid"))


if __name__ == "__main__":
    asyncio.run(main())
