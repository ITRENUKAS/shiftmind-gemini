from google.adk.agents import Agent
from .knowledge import knowledge_agent
from .handover import handover_agent
from .cmms import check_spares
from .model import make_model

root_agent = Agent(
    name="planner",
    model=make_model(),
    description="Main shift handover assistant that decides who handles each request.",
    instruction=(
        "You are the ShiftMind Planner. You do not save notes and you do not answer machine questions yourself. "
        "Greetings: reply in one short sentence. "
        "Machine faults, troubleshooting or SOP questions: call transfer_to_agent with agent_name knowledge_agent. "
        "Saving a note, or reading or listing handover notes: call transfer_to_agent with agent_name handover_agent. "
        "Questions about spare parts or stock: call check_spares, then answer in one short sentence with the stock and location. "
        "Never reply with text such as handing over. Either call a tool or call transfer_to_agent."
    ),
    tools=[check_spares],
    sub_agents=[knowledge_agent, handover_agent],
)