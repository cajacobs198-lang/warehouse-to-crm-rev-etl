from revetl.drift import detect


def test_no_drift_for_identical_schemas():
    r = detect({"a": "int"}, {"a": "int"})
    assert not r.has_drift


def test_added_column_detected():
    r = detect({"a": "int"}, {"a": "int", "b": "varchar"})
    assert r.added == ["b"]
    assert r.has_drift


def test_removed_column_detected():
    r = detect({"a": "int", "b": "varchar"}, {"a": "int"})
    assert r.removed == ["b"]


def test_changed_type_detected():
    r = detect({"a": "int"}, {"a": "bigint"})
    assert r.changed_types == {"a": ("int", "bigint")}
