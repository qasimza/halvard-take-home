# imports
import json

from openai import OpenAI

# constants
MODEL = "gpt-6.1-terra"

MATCH_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "match": {"type": "boolean"},
        "reason": {"type": "string"},
    },
    "required": ["match", "reason"],
}

# types
# helpers


def judge(output: str, expected: str, criteria: str) -> dict:
    """Ask the model if output matches expected under the given criteria."""
    completion = OpenAI().chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    f"{criteria.strip()}\n\n"
                    "Respond with match=true or false, and a short reason that cites "
                    "which required facts matched or what was missing or wrong."
                ),
            },
            {"role": "user", "content": f"Output:\n{output}\n\nExpected:\n{expected}"},
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "match",
                "strict": True,
                "schema": MATCH_SCHEMA,
            },
        },
    )
    text = completion.choices[0].message.content
    return json.loads(text)
