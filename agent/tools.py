# imports
import csv
import json
import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import Any

from claude_agent_sdk import create_sdk_mcp_server, tool

# constants
DB_PATH = Path(__file__).resolve().parent.parent / "halvard.sqlite"
OPEN_STATUSES = ("open", "picking", "partially shipped", "shipped")
ORDER_LIMIT = 5

# Open orders first, then closed; newest first within each group.
OPEN_FIRST = (
    "order by case when status in ('open', 'picking', 'partially shipped', 'shipped') "
    "then 0 else 1 end, order_date desc"
)

# helpers
def query(sql: str, *args: Any) -> list[dict]:
    """Run a read-only query: the agent can never change the database."""
    with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as db:
        db.row_factory = sqlite3.Row
        return [dict(row) for row in db.execute(sql, args)]


def result(data: Any, is_error: bool = False) -> dict:
    out = {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}]}
    if is_error:
        out["is_error"] = True
    return out


# tools
@tool(
    "get_contact_by_email",
    "Look up a sender by email address. Returns their name and account, "
    "or found=false if they are not a registered contact.",
    {"email": str},
)
async def get_contact_by_email(args):
    rows = query(
        "select c.name, c.account_id, a.name as account_name, a.credit_status "
        "from contacts c join accounts a using (account_id) "
        "where lower(c.email) = lower(?)",
        args["email"].strip(),
    )
    return result({"found": True, **rows[0]} if rows else {"found": False, "email": args["email"]})


@tool(
    "get_order_by_reference",
    "Look up one of the sender's orders. Use by='order_no' for a Halvard order number, "
    "which is always SO- followed by 7 digits (e.g. SO-1234567). Use by='po_number' for "
    "the customer's own reference, in any other format (e.g. ORD12345, PO-12345, "
    "ZAM/12345, 12345, etc.). Pass the account_id from get_contact_by_email. Returns at most 5 "
    "orders, open ones first and newest first, each with its shipments, or found=false. "
    "If more than one order matches, do not pick one: ask the customer for the SO number. "
    "Each shipment has ship_date, eta, and status. When status is delivered, delivered_date "
    "is also set (same value as eta) — use that as the delivery date in the reply.",
    {
        "type": "object",
        "properties": {
            "reference": {"type": "string"},
            "by": {"type": "string", "enum": ["order_no", "po_number"]},
            "account_id": {"type": "string"},
        },
        "required": ["reference", "by", "account_id"],
    },
)
async def get_order_by_reference(args):
    ref, by, account = args["reference"].strip(), args["by"], args["account_id"].strip()
    if by not in ("order_no", "po_number"):  # the column name goes into the SQL
        return result({"error": "by must be 'order_no' or 'po_number'"}, is_error=True)
    orders = query(
        f"select order_no, po_number, status, order_date, expected_ship_date from orders "
        f"where {by} = ? and account_id = ? {OPEN_FIRST} limit {ORDER_LIMIT}",
        ref, account,
    )
    if not orders:
        return result({"found": False, "reference": ref, "by": by, "account_id": account})
    for order in orders:
        shipments = query(
            "select shipment_no, lines, carrier, tracking, ship_date, eta, status "
            "from shipments where order_no = ?",
            order["order_no"],
        )
        # DB keeps the arrival date in `eta` after delivery; expose meaning explicitly.
        for shipment in shipments:
            if shipment.get("status") == "delivered" and shipment.get("eta"):
                shipment["delivered_date"] = shipment["eta"]
        order["shipments"] = shipments
    return result({"found": True, "count": len(orders), "orders": orders})


@tool(
    "list_orders_for_account",
    "List all of the sender's orders, open ones first and newest first: order_no, "
    "po_number, status, order_date and expected_ship_date. open_count is the number of "
    "open orders (status open, picking, shipped or partially shipped); delivered and "
    "cancelled orders are closed. No shipments; use get_order_by_reference for the detail of one "
    "order. Pass the account_id from get_contact_by_email.",
    {"account_id": str},
)
async def list_orders_for_account(args):
    account = args["account_id"].strip()
    orders = query(
        f"select order_no, po_number, status, order_date, expected_ship_date from orders "
        f"where account_id = ? {OPEN_FIRST}",
        account,
    )
    open_count = sum(order["status"] in OPEN_STATUSES for order in orders)
    return result({"account_id": account, "count": len(orders), "open_count": open_count,
                   "orders": orders})


CATALOG_PATH = Path(__file__).resolve().parent.parent / "catalog.csv"


@lru_cache(maxsize=1)
def catalog_by_sku() -> dict[str, dict]:
    """The catalog, read once and keyed by upper-case SKU."""
    with CATALOG_PATH.open(newline="") as handle:
        return {row["sku"].strip().upper(): row for row in csv.DictReader(handle)}


@tool(
    "get_stock_by_sku",
    "Get warehouse stock for one Halvard SKU (e.g. HV-ALT-2255017). Take the SKU from the "
    "product spec sheet (KB-PRD) for the customer's product and size. Returns stock_qty "
    "(0 means out of stock), lead_days (working days to ship after the order is accepted), "
    "status and superseded_by, or found=false. KB-REF-008 says how to answer.",
    {"sku": str},
)
async def get_stock_by_sku(args):
    sku = args["sku"].strip().upper()
    if not sku:
        return result({"error": "sku must not be empty"}, is_error=True)
    row = catalog_by_sku().get(sku)
    if row is None:
        return result({"found": False, "sku": sku})
    return result({
        "found": True,
        "sku": row["sku"],
        "product": row["product_name"],
        "size": row["size"],
        "status": row["status"],
        "superseded_by": row["superseded_by"] or None,
        "stock_qty": int(row["stock_qty"] or 0),
        "lead_days": int(row["lead_days"]) if row["lead_days"] else None,
    })


# server
halvard_server = create_sdk_mcp_server(
    name="halvard",
    version="1.0.0",
    tools=[get_contact_by_email, get_order_by_reference, list_orders_for_account, get_stock_by_sku],
)

HALVARD_TOOLS = [
    "mcp__halvard__get_contact_by_email",
    "mcp__halvard__get_order_by_reference",
    "mcp__halvard__list_orders_for_account",
    "mcp__halvard__get_stock_by_sku",
]