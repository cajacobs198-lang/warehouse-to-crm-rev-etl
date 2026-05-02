import pytest
from revetl.models import load_model, SyncModel


def test_load_valid_model(tmp_path):
    p = tmp_path / "m.yaml"
    p.write_text("""
name: my_sync
source:
  warehouse: mock
  query: select 1 as id
destination:
  crm: mock
  object: companies
  field_map: {a: b}
""")
    m = load_model(p)
    assert isinstance(m, SyncModel)
    assert m.name == "my_sync"
    assert m.batch_size == 100  # default


def test_invalid_name_rejected(tmp_path):
    p = tmp_path / "m.yaml"
    p.write_text("""
name: bad name!
source: {warehouse: mock, query: x}
destination: {crm: mock, object: x}
""")
    with pytest.raises(Exception):
        load_model(p)
