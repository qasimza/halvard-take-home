# Support agent

The agent lives in `agent/`. The eval lives in `evals/`. The agent reads inbound cases, reads the knowledge base at run time, and writes one JSON result per case.

## Setup

From the repository root, install dependencies:

```bash
uv sync
```

Copy `.env.example` to `.env` in the repository root. Set `ANTHROPIC_API_KEY` for the agent and `OPENAI_API_KEY` for the reply judge. Do not commit `.env`.

## Run

From the repository root, run:

```bash
python run.py <cases.jsonl> <kb_dir> [out] [--name NAME] [--sample N]
```

| Argument | Meaning |
|---|---|
| `cases.jsonl` | One inbound email per line |
| `kb_dir` | Knowledge-base folder. The agent reads it at run time. |
| `out` | Optional. A run directory, or a `.jsonl` file path. Omit to use `output/<name>/`. |
| `--name` | Run folder name under `output/` when `out` is omitted (default: cases file stem). |
| `--sample` | Optional. Run this many cases, chosen at random. Omit it to run every case. |

Default layout (no `out`):

```text
output/<name>/
  output.jsonl
  traces/<case_id>.log
  score.txt          # from eval
```

If `out` is a directory, that folder gets `output.jsonl` and `traces/`. If `out` is a `.jsonl` file, results go to that file and traces to `<parent>/<stem>/traces/`.

```bash
python run.py holdout/junk.jsonl kb --name junk-holdout
python run.py train/order_status.jsonl kb
python run.py dev_gold.jsonl kb --sample 10
```

The script loads `.env` from the current directory when it starts. A variable already set in the shell stays as it is.

Check the arguments without calling the model:

```bash
python run.py --help
```

## Score

From the repository root, run:

```bash
python -m evals.eval <output.jsonl> <expected.jsonl> [score.txt]
```

| Argument | Meaning |
|---|---|
| `output.jsonl` | Agent output. One result per case. |
| `expected.jsonl` | Expected set. One labelled case per line. |
| `score.txt` | Optional. Defaults to `score.txt` next to the output file. |

```bash
python -m evals.eval output/order_status/output.jsonl train/order_status.jsonl
```

The text file lists the two input paths, the row counts, and the pass rate for each field. Fields that are not compared yet are marked `not scored`. A note at the end gives the average confidence.

## Output

Each line of `out.jsonl` has these fields:

| Field | Meaning |
|---|---|
| `case_id` | Same id as the input case |
| `action` | `automate` or `escalate` |
| `case_type` | Case type |
| `reply` | Text sent to the customer. Empty when the action is `escalate`. |
| `documents` | Document ids, such as `DOC-...` |
| `order` | Sales order, or null |
| `cited_articles` | Knowledge-base ids, such as `KB-...` |
| `confidence` | Number from 0 to 1 |

`order` uses `account_id`, `po_number`, `ship_to`, `requested_date`, and `lines`. Each line has `sku` and `qty`.

## Files

| File | Role |
|---|---|
| `run.py` | Command-line entry. Reads cases and writes `out.jsonl`. |
| `agent/agent.py` | One Claude Agent SDK session per case |
| `agent/tools.py` | Lookup tools the agent can call |
| `agent/schema.py` | Output shape |
| `evals/eval.py` | Score predictions against the gold file |
| `evals/scorers.py` | Field comparisons |
| `evals/judge.py` | Model call for the reply judge |
| `.env.example` | Names the required environment variables |
