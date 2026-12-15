# imports
import argparse
import asyncio
import json
import random
from pathlib import Path

from dotenv import load_dotenv

from agent.agent import run_case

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


def pick_cases(cases: list[dict], sample: int | None) -> list[dict]:
    if sample is None or sample >= len(cases):
        return cases
    return random.sample(cases, sample)


async def write_results(cases: list[dict], kb_dir: Path, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    trace_dir = out_path.with_suffix("")
    trace_dir.mkdir(parents=True, exist_ok=True)
    with out_path.open("w") as handle:
        for case in cases:
            case_id = str(case.get("case_id") or "")
            result, trace = await run_case(case, kb_dir)
            (trace_dir / f"{case_id}.log").write_text(trace)
            if result is None:
                result = empty_result(case_id)
            handle.write(json.dumps(result) + "\n")
            handle.flush()


# main


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Halvard support agent.")
    parser.add_argument("cases_jsonl", type=Path)
    parser.add_argument("kb_dir", type=Path)
    parser.add_argument("out_jsonl", type=Path)
    parser.add_argument("--sample", type=int, default=None)
    args = parser.parse_args()

    if not args.cases_jsonl.is_file():
        raise SystemExit(f"cases file not found: {args.cases_jsonl}")
    if not args.kb_dir.is_dir():
        raise SystemExit(f"kb_dir is not a directory: {args.kb_dir}")

    cases = pick_cases(load_cases(args.cases_jsonl), args.sample)
    asyncio.run(write_results(cases, args.kb_dir, args.out_jsonl))


if __name__ == "__main__":
    main()
