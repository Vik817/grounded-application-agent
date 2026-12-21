from google.adk.agents.llm_agent import LlmAgent
from pathlib import Path
from pydantic import BaseModel
from google.genai import types
from google.adk.agents.sequential_agent import SequentialAgent
from google.adk.models.google_llm import Gemini

RETRY = types.HttpRetryOptions(
	attempts=6,
	initial_delay=2.0,
	jitter=0.5,
	http_status_codes=[429,500,502,503,504]
)


MODEL = Gemini(model="gemini-flash-latest", retry_options=RETRY)
LOW_TEMP = types.GenerateContentConfig(temperature=0.1)
ACCOMPLISHMENT_INVENTORY = (Path(__file__).parent.parent / "data" / "accomplishment_inventory.md").read_text()
SKILLS_INVENTORY = (Path(__file__).parent.parent / "data" / "skills_inventory.md").read_text()

matcher = LlmAgent(
	name="matcher",
	model=MODEL,
	generate_content_config=LOW_TEMP,
	instruction=f"""You are an assistant skilled at matching job requirements and concrete experience the user has.
	The user message is a job posting. For each requirement, list either the accomplishment inventory entry IDs (e.g. A1, B2)
	that support it, the skills inventory skills that support it, or NO MATCH. Never infer skills the inventories don't state.
	
	ACCOMPLISHMENT_INVENTORY:
	{ACCOMPLISHMENT_INVENTORY}

	SKILLS_INVENTORY:
	{SKILLS_INVENTORY}""",
	output_key="matches",
)

writer = LlmAgent(
	name="writer",
	model=MODEL,
	instruction=f"""You are a skilled resume writing assistant that can take in a list of skill to job requirement matches, and create resume bullet points
	that fit the matches.

	Using ONLY these matches:
	{{matches}}
	Write 3-5 resume bullets for this posting. End each bullet with its source tag, e.g. [A1].
	Skip requirements marked NO MATCH.""",
	output_key="bullets",
)


class Claim(BaseModel):
	claim: str
	source_tag: str
	label: str
	evidence: str

class Verdict(BaseModel):
	claims: list[Claim]

verifier = LlmAgent(
	name="verifier",
	model=MODEL,
	generate_content_config=LOW_TEMP,
	instruction=f"""You are a skilled verifier of bullet point resume claims.
	Split each resume bullet below into individual factual claims. For each claim, check it against the cited accomplishment inventory
	entry, skills entry skill, or both, and label it supported, unsupported, or overstated. Quote the evidence.
	
	BULLETS:
	{{bullets}}
	
	ACCOMPLISHMENT_INVENTORY:
	{ACCOMPLISHMENT_INVENTORY}

	SKILLS_INVENTORY:
	{SKILLS_INVENTORY}""",
	output_schema=Verdict,
	output_key="verdict",
)

combined_agent = SequentialAgent(
	name="root_agent", 
	sub_agents=[matcher, writer, verifier],
	description="Executes a sequence of matching inventory skills/accomplishments to a listed job description. creates resume bullet points against that, and verifies the points are accurate."
)

root_agent = combined_agent

