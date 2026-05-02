from pathlib import Path
from typing import Literal
import yaml
from pydantic import BaseModel, Field, field_validator


class Source(BaseModel):
    warehouse: Literal["snowflake", "bigquery", "postgres", "mock"]
    query: str


class Destination(BaseModel):
    crm: Literal["hubspot", "salesforce", "mock"]
    object: str
    field_map: dict[str, str] = Field(default_factory=dict)


class SyncModel(BaseModel):
    name: str
    source: Source
    destination: Destination
    incremental_field: str | None = None
    primary_key: str = "id"
    batch_size: int = 100
    on_drift: Literal["warn", "fail"] = "warn"

    @field_validator("name")
    @classmethod
    def _slug(cls, v: str) -> str:
        if not v.replace("_", "").replace("-", "").isalnum():
            raise ValueError("name must be alphanumeric/underscore/hyphen")
        return v


def load_model(path: str | Path) -> SyncModel:
    raw = yaml.safe_load(Path(path).read_text())
    return SyncModel.model_validate(raw)
