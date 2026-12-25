from datetime import datetime
from .models import SyncModel
from .adapters import MockWarehouse, MockCRM
from .drift import detect
from .incremental import changes
from .state import session_factory, SyncState


class DriftError(Exception):
    pass


def _map_row(row: dict, field_map: dict[str, str], primary_key: str) -> dict:
    out = {primary_key: row[primary_key]}
    for src, dst in field_map.items():
        if src in row:
            out[dst] = row[src]
    return out


def run(model: SyncModel, warehouse=None, crm=None) -> dict:
    field = model.incremental_field
    warehouse = warehouse or MockWarehouse(incremental_field=field)
    crm = crm or MockCRM()
    Session = session_factory()
    with Session() as s:
        state = s.get(SyncState, model.name)
        prev_schema = (state.last_schema if state else {}) or {}
        # Older customer_health runs checkpointed last_login_at and lacked updated_at.
        # Start from a full snapshot when the new cursor was absent from that schema.
        since = state.last_incremental_value if state and field and field in prev_schema else None
        rows, schema = warehouse.read(model.source.query, since=since)

        report = detect(prev_schema, schema)
        if report.has_drift and prev_schema:
            if model.on_drift == "fail":
                raise DriftError(
                    f"schema drift on {model.name}: added={report.added}, "
                    f"removed={report.removed}, changed={report.changed_types}"
                )

        last_inc = None
        if field:
            if field not in schema:
                raise DriftError(f"missing incremental column: {field}")
            # Validate before sending. An adapter returning a wider window must not
            # replay stale records or move a successful checkpoint backwards.
            rows, last_inc = changes(rows, field, since)

        mapped = [_map_row(r, model.destination.field_map, model.primary_key) for r in rows]
        if mapped:
            result = crm.write(model.destination.object, model.primary_key, mapped)
            if result["upserted"] != len(mapped):
                raise RuntimeError("incomplete CRM write; checkpoint left unchanged")

        if state:
            state.last_run_at = datetime.utcnow()
            state.last_incremental_value = last_inc
            state.last_schema = schema
        else:
            s.add(SyncState(
                model_name=model.name, last_run_at=datetime.utcnow(),
                last_incremental_value=last_inc, last_schema=schema,
            ))
        s.commit()
    return {
        "model": model.name,
        "rows_read": len(rows),
        "rows_written": len(mapped),
        "drift": report.__dict__ if report.has_drift else None,
    }
