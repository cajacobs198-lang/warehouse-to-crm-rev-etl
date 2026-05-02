from dataclasses import dataclass


@dataclass
class DriftReport:
    added: list[str]
    removed: list[str]
    changed_types: dict[str, tuple[str, str]]

    @property
    def has_drift(self) -> bool:
        return bool(self.added or self.removed or self.changed_types)


def detect(prev_schema: dict[str, str], curr_schema: dict[str, str]) -> DriftReport:
    """Compare {column_name: type} dicts. Pure function; no I/O."""
    prev_keys = set(prev_schema.keys())
    curr_keys = set(curr_schema.keys())
    added = sorted(curr_keys - prev_keys)
    removed = sorted(prev_keys - curr_keys)
    changed = {
        c: (prev_schema[c], curr_schema[c])
        for c in (prev_keys & curr_keys)
        if prev_schema[c] != curr_schema[c]
    }
    return DriftReport(added=added, removed=removed, changed_types=changed)
