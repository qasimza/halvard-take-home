# Halvard Tyres — Support Automation Exercise

Halvard Tyres makes tyres and sells them to dealers, fleets and consumers across Europe. Its support team answers about 4,000 email cases a month. It also runs the support inboxes for some partner brands that sell Halvard-built tyres under their own names.

You're a helping automate a support function for this organization. They provide you an export of actual data from their CRM and a set of golden data that is hand labeled by a reviewer.

You may automate **at most five** types of cases. By our definition, automating a case involves actioning and closing a case without human review. This may include creating a sales order for instance. Inside an automated type, your system may still send any single case to a human.

Your goal is to reason about which types and how to know your system works. Choosing fewer than five is allowed.

Please track the effort you invest in the exercise. We know you are not dedicated to this full-time, so it is useful for us to understand how you spent your time across research, coding, and documentation. Additionally, track any software cost associated with this task - we will reimburse you for it.  You have 4 days to complete the assignment, but it should not take more than 6 hours of continuous work (if it does - please let us know). 


## What You Get

| Path | What it is |
|---|---|
| `crm_export/` | Raw CRM export of about 600 historical cases: cases, messages, field history, internal comments, human agents. These are actual actions by a live team on real data. |
| `dev_gold.jsonl` | About 150 recent cases re-graded by a senior reviewer against current policy. The only labelled data. |
| `kb/` | The current knowledge base |
| `halvard.sqlite`, `catalog.csv`, `brand_registry.csv` | Orders, accounts, products, partner brands |
| `attachments/` | Files attached to emails |
| `DATA_DICTIONARY.md` | Every table and field |

Today's date in this world is 15 October 2026.


## Submission Expectations

1. A coding repo which contains a working agent implementation*  and your eval harness. please do version control here.
3. A presentation to your Deployment Strategist on which types you automate, your agent strategy and your findings. 

Note that in this readme - we use the term agent interchangably between a human agent that has historically responded to questions and an ai agent. Feel free to flag directly with us if you're confused anywhere.


*A working agent implementation means `run.py <cases.jsonl> <kb_dir> <out.jsonl>` produces the following output (1 line per case):

```json
{"case_id": "CS-123456",
 "action": "automate | escalate",
 "case_type": "...",
 "reply": "text sent to the customer (empty if escalated)",
 "documents": ["DOC-..."],
 "order": {"account_id": "...", "po_number": "...", "ship_to": "<site_id>", "requested_date": "YYYY-MM-DD",
           "lines": [{"sku": "...", "qty": 4}]},
 "cited_articles": ["KB-..."],
 "confidence": 0.0}
```
Input lines have the same email fields as `dev_gold.jsonl`. Read the knowledge base from `kb_dir` at run time. 