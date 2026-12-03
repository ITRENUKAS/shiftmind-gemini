from google.adk.agents import Agent
from google.adk.tools import ToolContext
from .model import make_model
from .store import add_note, get_notes
from .metrics import logged

@logged
def save_handover_note(note: str, tool_context: ToolContext) -> dict:
    """Saves one shift handover note, for example a machine problem and what was done."""
    total = add_note(note)
    tool_context.state["handover_notes"] = [item["note"] for item in get_notes()]
    return {"status": "saved", "total_notes": total}

@logged
def get_handover_notes(tool_context: ToolContext) -> dict:
    """Reads back all saved handover notes, including notes from earlier shifts."""
    return {"notes": get_notes()}


handover_agent = Agent(
    name="handover_agent",
    model=make_model(),
    description="Saves and reads shift handover notes: what happened, what was done, what is pending.",
    instruction="You are the Handover Scribe. When the operator gives a note, call save_handover_note, then confirm in one short sentence. When asked for notes, call get_handover_notes and read them out as a short numbered list with the time.",
    tools=[save_handover_note, get_handover_notes],
)
