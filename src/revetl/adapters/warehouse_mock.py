from datetime import datetime


class MockWarehouse:
    """Returns a fixed set of customer_health rows so the engine can run end-to-end."""
    name = "mock"

    def __init__(self, rows: list[dict] | None = None, schema: dict[str, str] | None = None):
        self._rows = rows or [
            {"id": "acct_1", "health_score": 87, "last_login_at": datetime(2026, 4, 28).isoformat(), "mrr_usd": 4500},
            {"id": "acct_2", "health_score": 42, "last_login_at": datetime(2026, 4, 12).isoformat(), "mrr_usd": 9000},
            {"id": "acct_3", "health_score": 71, "last_login_at": datetime(2026, 4, 30).isoformat(), "mrr_usd": 2200},
        ]
        self._schema = schema or {"id": "varchar", "health_score": "int", "last_login_at": "timestamp", "mrr_usd": "int"}

    def read(self, query: str, since: str | None = None) -> tuple[list[dict], dict[str, str]]:
        return self._rows, self._schema
