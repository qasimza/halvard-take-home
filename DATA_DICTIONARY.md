# Data Dictionary

## crm_export/ — Historical Cases (Raw)

An export from the support CRM, April 2025 to August 2026. 

### cases.csv

| Column | Meaning |
|---|---|
| case_id | Case identifier |
| created_at | When the case was created (an inbound email creates a case) |
| inbox | Inbox the email arrived in. Halvard also runs partner-brand inboxes. |
| contact_email | Sender address |
| account_id | Matched customer account; blank if the sender was not matched |
| subject | Subject of the first email |
| type | Picklist value set by the agent. Can be blank. |
| status | Final status |
| owner | Final owner: an agent or a team queue |
| closed_at | When the case was last closed |

### messages.jsonl

One line per email, inbound and outbound, ordered by time.

| Field | Meaning |
|---|---|
| message_id | Message identifier |
| case_id | Case the message was filed under |
| direction | `inbound` (customer) or `outbound` (Halvard) |
| from, to | Addresses |
| sent_at | Timestamp |
| subject, body | As received or sent. Bodies are raw text. |
| attachments | Paths under `attachments/` |

### case_history.csv

Field changes: `case_id, ts, field, old_value, new_value, changed_by`. Fields are `Status` and `Owner`. `changed_by` is an agent, a team, or `system`.

### case_comments.csv

Internal notes: `case_id, ts, author, body`. Not visible to customers.

### agents.csv

Human support agents on the front-line team (Tier 1): `agent_id, team, start_date`.

## dev_gold.jsonl — Reviewed Cases (Clean)

150 recent cases plus a few non-cases, re-graded by a senior reviewer against current policy. 

| Field | Meaning |
|---|---|
| case_id, received_at, inbox, from_name, from_email, subject, body, attachments | The inbound email, as your system would receive it |
| case_type | Reviewed case type, or `junk` |
| correct_action | `answer`, `ask customer`, `escalate`, or `no reply needed` |
| ideal_reply | What a correct reply says |
| source_articles | Knowledge-base articles the correct answer depends on |
| claims | Checkable statements a correct reply satisfies (kinds below) |
| order | For order requests: the sales order that should be created |

Claim kinds: `mention`, `number`, `date`, `document`, `must_not`, `language`, `order_line`, `order_field` are checked in code. `ask` and `prose` are judged by a reviewer.

## Reference Data

| File | Contents |
|---|---|
| `kb/` | Current knowledge base. Articles show a "Last updated" date where policy changed. |
| `halvard.sqlite` | Accounts, sites, contacts, orders, order lines, shipments, invoices, documents, price lists, part-number cross-reference |
| `catalog.csv` | SKUs, including partner-brand and superseded products |
| `brand_registry.csv` | Partner-brand products and what each is built as. Not complete. |
| `attachments/` | Files attached to historical and dev emails |
