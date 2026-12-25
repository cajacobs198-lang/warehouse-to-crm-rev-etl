"""Timestamp checkpoints for the offline sync and its warehouse fixture."""
from datetime import datetime, timezone


def utc(value: str | datetime) -> datetime:
    """Compare instants in UTC. The fixture's timezone-free timestamps are UTC."""
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if not isinstance(value, datetime):
        raise ValueError("expected a non-null incremental timestamp")
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def changes(rows: list[dict], field: str, since: str | None) -> tuple[list[dict], str | None]:
    cutoff = utc(since) if since is not None else None
    latest = cutoff
    selected = []
    for row in rows:
        stamp = utc(row.get(field))
        if cutoff is None or stamp > cutoff:
            selected.append(row)
            if latest is None or stamp > latest:
                latest = stamp
    return selected, latest.isoformat() if latest is not None else None
