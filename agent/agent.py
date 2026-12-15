# imports
import json
import sys
from typing import Any

from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient, ResultMessage

from agent.schema import CASE_OUTPUT_SCHEMA

# constants
MODEL = "claude-sonnet-5-5"
FALLBACK_MODEL = "claude-opus-5-5"

SYSTEM_PROMPT = """
You are the Halvard support agent. You will be given a customer email. 
Your goal is to identify as many required values as possible based on this email. 
"""

# types
# helpers


def trace_message(message: Any) -> str:
    header = type(message).__name__
    body = json.dumps(getattr(message, "__dict__", {}), default=str, ensure_ascii=False, indent=2)
    return f"{header}\n{body}"


def case_prompt(case: dict[str, Any]) -> str:
    payload = {
        "case_id": case.get("case_id"),
        "received_at": case.get("received_at"),
        "inbox": case.get("inbox"),
        "from_name": case.get("from_name"),
        "from_email": case.get("from_email"),
        "subject": case.get("subject"),
        "body": case.get("body"),
        "attachments": case.get("attachments") or [],
    }
    return json.dumps(payload, ensure_ascii=False)


# main


async def run_case(case: dict[str, Any]) -> tuple[dict[str, Any] | None, str]:
    options = ClaudeAgentOptions(
        model=MODEL,
        fallback_model=FALLBACK_MODEL,
        system_prompt=SYSTEM_PROMPT,
        tools=[],
        setting_sources=[],
        max_turns=1,
        output_format={"type": "json_schema", "schema": CASE_OUTPUT_SCHEMA},
    )
    prompt = case_prompt(case)
    trace = [f"prompt\n{prompt}"]
    result = None
    async with ClaudeSDKClient(options=options) as client:
        await client.query(prompt)
        async for message in client.receive_response():
            trace.append(trace_message(message))
            if not isinstance(message, ResultMessage):
                continue
            if message.is_error:
                detail = "; ".join(message.errors or [message.subtype])
                print(f"{case.get('case_id')}: {detail}", file=sys.stderr)
            if isinstance(message.structured_output, dict):
                result = message.structured_output
    return result, "\n\n".join(trace) + "\n"
