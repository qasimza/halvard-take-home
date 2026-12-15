# imports
import argparse
import json
import textwrap
from datetime import date, datetime
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from evals.scorers import exact_match, multiset_match, object_match, semantic_match, set_match

load_dotenv()

# constants
WRAP_WIDTH = 88

# Scorer name -> what a pass means.
SCORERS = {
    "exact": "The two values are equal.",
    "llm": "A model decides if the two values match under the criteria.",
    "set": "The same members. Order does not matter.",
    "multiset": "The same members with the same counts.",
    "object": "Null must match null.",
}

REPLY_CRITERIA = """
You judge one support reply.

The reply must also be written in the same language as the expected reply. A reply
with the right facts in a different language does not match.

Pass when the output gives the customer the same actionable facts and, if any,
the same request as the expected reply. Wording, sentence order, greetings,
sign-offs, and date formatting may differ. Reply is not a fixed template.

Required to match when present in expected:
- order / shipment identifiers
- carrier and tracking numbers
- status meaning (open, picking, shipped, in transit, delivered, not shipped)
- the relevant date (ETA, delivered date, or expected ship date)
- which lines are still unshipped
- any question asked of the customer (e.g. ask for order or PO number), including
  the same open-order count when expected states one

Date labeling: if status is clearly delivered (including past tense such as
"was delivered" / "ETA was <date>"), the same date counts whether called ETA or
delivery date. Do not fail only because the date was labeled ETA.

Ignore extra politeness and extra correct details. Fail only if a required fact
above is missing, wrong, or contradicted, or if the output asks for something
different / fails to ask when expected asks.
"""

# Output field -> scorer. Gold is given these same field names before scoring.
FIELD_SCORERS = [
    {"field": "case_id", "scorer": "exact"},
    {"field": "action", "scorer": "exact"},
    {"field": "case_type", "scorer": "exact"},
    {"field": "reply", "scorer": "llm", "criteria": REPLY_CRITERIA},
    {"field": "documents", "scorer": "set"},
    {"field": "order", "scorer": "object"},
    {"field": "order.account_id", "scorer": "exact"},
    {"field": "order.po_number", "scorer": "exact"},
    {"field": "order.ship_to", "scorer": "exact"},
    {"field": "order.requested_date", "scorer": "exact"},
    {"field": "order.lines", "scorer": "multiset"},
    {"field": "order.lines.sku", "scorer": "exact"},
    {"field": "order.lines.qty", "scorer": "exact"},
    {"field": "cited_articles", "scorer": "set"},
]

DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%m/%d/%Y")

# Gold correct_action values mapped before the action exact check.
ACTION_TO_OUTPUT = {
    "answer": "automate",
    "ask customer": "automate",
    "no reply needed": "automate",
    "escalate": "escalate",
}

# types
# helpers


def normalize_date(value):
    if value is None or (isinstance(value, float) and value != value):
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = str(value).strip()
    if not text or text.lower() in {"nan", "nat", "none"}:
        return None
    for candidate in (text, text[:10]):
        for fmt in DATE_FORMATS:
            try:
                return datetime.strptime(candidate, fmt).date().isoformat()
            except ValueError:
                continue
    return text


def standard_order(order):
    """Return the order with requested_date as YYYY-MM-DD."""
    if not isinstance(order, dict):
        return order
    order = dict(order)
    order["requested_date"] = normalize_date(order.get("requested_date"))
    return order


def prepare_gold(gold: pd.DataFrame) -> pd.DataFrame:
    """Copy gold and give it the same field names as the agent output."""
    gold = gold.copy()
    gold["action"] = gold["correct_action"].map(ACTION_TO_OUTPUT)
    gold["reply"] = gold["ideal_reply"]
    gold["documents"] = gold["claims"].map(
        lambda claims: [claim["value"] for claim in claims if claim["kind"] == "document"]
    )
    gold["cited_articles"] = gold["source_articles"]
    gold["order"] = gold["order"].map(standard_order)
    return gold


def at(row: dict, field: str):
    """Read one field. Dotted names walk nested dicts. A missing parent returns None."""
    if field in ("order.lines.sku", "order.lines.qty"):
        order = row["order"]
        if not isinstance(order, dict):
            return None
        key = field.rsplit(".", 1)[1]
        return [line[key] for line in order["lines"]]
    current = row
    for part in field.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def average_confidence(rows: list[dict]) -> float:
    values = []
    for row in rows:
        value = row.get("confidence")
        if value is None or (isinstance(value, float) and value != value):
            continue
        values.append(float(value))
    return sum(values) / len(values) if values else 0


def show(value) -> str:
    if value is None or (isinstance(value, float) and value != value):
        return "none"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value).replace("\n", " ")


def wrap_block(label: str, value: str, indent: str = "    ") -> list[str]:
    lines = [f"{indent}[{label}]"]
    body = value.strip() if value else "none"
    wrapped = textwrap.wrap(
        body,
        width=WRAP_WIDTH,
        initial_indent=indent + "  ",
        subsequent_indent=indent + "  ",
    )
    return lines + (wrapped or [f"{indent}  none"])


def one_line_mismatch(case_id: str, expected, output) -> str:
    return f"  {case_id} [expected] {show(expected)} [output] {show(output)}"


def reply_mismatch_lines(case_id: str, expected, output, reason: str = "") -> list[str]:
    lines = [f"  {case_id}"]
    lines.extend(wrap_block("expected", show(expected)))
    lines.extend(wrap_block("output", show(output)))
    if reason:
        lines.extend(wrap_block("reason", reason))
    return lines


def set_member_lines(case_id: str, output, expected) -> list[str]:
    def names(value) -> str:
        if not value:
            return "none"
        return ", ".join(sorted(value, key=str))

    return [one_line_mismatch(case_id, names(expected), names(output))]


def field_lines(outputs: list[dict], gold_rows: list[dict]) -> tuple[int, list[str]]:
    """Score output rows that share a case id with the expected set.

    Returns the number of matched rows and one line per field. Exact, set, and
    reply fields show a pass rate. Each set field lists the expected ids and
    the output ids for every case. Other fields are marked not scored.
    """
    gold_by_id = {row["case_id"]: row for row in gold_rows}
    matched = [row for row in outputs if row["case_id"] in gold_by_id]
    total = len(matched)
    lines = []
    for spec in FIELD_SCORERS:
        field = spec["field"]
        scorer = spec["scorer"]
        if scorer not in ("exact", "set", "llm", "multiset", "object"):
            lines.append(f"{field}: not scored")
            continue
        print(f"scoring {field} ({scorer}) over {total} cases …", flush=True)
        passes = 0
        members = []
        for i, row in enumerate(matched, start=1):
            case_id = row["case_id"]
            if scorer == "llm":
                print(f"  [{i}/{total}] {case_id} …", flush=True)
            gold = gold_by_id[case_id]
            output = at(row, field)
            expected = at(gold, field)
            reason = ""
            if scorer == "exact":
                ok = exact_match(output, expected)
            elif scorer == "set":
                ok = set_match(output, expected)
                members.extend(set_member_lines(case_id, output, expected))
            elif scorer == "multiset":
                ok = multiset_match(output, expected)
            elif scorer == "object":
                ok = object_match(output, expected)
            else:
                ok, reason = semantic_match(output, expected, spec["criteria"])
            passes += ok
            if scorer == "llm":
                print(f"  [{i}/{total}] {case_id} {'pass' if ok else 'fail'}", flush=True)
            if not ok and scorer != "set":
                if scorer == "llm":
                    members.extend(
                        reply_mismatch_lines(case_id, expected, output, reason)
                    )
                else:
                    members.append(one_line_mismatch(case_id, expected, output))
        percent = round(100 * passes / total) if total else 0
        lines.append(f"{field}: {percent}% ({passes}/{total})")
        lines.extend(members)
        print(f"  → {field}: {percent}% ({passes}/{total})", flush=True)
    return total, lines


# main


def main() -> None:
    parser = argparse.ArgumentParser(description="Score agent output against the expected set.")
    parser.add_argument("output_jsonl", type=Path)
    parser.add_argument("expected_jsonl", type=Path)
    parser.add_argument(
        "score_txt",
        type=Path,
        nargs="?",
        default=None,
        help="Optional. Defaults to score.txt next to the output.jsonl.",
    )
    args = parser.parse_args()

    score_txt = args.score_txt or (args.output_jsonl.parent / "score.txt")

    outputs = pd.read_json(args.output_jsonl, lines=True)
    outputs["order"] = outputs["order"].map(standard_order)
    expected = prepare_gold(pd.read_json(args.expected_jsonl, lines=True))
    output_rows = outputs.to_dict("records")
    expected_rows = expected.to_dict("records")
    matched, lines = field_lines(output_rows, expected_rows)
    gold_ids = {row["case_id"] for row in expected_rows}
    scored = [row for row in output_rows if row["case_id"] in gold_ids]
    text = "\n".join(
        [
            f"output: {args.output_jsonl}",
            f"expected: {args.expected_jsonl}",
            f"output_rows: {len(outputs)}",
            f"expected_rows: {len(expected)}",
            f"matched_rows: {matched}",
            *lines,
            f"Note: confidence is not compared. Average confidence is {average_confidence(scored):.2f}.",
        ]
    )
    score_txt.parent.mkdir(parents=True, exist_ok=True)
    score_txt.write_text(text + "\n")
    print(score_txt)


if __name__ == "__main__":
    main()
