# imports
import json

import anthropic

# constants
MODEL = "claude-sonnet-5-5"

MATCH_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {"match": {"type": "boolean"}},
    "required": ["match"],
}

# types
# helpers


def judge(output: str, expected: str, criteria: str) -> bool:
    """Ask the model if output matches expected under the given criteria."""
    message = anthropic.Anthropic().messages.create(
        model=MODEL,
        max_tokens=32,
        system=criteria,
        messages=[{
            "role": "user",
            "content": f"Output:\n{output}\n\nExpected:\n{expected}",
        }],
        output_config={"format": {"type": "json_schema", "schema": MATCH_SCHEMA}},
    )
    text = next(block.text for block in message.content if block.type == "text")
    return json.loads(text)["match"]
