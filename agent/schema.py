# imports
from typing import Any

# constants
CASE_TYPES = [
    "warranty_claim",
    "order_creation",
    "order_status",
    "fitment",
    "return_credit",
    "damage_safety",
    "pressure",
    "load_speed",
    "document_request",
    "junk",
]

CASE_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "case_id": {"type": "string"},
        "action": {"type": "string", "enum": ["automate", "escalate"]},
        "case_type": {"type": "string", "enum": CASE_TYPES},
        "reply": {"type": "string"},
        "documents": {"type": "array", "items": {"type": "string"}},
        "order": {
            "anyOf": [
                {"type": "null"},
                {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "account_id": {"type": "string"},
                        "po_number": {"type": "string"},
                        "ship_to": {"type": "string"},
                        "requested_date": {"type": "string"},
                        "lines": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "additionalProperties": False,
                                "properties": {
                                    "sku": {"type": "string"},
                                    "qty": {"type": "number"},
                                },
                                "required": ["sku", "qty"],
                            },
                        },
                    },
                    "required": [
                        "account_id",
                        "po_number",
                        "ship_to",
                        "requested_date",
                        "lines",
                    ],
                },
            ]
        },
        "cited_articles": {"type": "array", "items": {"type": "string"}},
        "confidence": {"type": "number"},
    },
    "required": [
        "case_id",
        "action",
        "case_type",
        "reply",
        "documents",
        "order",
        "cited_articles",
        "confidence",
    ],
}

# types
# helpers
