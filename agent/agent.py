# imports
import json
import sys
from pathlib import Path
from typing import Any

from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient, ResultMessage

from agent.schema import CASE_OUTPUT_SCHEMA
from agent.util import load_kb

# constants
MODEL = "claude-sonnet-5-5"
FALLBACK_MODEL = "claude-opus-5-5"

SYSTEM_PROMPT = """You are the Halvard support agent. You will be given a customer email.

Start by labelling the case type based on the email's subject, body and attachment filenames.

Write the reply in the language of the main message (ignore greetings and sign-offs).

The knowledge base articles are grouped by ID prefix:
- KB-POL: policies. They decide what you may do and when to escalate.
- KB-BUL: safety bulletins. They decide how damage reports are handled.
- KB-FIT: one fitment guide per vehicle: sizes, approved tyres, pressures.
- KB-PRD: one spec sheet per tyre line: sizes, load index, speed symbol, SKU.
- KB-REF: general tyre reference. Use it only when no specific article answers the question.

Use the most specific article that answers the question. When an article says
"Last updated", it replaces older rules on the same topic.

Cite only the articles your reply depends on, usually one. Cite a second only if it
changes what the reply says (for example, KB-POL-004 when the tyre is a partner-brand label).

<knowledge_base>
{knowledge_base}
</knowledge_base>
"""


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


async def run_case(case: dict[str, Any], kb_dir: Path) -> tuple[dict[str, Any] | None, str]:
    system_prompt = SYSTEM_PROMPT.format(knowledge_base=load_kb(kb_dir))
    options = ClaudeAgentOptions(
        model=MODEL,
        fallback_model=FALLBACK_MODEL,
        system_prompt=system_prompt,
        tools=[],
        setting_sources=[],
        max_turns=1,
        output_format={"type": "json_schema", "schema": CASE_OUTPUT_SCHEMA},
    )
    prompt = case_prompt(case)
    trace = [f"system\n{system_prompt}", f"prompt\n{prompt}"]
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
