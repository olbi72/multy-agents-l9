from acp_sdk.models import Message, MessagePart
from acp_sdk.server import Server

from agents.planner import plan
from agents.research import research
from agents.critic import critique


acp_server = Server()

print("✅ ACP Server created")


@acp_server.agent(
    name="planner",
    description="Creates a structured research plan."
)
async def planner_handler(input: list[Message]) -> Message:
    user_text = input[-1].parts[0].content
    result = plan.invoke({"request": user_text})

    return Message(
        role="agent",
        parts=[MessagePart(content=result)]
    )


@acp_server.agent(
    name="researcher",
    description="Executes research and returns findings."
)
async def researcher_handler(input: list[Message]) -> Message:
    user_text = input[-1].parts[0].content
    result = research.invoke({"request": user_text})

    return Message(
        role="agent",
        parts=[MessagePart(content=result)]
    )


@acp_server.agent(
    name="critic",
    description="Evaluates findings and returns a structured critique."
)
async def critic_handler(input: list[Message]) -> Message:
    user_text = input[-1].parts[0].content
    result = critique.invoke({"request": user_text})

    return Message(
        role="agent",
        parts=[MessagePart(content=result)]
    )


if __name__ == "__main__":
    acp_server.run(port=8903)