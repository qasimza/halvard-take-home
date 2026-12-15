# imports
import json

from openai import OpenAI

# constants
MODEL = "gpt-6.3-astra"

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
    completion = OpenAI().chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": criteria},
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
    return json.loads(text)["match"]
