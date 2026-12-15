# imports
import argparse
import asyncio
import json
import random
from pathlib import Path

from dotenv import load_dotenv

from agent.agent import run_case

load_dotenv()

# constants
OUTPUT_DIR = Path("output")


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


def resolve_output_paths(
    cases_jsonl: Path,
    out: Path | None,
    name: str | None,
) -> tuple[Path, Path]:
    """Return (output.jsonl path, traces dir).

    No out → output/<name>/output.jsonl and output/<name>/traces/
    out is a directory → <out>/output.jsonl and <out>/traces/
    out is a .jsonl file → write that file; traces in <parent>/<stem>/traces/
    """
    run_name = name or cases_jsonl.stem
    if out is None:
        run_dir = OUTPUT_DIR / run_name
        return run_dir / "output.jsonl", run_dir / "traces"
    if out.suffix == ".jsonl":
        return out, out.parent / out.stem / "traces"
    return out / "output.jsonl", out / "traces"


async def write_results(cases: list[dict], kb_dir: Path, out_path: Path, trace_dir: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    trace_dir.mkdir(parents=True, exist_ok=True)
    total = len(cases)
    print(f"writing results → {out_path}", flush=True)
    print(f"writing traces  → {trace_dir}", flush=True)
    with out_path.open("w") as handle:
        for i, case in enumerate(cases, start=1):
            case_id = str(case.get("case_id") or "")
            print(f"[{i}/{total}] working on {case_id} …", flush=True)
            result, trace = await run_case(case, kb_dir)
            (trace_dir / f"{case_id}.log").write_text(trace)
            if result is None:
                result = empty_result(case_id)
            handle.write(json.dumps(result) + "\n")
            handle.flush()
            print(f"[{i}/{total}] done {case_id}", flush=True)


# main


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Halvard support agent.")
    parser.add_argument("cases_jsonl", type=Path)
    parser.add_argument("kb_dir", type=Path)
    parser.add_argument(
        "out",
        type=Path,
        nargs="?",
        default=None,
        help="Optional. Run directory, or a .jsonl file path. "
        "Omit to use output/<name>/output.jsonl and output/<name>/traces/.",
    )
    parser.add_argument(
        "--name",
        type=str,
        default=None,
        help="Run folder name under output/ when out is omitted (default: cases file stem).",
    )
    parser.add_argument("--sample", type=int, default=None)
    args = parser.parse_args()

    if not args.cases_jsonl.is_file():
        raise SystemExit(f"cases file not found: {args.cases_jsonl}")
    if not args.kb_dir.is_dir():
        raise SystemExit(f"kb_dir is not a directory: {args.kb_dir}")

    out_path, trace_dir = resolve_output_paths(args.cases_jsonl, args.out, args.name)
    cases = pick_cases(load_cases(args.cases_jsonl), args.sample)
    asyncio.run(write_results(cases, args.kb_dir, out_path, trace_dir))


if __name__ == "__main__":
    main()
