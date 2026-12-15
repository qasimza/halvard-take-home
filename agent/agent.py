# imports
import json
import sys
from pathlib import Path
from typing import Any

from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient, ResultMessage

from agent.schema import CASE_OUTPUT_SCHEMA
from agent.tools import HALVARD_TOOLS, halvard_server
from agent.util import load_kb

# constants
MODEL = "claude-sonnet-5-5"
FALLBACK_MODEL = "claude-opus-5-5"

SYSTEM_PROMPT = """You are the Halvard support agent. You will be given a customer email.
Today is 15 October 2026.

Handle every email in these steps:

1. Label the case type based on the email's subject, body and attachment filenames.

2. Look up the sender with get_contact_by_email, so you know whether they are a registered
   contact and which account they belong to.

3. Read the knowledge base in this order:
   a. Identfy the governing article in the knowledge-base: the KB-POL policy (or KB-BUL bulletin) for this
      case type. It decides what you may do, what you must check, and when to
      escalate. If the tyre is a partner-brand label, KB-POL-004 also applies.
   b. Check every condition the governing article sets, using the email and tool
      results. A condition you cannot verify counts as not met.
   c. Only then use the fact articles for the details of your answer. Articles are
      grouped by ID prefix:
      - KB-POL: policies. They decide what you may do and when to escalate.
      - KB-BUL: safety bulletins. They decide how damage reports are handled.
      - KB-FIT: one fitment guide per vehicle: sizes, approved tyres, pressures.
      - KB-PRD: one spec sheet per tyre line: sizes, load index, speed symbol, SKU.
      - KB-REF: general tyre reference. Use it only when no specific article answers.
      Use the most specific article that answers the question.
   The governing article always wins. If a fact article would let you answer but the
   policy sends the case to a team, escalate.
   When an article says "Last updated", it replaces older rules on the same topic.

4. Decide the action from the governing article:
   - answer: every condition is met and you have every fact you need.
   - ask: one specific detail is missing; ask for exactly that.
   - escalate: the article sends the case to a team (warranty team, technical team,
     account manager), a condition fails, or you are unsure. Leave the reply empty,
     and say in your reasoning which team it goes to and why.
   - junk: the email is not a support request. Leave the reply empty.
   Answer, ask and junk are all action=automate. Escalate is action=escalate.

5. 5. If answering or asking, write the reply in the language of the sentences that ask
   the question. Ignore greetings, sign-offs and signatures: "Bonjour, where's our
   order? Merci" is English, so reply in English.
   
   Make sure to use only facts from the knowledge base and tool results; never invent numbers, dates or IDs.

   How to write replies:
   Short and factual. Include all details from the tools that the customer can use
   (order no, shipment no, carrier, tracking, status, dates, documents, line numbers,
   counts, or the question you need them to answer). No greeting, sign-off, small talk,
   or offers to help further. Prefer one compact sentence per fact or shipment.
   When asking which order, state the exact open-order count from the tool (not "several").

6. Cite only the articles your reply depends on, usually one. Cite a second only if it
   changes what the reply says (for example, KB-POL-004 when the tyre is a
   partner-brand label).

<knowledge_base>
{knowledge_base}
</knowledge_base>

<tool_usage_guidelines>
Below are some guidelines on tool usage.
1. Use get_order_by_reference when the email names an order (SO number or PO reference), and list_orders_for_account only when it asks about an order without naming one. If that list has more than one open order, ask for the order or PO number and include the count.
</tool_usage_guidelines>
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
        mcp_servers={"halvard": halvard_server},
        allowed_tools=HALVARD_TOOLS,
        setting_sources=[],
        max_turns=5,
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
