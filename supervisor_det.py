import json
import re
from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain.tools import tool
from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from acp_utils import call_acp_agent, run_async as run_async_acp
from config import settings
from mcp_utils import call_report_mcp_tool, run_async as run_async_mcp


def _safe_json_loads(text: str) -> dict[str, Any] | None:
    try:
        return json.loads(text)
    except Exception:
        return None


def _slugify_filename(text: str) -> str:
    value = text.lower().strip()
    value = re.sub(r"[^a-zA-Z0-9а-яА-ЯіїєґІЇЄҐ]+", "_", value)
    value = re.sub(r"_+", "_", value).strip("_")
    if not value:
        value = "report"
    return f"{value[:80]}.md"


def _build_research_instruction(user_request: str, plan_data: dict[str, Any]) -> str:
    goal = plan_data.get("goal", user_request)
    search_queries = plan_data.get("search_queries", [])
    sources_to_check = plan_data.get("sources_to_check", ["web"])
    output_format = plan_data.get("output_format", "structured report")

    lines = [
        f"Conduct research for this request: {user_request}",
        f"Research goal: {goal}",
        f"Expected output format: {output_format}",
    ]

    if sources_to_check == ["knowledge_base"]:
        lines.append(
            "Use only the local knowledge base. The needed material is already available in the ingested local knowledge base."
        )
    elif sources_to_check == ["web"]:
        lines.append("Use web sources for this research.")
    else:
        lines.append(
            "Use both the local knowledge base and web sources. Clearly separate local findings from external findings."
        )

    if search_queries:
        lines.append("Search queries to consider:")
        for i, query in enumerate(search_queries, start=1):
            lines.append(f"{i}. {query}")

    return "\n".join(lines)


def _build_revision_instruction(
    user_request: str,
    plan_data: dict[str, Any],
    previous_findings: str,
    critique_data: dict[str, Any],
) -> str:
    sources_to_check = plan_data.get("sources_to_check", ["web"])
    revision_requests = critique_data.get("revision_requests", [])

    lines = [
        f"Revise the research for this request: {user_request}",
        "Address the critique directly.",
        "Preserve the original research scope and source constraints.",
        "Previous findings:",
        previous_findings,
    ]

    if sources_to_check == ["knowledge_base"]:
        lines.append(
            "Use only the local knowledge base. The needed material is already available in the ingested local knowledge base."
        )
    elif sources_to_check == ["web"]:
        lines.append("Use web sources for this revision.")
    else:
        lines.append(
            "Use both the local knowledge base and web sources. Clearly separate local findings from external findings."
        )

    if revision_requests:
        lines.append("Revision requests:")
        for i, item in enumerate(revision_requests, start=1):
            lines.append(f"{i}. {item}")

    return "\n".join(lines)


def _build_critique_payload(
    user_request: str,
    plan_data: dict[str, Any],
    findings: str,
) -> str:
    payload = {
        "request": user_request,
        "plan": plan_data,
        "findings": findings,
    }
    return json.dumps(payload, ensure_ascii=False)


def _build_final_report(
    user_request: str,
    plan_data: dict[str, Any],
    findings: str,
    critique_data: dict[str, Any],
) -> str:
    goal = plan_data.get("goal", user_request)
    output_format = plan_data.get("output_format", "report")

    strengths = critique_data.get("strengths", [])
    gaps = critique_data.get("gaps", [])

    parts = [
        "# Research Report",
        "",
        "## User request",
        user_request,
        "",
        "## Research goal",
        goal,
        "",
        "## Expected output format",
        output_format,
        "",
        "## Findings",
        findings,
    ]

    if strengths:
        parts.extend([
            "",
            "## Review strengths",
            *[f"- {item}" for item in strengths],
        ])

    if gaps:
        parts.extend([
            "",
            "## Remaining caveats",
            *[f"- {item}" for item in gaps],
        ])

    return "\n".join(parts)


@tool
def plan(request: str) -> str:
    """Delegate planning to the ACP planner agent."""
    return run_async_acp(call_acp_agent("planner", request))


@tool
def research(request: str) -> str:
    """Delegate research to the ACP researcher agent."""
    return run_async_acp(call_acp_agent("researcher", request))


@tool
def critique(request: str) -> str:
    """Delegate critique to the ACP critic agent."""
    return run_async_acp(call_acp_agent("critic", request))


@tool
def save_report(filename: str, content: str) -> str:
    """Save the final report through ReportMCP."""
    return run_async_mcp(
        call_report_mcp_tool(
            "save_report",
            {"filename": filename, "content": content},
        )
    )


llm = ChatOpenAI(
    model=settings.model_name,
    api_key=settings.api_key.get_secret_value(),
)

checkpointer = InMemorySaver()

save_only_supervisor = create_agent(
    model=llm,
    tools=[save_report],
    system_prompt=(
        "You are a save-only supervisor. "
        "When given a filename and markdown content, call save_report exactly once. "
        "Do not rewrite the report. Do not skip the save_report call."
    ),
    middleware=[
        HumanInTheLoopMiddleware(
            interrupt_on={"save_report": True}
        )
    ],
    checkpointer=checkpointer,
)


class DeterministicSupervisor:
    def __init__(self):
        self._pending_save = {}

    def stream(self, input_data, config=None, stream_mode="values"):
        thread_id = None
        if config:
            thread_id = config.get("configurable", {}).get("thread_id")

        if isinstance(input_data, Command):
            if thread_id is None or thread_id not in self._pending_save:
                yield {
                    "messages": [
                        AIMessage(content="No pending save action found for this session.")
                    ]
                }
                return

            pending = self._pending_save[thread_id]

            for step in save_only_supervisor.stream(
                Command(resume=input_data.resume),
                config=config,
                stream_mode=stream_mode,
            ):
                yield step

            self._pending_save.pop(thread_id, None)
            return

        messages = input_data.get("messages", [])
        if not messages:
            yield {"messages": []}
            return

        last = messages[-1]
        if isinstance(last, tuple):
            user_role, user_request = last
        else:
            user_role = getattr(last, "type", None) or getattr(last, "role", None)
            user_request = getattr(last, "content", "")

        if user_role != "user":
            yield {"messages": []}
            return

        plan_result = run_async_acp(call_acp_agent("planner", user_request))
        yield {
            "messages": [
                ToolMessage(content=plan_result, tool_call_id="plan")
            ]
        }

        plan_data = _safe_json_loads(plan_result)
        if not plan_data:
            yield {
                "messages": [
                    AIMessage(content="Planning failed: invalid ResearchPlan response.")
                ]
            }
            return

        research_instruction = _build_research_instruction(user_request, plan_data)
        findings = run_async_acp(call_acp_agent("researcher", research_instruction))
        yield {
            "messages": [
                ToolMessage(content=findings, tool_call_id="research")
            ]
        }

        critique_payload = _build_critique_payload(user_request, plan_data, findings)
        critique_result = run_async_acp(call_acp_agent("critic", critique_payload))
        yield {
            "messages": [
                ToolMessage(content=critique_result, tool_call_id="critique")
            ]
        }

        critique_data = _safe_json_loads(critique_result)
        if not critique_data:
            yield {
                "messages": [
                    AIMessage(content="Critique failed: invalid CritiqueResult response.")
                ]
            }
            return

        rounds = 1
        while critique_data.get("verdict") == "REVISE" and rounds < settings.max_revision_rounds:
            revision_instruction = _build_revision_instruction(
                user_request=user_request,
                plan_data=plan_data,
                previous_findings=findings,
                critique_data=critique_data,
            )

            findings = run_async_acp(call_acp_agent("researcher", revision_instruction))
            yield {
                "messages": [
                    ToolMessage(content=findings, tool_call_id="research")
                ]
            }

            critique_payload = _build_critique_payload(user_request, plan_data, findings)
            critique_result = run_async_acp(call_acp_agent("critic", critique_payload))
            yield {
                "messages": [
                    ToolMessage(content=critique_result, tool_call_id="critique")
                ]
            }

            critique_data = _safe_json_loads(critique_result)
            if not critique_data:
                yield {
                    "messages": [
                        AIMessage(content="Critique failed: invalid CritiqueResult response.")
                    ]
                }
                return

            rounds += 1

        if critique_data.get("verdict") != "APPROVE":
            yield {
                "messages": [
                    AIMessage(
                        content=(
                            f"Stopped after {settings.max_revision_rounds} research rounds without approval.\n\n"
                            f"Last critique:\n{critique_result}"
                        )
                    )
                ]
            }
            return

        final_report = _build_final_report(
            user_request=user_request,
            plan_data=plan_data,
            findings=findings,
            critique_data=critique_data,
        )
        filename = _slugify_filename(user_request)

        if thread_id is not None:
            self._pending_save[thread_id] = {
                "filename": filename,
                "content": final_report,
            }

        for step in save_only_supervisor.stream(
            {
                "messages": [
                    (
                        "user",
                        f"Save this report.\nFilename: {filename}\n\nContent:\n{final_report}",
                    )
                ]
            },
            config=config,
            stream_mode=stream_mode,
        ):
            yield step


supervisor = DeterministicSupervisor()


def format_critique_result(critique_json: str) -> str:
    try:
        data = json.loads(critique_json)
    except Exception:
        return critique_json

    parts = [f"Verdict: {data.get('verdict')}"]

    if "is_fresh" in data:
        parts.extend([
            f"Fresh: {data.get('is_fresh')}",
            f"Complete: {data.get('is_complete')}",
            f"Well structured: {data.get('is_well_structured')}",
        ])

    if "is_grounded_in_kb" in data:
        parts.extend([
            f"Grounded in KB: {data.get('is_grounded_in_kb')}",
            f"Covers main points: {data.get('covers_main_points')}",
            f"Well structured: {data.get('is_well_structured')}",
        ])

    strengths = data.get("strengths", [])
    if strengths:
        parts.append("Strengths:\n- " + "\n- ".join(strengths))

    gaps = data.get("gaps", [])
    if gaps:
        parts.append("Gaps:\n- " + "\n- ".join(gaps))

    revision_requests = data.get("revision_requests", [])
    if revision_requests:
        parts.append("Revision requests:\n- " + "\n- ".join(revision_requests))

    return "\n\n".join(parts)