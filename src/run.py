# imports
import argparse
import asyncio
import json
from pathlib import Path

from dotenv import load_dotenv

from agent import run_case

load_dotenv()

def empty_result(case_id: str) -> dict:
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


def load_cases(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text().splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


async def write_results(cases: list[dict], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w") as handle:
        for case in cases:
            result = await run_case(case)
            if result is None:
                result = empty_result(str(case.get("case_id") or ""))
            handle.write(json.dumps(result) + "\n")
            handle.flush()


# main


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Halvard support agent.")
    parser.add_argument("cases_jsonl", type=Path)
    parser.add_argument("kb_dir", type=Path)
    parser.add_argument("out_jsonl", type=Path)
    args = parser.parse_args()

    if not args.cases_jsonl.is_file():
        raise SystemExit(f"cases file not found: {args.cases_jsonl}")
    if not args.kb_dir.is_dir():
        raise SystemExit(f"kb_dir is not a directory: {args.kb_dir}")

    cases = load_cases(args.cases_jsonl)
    asyncio.run(write_results(cases, args.out_jsonl))


if __name__ == "__main__":
    main()
