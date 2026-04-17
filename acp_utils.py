import asyncio

from acp_sdk.client import Client as ACPClient
from acp_sdk.models import Message, MessagePart

from config import settings


def run_async(coro):
    return asyncio.run(coro)


async def call_acp_agent(agent_name: str, user_text: str) -> str:
    async with ACPClient(
        base_url=settings.acp_url,
        headers={"Content-Type": "application/json"},
    ) as client:
        run = await client.run_sync(
            agent=agent_name,
            input=[
                Message(
                    role="user",
                    parts=[MessagePart(content=user_text)]
                )
            ],
        )

    return run.output[-1].parts[0].content