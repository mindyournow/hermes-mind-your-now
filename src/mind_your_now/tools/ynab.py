"""myn_ynab: YNAB budget, transaction, schedule, and analytics reads.

Read-only (MIN-1169): the MYN backend refuses every YNAB write to an API key, so changes to YNAB are made in
the Mind Your Now app.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ..client import MynApiClient
from ..schemas import action_schema
from ..tools import register_myn_tool, tool_error, tool_result


ACTIONS = [
    "budget_overview",
    "category_balance",
    "list_categories",
    "list_budgets",
    "account_balances",
    "goal_progress",
    "budget_months",
    "search_payees",
    "list_transactions",
    "scheduled_transactions",
    "subscriptions",
    "upcoming_bills",
    "spending_insights",
    "payee_analysis",
    "spending_trends",
    "net_worth",
    "debt_tracking",
    "connection_status",
]
MILLIUNIT_FIELDS = {
    "readyToAssign",
    "totalIncome",
    "totalBudgeted",
    "totalActivity",
    "balance",
    "budgeted",
    "activity",
    "clearedBalance",
    "unclearedBalance",
    "goalTarget",
    "goalUnderFunded",
    "goalOverFunded",
    "goalOverallFunded",
    "goalOverallLeft",
    "amount",
    "total",
    "totalSpending",
    "monthlyTotal",
    "annualTotal",
    "amountMilliunits",
    "totalSpent",
    "monthlyAverage",
}

YNAB_SCHEMA = action_schema(
    ACTIONS,
    {
        "categoryName": {"type": "string"},
        "payeeName": {"type": "string"},
        "query": {"type": "string", "description": "Payee name to search for (alias for payeeName)"},
        "date": {"type": "string"},
        "sinceDate": {
            "type": "string",
            "description": "Required start date for list_transactions to bound the upstream query (YYYY-MM-DD)",
        },
        "untilDate": {"type": "string", "description": "End date for transaction query, strongly preferred to narrow results (YYYY-MM-DD)"},
        "months": {"type": "number"},
        "days": {"type": "number"},
        "limit": {
            "type": "integer",
            "minimum": 1,
            "description": "Maximum matching records to return (client-side truncation)",
        },
    },
)


def _format_dollars(milliunits: int | float) -> str:
    dollars = milliunits / 1000
    formatted = f"{abs(dollars):,.2f}"
    return f"-${formatted}" if dollars < 0 else f"${formatted}"


def _convert_milliunits(value: Any) -> Any:
    if isinstance(value, list):
        return [_convert_milliunits(item) for item in value]
    if isinstance(value, dict):
        return {
            key: _format_dollars(item)
            if key in MILLIUNIT_FIELDS and isinstance(item, (int, float))
            else _convert_milliunits(item)
            for key, item in value.items()
        }
    return value


def execute_ynab(client: MynApiClient, **input_data: Any) -> str:
    action = input_data.get("action")
    direct_gets = {
        "budget_overview": ("/api/v1/ynab/budget/overview", True),
        "list_categories": ("/api/v1/ynab/budget/categories", True),
        "list_budgets": ("/api/v1/ynab/budget/budgets", True),
        "account_balances": ("/api/v1/ynab/budget/accounts", True),
        "goal_progress": ("/api/v1/ynab/budget/categories", True),
        "budget_months": ("/api/v1/ynab/budget/months", True),
        "scheduled_transactions": ("/api/v1/ynab/scheduled-transactions", True),
        "subscriptions": ("/api/v1/ynab/subscriptions", True),
        "net_worth": ("/api/v1/ynab/analytics/net-worth", True),
        "debt_tracking": ("/api/v1/ynab/analytics/debt", True),
        "connection_status": ("/api/v1/ynab/status", False),
    }
    if action in direct_gets:
        path, convert = direct_gets[action]
        data = client.get(path)
        return tool_result(_convert_milliunits(data) if convert else data)

    if action == "category_balance":
        name = input_data.get("categoryName")
        if not name:
            return tool_error("categoryName is required for category_balance action")
        data = client.get(
            "/api/v1/ynab/budget/categories/search", params={"query": name}
        )
        return tool_result(_convert_milliunits(data))

    if action == "search_payees":
        query = input_data.get("payeeName") or input_data.get("query")
        if not query:
            return tool_error("payeeName (or query) is required for search_payees action")
        from ..tools import truncate
        data = client.get(
            "/api/v1/ynab/budget/payees/search",
            params={"query": query},
        )
        if input_data.get("limit"):
            data = truncate(data, "payees", int(input_data["limit"]))
        return tool_result(data)

    if action == "list_transactions":
        since_date = input_data.get("sinceDate") or input_data.get("date")
        if not since_date:
            return tool_error(
                "sinceDate is required for list_transactions so the upstream YNAB read is bounded"
            )
        params = {"sinceDate": since_date}
        data = _convert_milliunits(
            client.get("/api/v1/ynab/transactions", params=params)
        )
        # Filter by untilDate client-side (API doesn't honor it)
        until_date = input_data.get("untilDate")
        if until_date and isinstance(data, dict) and isinstance(data.get("transactions"), list):
            data["transactions"] = [
                t for t in data["transactions"]
                if t.get("date", "") <= until_date
            ]
        # Apply limit and truncation
        from ..tools import truncate
        if input_data.get("limit"):
            data = truncate(data, "transactions", int(input_data["limit"]))
        return tool_result(data)

    analytics = {
        "upcoming_bills": ("/api/v1/ynab/scheduled", {"days": input_data.get("days") or 7}),
        "spending_insights": (
            "/api/v1/ynab/analytics/spending",
            {
                "months": input_data.get("months") or 3,
                **(
                    {"category": input_data["categoryName"]}
                    if input_data.get("categoryName")
                    else {}
                ),
            },
        ),
        "payee_analysis": (
            "/api/v1/ynab/analytics/payees",
            {"months": input_data.get("months") or 3},
        ),
        "spending_trends": (
            "/api/v1/ynab/analytics/trends",
            {"months": input_data.get("months") or 6},
        ),
    }
    if action in analytics:
        path, params = analytics[action]
        return tool_result(_convert_milliunits(client.get(path, params=params)))

    return tool_error(f"Unknown action: {action}")


def register_ynab_tool(
    ctx: Any,
    client: MynApiClient,
    check_fn: Callable[[], bool],
) -> None:
    register_myn_tool(
        ctx,
        name="myn_ynab",
        schema=YNAB_SCHEMA,
        handler=lambda **kwargs: execute_ynab(client, **kwargs),
        check_fn=check_fn,
        description=(
            "YNAB budget reads (read-only): budget, categories, accounts, transactions list, "
            "scheduled transactions, subscriptions, analytics, and connection status. Amounts "
            "use dollars; categories are matched by name. This tool cannot change YNAB; the "
            "user changes budgets, transactions and categories in the Mind Your Now app."
        ),
        emoji="💰",
    )
