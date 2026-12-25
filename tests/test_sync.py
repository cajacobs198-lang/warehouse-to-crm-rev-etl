from datetime import datetime
from unittest.mock import Mock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from revetl import sync
from revetl.adapters import MockCRM, MockWarehouse
from revetl.models import load_model
from revetl.state import Base, SyncState
from revetl.sync import DriftError, run


@pytest.fixture(autouse=True)
def sessions(monkeypatch):
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine)
    monkeypatch.setattr(sync, "session_factory", lambda: factory)
    yield factory
    engine.dispose()


@pytest.fixture
def model():
    return load_model("models/customer_health.yaml")


def test_sync_writes_mapped_rows(model):
    crm = MockCRM()
    out = run(model, warehouse=MockWarehouse(), crm=crm)
    assert out["rows_read"] == out["rows_written"] == 3
    assert "custom_health_score" in crm.upserts[0]
    assert "health_score" not in crm.upserts[0]
    assert "updated_at" not in crm.upserts[0]


def test_drift_with_fail_setting_raises(model):
    model.on_drift = "fail"
    run(model)
    new_schema = {"id": "varchar", "health_score": "int"}
    warehouse = MockWarehouse(rows=[{"id": "x", "health_score": 1}], schema=new_schema)
    with pytest.raises(DriftError, match="schema drift"):
        run(model, warehouse=warehouse)


def test_billing_change_without_login_reaches_crm_once(model, sessions):
    rows, _ = MockWarehouse().read(model.source.query)
    warehouse = MockWarehouse(rows=rows)
    assert model.incremental_field == "updated_at"
    assert run(model, warehouse)["rows_written"] == 3
    crm = Mock()
    assert run(model, warehouse, crm)["rows_written"] == 0
    crm.write.assert_not_called()
    with sessions() as session:
        cutoff = session.get(SyncState, model.name).last_incremental_value
        assert cutoff == "2026-05-01T09:00:00"

    account = rows[0]
    account.update(mrr_usd=5000, updated_at="2026-05-01T06:00:00-04:00")
    delta, _ = warehouse.read(model.source.query, since=cutoff)
    assert delta == [account]
    crm = MockCRM()
    assert run(model, warehouse, crm)["rows_written"] == 1
    assert crm.upserts == [{"id": "acct_1", "custom_health_score": 87,
                            "last_login_date": "2026-04-28T00:00:00", "mrr": 5000}]
    assert run(model, warehouse, crm)["rows_written"] == 0
    assert run(model, MockWarehouse(rows=[]), crm)["rows_read"] == 0
    with sessions() as session:
        assert session.get(SyncState, model.name).last_incremental_value == "2026-05-01T10:00:00"


def test_incomplete_write_keeps_previous_checkpoint_for_retry(model):
    run(model)
    warehouse = MockWarehouse(rows=[{"id": "x", "updated_at": "2026-05-02T00:00:00"}])
    crm = Mock()
    crm.write.return_value = {"upserted": 0}
    with pytest.raises(RuntimeError, match="incomplete"):
        run(model, warehouse, crm)
    assert run(model, warehouse)["rows_written"] == 1


@pytest.mark.parametrize("bad", [None, "invalid"])
def test_bad_timestamp_is_rejected_before_any_write(model, bad):
    warehouse = MockWarehouse(rows=[{"id": "a", "updated_at": "2026-05-01T00:00:00"},
                                    {"id": "b", "updated_at": bad}])
    crm = Mock()
    with pytest.raises(ValueError):
        run(model, warehouse, crm)
    crm.write.assert_not_called()


def test_legacy_login_checkpoint_triggers_full_refresh_once(model, sessions):
    with sessions.begin() as session:
        session.add(SyncState(model_name=model.name, last_run_at=datetime(2026, 5, 2),
                              last_incremental_value="2026-04-30T00:00:00",
                              last_schema={"id": "varchar", "last_login_at": "timestamp"}))
    assert run(model)["rows_written"] == 3
    assert run(model)["rows_written"] == 0


def test_model_without_incremental_field_still_sends_full_snapshot(model):
    model.incremental_field = None
    assert run(model)["rows_written"] == run(model)["rows_written"] == 3
