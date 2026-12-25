from ..incremental import changes


class MockWarehouse:
    """Customer-health fixtures. Apply the timestamp filter without executing SQL."""
    name = "mock"

    def __init__(self, rows: list[dict] | None = None, schema: dict[str, str] | None = None,
                 *, incremental_field: str | None = "updated_at"):
        self.incremental_field = incremental_field
        self._rows = rows if rows is not None else [
            {"id": "acct_1", "health_score": 87, "last_login_at": "2026-04-28T00:00:00",
             "mrr_usd": 4500, "updated_at": "2026-04-29T12:00:00"},
            {"id": "acct_2", "health_score": 42, "last_login_at": "2026-04-12T00:00:00",
             "mrr_usd": 9000, "updated_at": "2026-05-01T09:00:00"},
            {"id": "acct_3", "health_score": 71, "last_login_at": "2026-04-30T00:00:00",
             "mrr_usd": 2200, "updated_at": "2026-04-30T16:00:00"},
        ]
        self._schema = schema if schema is not None else {
            "id": "varchar", "health_score": "int", "last_login_at": "timestamp",
            "mrr_usd": "int", "updated_at": "timestamp",
        }

    def read(self, query: str, since: str | None = None) -> tuple[list[dict], dict[str, str]]:
        rows = self._rows
        # Let the sync's drift policy handle a removed column before reading its values.
        if since is not None and self.incremental_field in self._schema:
            rows, _ = changes(rows, self.incremental_field, since)
        return rows, self._schema
