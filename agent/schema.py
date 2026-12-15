# imports
from typing import Any

# constants
# Ordered by priority: if more than one label fits, the first one wins.
CASE_TYPE_RULES = [
    ("junk", "Not a support request: out-of-office replies, bounce or undeliverable notices, "
             "newsletters, marketing, spam, event invitations. Still junk if the subject mentions "
             "an order or invoice."),
    ("damage_safety", "The tyre is damaged or the vehicle behaves badly: a bulge or bubble, a cut, "
             "gash or crack, tread peeling or separating, a screw or nail in it, a blowout, or "
             "shaking, vibration or pulling. Use this even if the customer only asks about "
             "pressure, size, a replacement or whether they can keep driving."),
    ("warranty_claim", "The tyre wore out or failed early with no damage from outside: nearly bald "
             "too soon, uneven or feathered wear, splits between tread blocks, losing pressure with "
             "no visible damage. Includes asking how to claim, whether it is covered, for a "
             "replacement, or who pays."),
    ("return_credit", "Sending back tyres from an existing order, cancelling open order lines, "
             "refunds, credit notes or price corrections."),
    ("order_creation", "A new order: items and quantities in the text, a PO or order sheet "
             "attached (even with no other text), or accepting a quote."),
    ("order_status", "Where an existing order or delivery is: status, shipping, tracking, ETA."),
    ("document_request", "A document: invoice copy, proof of purchase, certificate of conformity "
             "(CoC), EU tyre label sheet or safety data sheet."),
    ("load_speed", "A tyre's load index or speed symbol, or whether tyres can carry a given axle "
             "load or payload."),
    ("pressure", "What pressure to inflate to, including loaded, towing or a rim pressure limit."),
    ("fitment", "Which tyre, product or size suits a vehicle, or a recommendation for a season."),
]

CASE_TYPES = [name for name, _rule in CASE_TYPE_RULES]

CASE_TYPE_DESCRIPTION = (
    "Label what the email is about, not the question the customer asks. "
    "Emails can be in any language. Choose the label even if the case will be escalated. "
    "If more than one label fits, choose the one that comes first in this list: "
    + " ".join(f"{name}: {rule}" for name, rule in CASE_TYPE_RULES)
)

CASE_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "case_id": {"type": "string"},
        "action": {"type": "string", "enum": ["automate", "escalate"]},
        "case_type": {
            "type": "string",
            "enum": CASE_TYPES,
            "description": CASE_TYPE_DESCRIPTION,
        },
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
