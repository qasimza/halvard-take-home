# imports
import json
from typing import Any

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    TextBlock,
)

# constants
MODEL = "sonnet"

SYSTEM_PROMPT = """
You are the Halvard support agent. You will be given one customer email. 
You need to
""".strip()

DISALLOWED_TOOLS = [
    "Bash",
    "Read",
    "Write",
    "Edit",
    "Glob",
    "Grep",
    "WebSearch",
    "WebFetch",
    "Task",
]

# types
# helpers


def empty_result(case_id: str) -> dict[str, Any]:
    return {
        "case_id": case_id,
        "action": "escalate",
        "case_type": "",
        "reply": "",
        "documents": [],
        "order": None,
        "cited_articles": [],
        "confidence": 0.0,
    }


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


def text_from_message(message: Any) -> str:
    if not isinstance(message, AssistantMessage):
        return ""
    parts = []
    for block in message.content:
        if isinstance(block, TextBlock):
            parts.append(block.text)
    return "".join(parts)


def parse_result(text: str, case_id: str) -> dict[str, Any]:
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        return empty_result(case_id)
    try:
        parsed = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return empty_result(case_id)
    if not isinstance(parsed, dict):
        return empty_result(case_id)
    parsed["case_id"] = case_id
    parsed["action"] = "escalate"
    parsed["reply"] = ""
    return parsed


# main


async def run_case(case: dict[str, Any]) -> dict[str, Any]:
    case_id = str(case.get("case_id") or "")
    options = ClaudeAgentOptions(
        model=MODEL,
        system_prompt=SYSTEM_PROMPT,
        allowed_tools=[],
        disallowed_tools=DISALLOWED_TOOLS,
        setting_sources=[],
        max_turns=1,
    )
    text = ""
    async with ClaudeSDKClient(options=options) as client:
        await client.query(case_prompt(case))
        async for message in client.receive_response():
            text += text_from_message(message)
    return parse_result(text, case_id)
