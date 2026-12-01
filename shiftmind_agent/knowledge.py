from pathlib import Path
from google.adk.agents import Agent
from .model import make_model
from .metrics import logged

DATA_DIR = Path(__file__).parent / "data"

@logged
def search_manual(topic: str) -> dict:
    """Looks up the plant SOP manuals for a topic such as pump vibration or low pressure."""
    manuals = []
    for file in DATA_DIR.glob("*.txt"):
        manuals.append({"source": file.name, "content": file.read_text(encoding="utf-8")})
    return {"status": "success", "manuals": manuals}


knowledge_agent = Agent(
    name="knowledge_agent",
    model=make_model(),
    description="Answers plant technical questions: machine faults, troubleshooting, and SOP steps.",
    instruction="You are the Knowledge specialist for plant operators. Always call search_manual first. Answer in 2 or 3 short sentences using only the manual. Mention the SOP number and file name. If the manual has no answer, say so.",
    tools=[search_manual],
)