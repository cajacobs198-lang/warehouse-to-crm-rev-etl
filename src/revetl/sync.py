from datetime import datetime
from .models import SyncModel
from .adapters import MockWarehouse, MockCRM
from .drift import detect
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
    warehouse = warehouse or MockWarehouse()
    crm = crm or MockCRM()
    Session = session_factory()
    with Session() as s:
        state = s.get(SyncState, model.name)
        since = state.last_incremental_value if state else None
        rows, schema = warehouse.read(model.source.query, since=since)

        prev_schema = (state.last_schema if state else {}) or {}
        report = detect(prev_schema, schema)
        if report.has_drift and prev_schema:
            if model.on_drift == "fail":
                raise DriftError(
                    f"schema drift on {model.name}: added={report.added}, "
                    f"removed={report.removed}, changed={report.changed_types}"
                )

        mapped = [_map_row(r, model.destination.field_map, model.primary_key) for r in rows]
        # batch_size loop omitted for brevity; mock CRM accepts a single batch
        result = crm.write(model.destination.object, model.primary_key, mapped)

        last_inc = max((r.get(model.incremental_field) for r in rows if r.get(model.incremental_field)), default=since)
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
        "rows_written": result["upserted"],
        "drift": report.__dict__ if report.has_drift else None,
    }
