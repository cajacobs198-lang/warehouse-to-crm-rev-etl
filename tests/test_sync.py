import os
os.environ["DATABASE_URL"] = "sqlite:///./test_sync.db"

from revetl.models import load_model
from revetl.sync import run, DriftError
from revetl.adapters import MockWarehouse, MockCRM


def test_sync_writes_mapped_rows():
    m = load_model("models/customer_health.yaml")
    crm = MockCRM()
    out = run(m, warehouse=MockWarehouse(), crm=crm)
    assert out["rows_read"] == 3
    assert out["rows_written"] == 3
    # field_map applied
    assert "custom_health_score" in crm.upserts[0]
    assert "health_score" not in crm.upserts[0]


def test_drift_with_fail_setting_raises(tmp_path):
    # First sync: load baseline schema.
    m = load_model("models/customer_health.yaml")
    m.on_drift = "fail"
    run(m, warehouse=MockWarehouse(), crm=MockCRM())
    # Second sync with a different schema -> drift should fail.
    new_schema = {"id": "varchar", "health_score": "int"}  # missing 2 cols
    new_rows = [{"id": "x", "health_score": 1}]
    try:
        run(m, warehouse=MockWarehouse(rows=new_rows, schema=new_schema), crm=MockCRM())
    except DriftError:
        return
    raise AssertionError("expected DriftError")
