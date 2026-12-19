from google.adk.agents.llm_agent import Agent
from datetime import datetime
from zoneinfo import ZoneInfo

def get_current_time(timezone: str) -> dict:
	"""Return the current time in an IANA timezone, e.g. 'America/New York' or 'Asia/Tokyo'."""
	try:
		now = datetime.now(ZoneInfo(timezone))
		return {"status": "success", "time": now.strftime("%Y-%m-%d %H:%M:%S %Z")}
	except Exception:
		return {"status": "error", "message": f"Unknown timezone '{timezone}'. Use an IANA name like 'Europe/London'."}


root_agent = Agent(
    model='gemini-flash-latest',
    name='root_agent',
    description='A helpful assistant that can tell the current time anywhere.',
    instruction='You are a helpful assistant. When asked about the time somewhere, call get_current_time with the matching IANA timezone.',
    tools=[get_current_time],
)
