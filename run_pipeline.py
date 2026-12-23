import asyncio, json
from pathlib import Path
from google.adk.runners import InMemoryRunner
from google.genai import types
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / "my_agent" / ".env")
from my_agent.agent import root_agent, MODEL

runner = InMemoryRunner(agent=root_agent, app_name="my_agent")
ROOT = Path(__file__).parent
OUT = ROOT / "results"; OUT.mkdir(exist_ok=True)
POSTINGS = ROOT / "postings"

async def run_one(text: str) -> dict:
    s = await runner.session_service.create_session(app_name=runner.app_name, user_id="eval")
    msg = types.Content(role="user", parts=[types.Part(text=text)])
    async for _ in runner.run_async(user_id="eval", session_id=s.id, new_message=msg):
        pass
    s = await runner.session_service.get_session(app_name=runner.app_name, user_id="eval", session_id=s.id)
    return dict(s.state)

async def main():
    postings = sorted(POSTINGS.glob("*.txt"))
    if not postings:
        print(f"No .txt postings found in {POSTINGS}")
        return
    for posting in postings:
        out = OUT / f"{posting.stem}.json"
        if out.exists():                      # resumable
            continue
        try:
            state = await run_one(posting.read_text())
        except Exception as e:
            print(f"FAILED {posting.name}: {e}")
            continue
        missing = [k for k in ("matches", "bullets", "verdict") if not state.get(k)]
        if missing:                           # don't save, so it reruns next time
            print(f"INCOMPLETE {posting.name}: missing {', '.join(missing)}")
            continue
        out.write_text(json.dumps({
            "posting": posting.name,
            "model": MODEL.model,             # MODEL is a Gemini object; .model is the name string
            "matches": state["matches"],
            "bullets": state["bullets"],
            "verdict": state["verdict"],
        }, indent=2))
        print(f"done {posting.name}")
        await asyncio.sleep(5)                # stay under per-minute limits

if __name__ == "__main__":
    asyncio.run(main())
