# Support agent

This folder holds the Halvard support agent and the eval. It reads inbound cases, reads the knowledge base at run time, and writes one JSON result per case.

## Setup

From the repository root, install dependencies:

```bash
uv sync
```

Copy `.env.example` to `.env` in this folder. Set `ANTHROPIC_API_KEY` in `.env`. Do not commit `.env`.

## Run

Go into `src` and run:

```bash
python run.py <cases.jsonl> <kb_dir> <out.jsonl>
```

| Argument | Meaning |
|---|---|
| `cases.jsonl` | One inbound email per line |
| `kb_dir` | Knowledge-base folder. The agent reads it at run time. |
| `out.jsonl` | One result line per case. Each line is written when that case finishes. |

Paths are relative to `src`. The gold file and the knowledge base are in the parent folder, so a gold run is:

```bash
python run.py ../dev_gold.jsonl ../kb ../out.jsonl
```

The script loads `.env` from the current directory when it starts. A variable already set in the shell stays as it is.

Check the arguments without calling the model:

```bash
python run.py --help
```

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
| `agent.py` | One Claude Agent SDK session per case |
| `tools.py` | Lookup tools the agent can call |
| `schema.py` | Output shape |
| `eval.py` | Score predictions against the gold file |
| `.env.example` | Names the required environment variable |
