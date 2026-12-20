from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

SourceType = Literal["android_collector", "operator", "public_reference", "synthetic"]
RatType = Literal["GSM", "UMTS", "LTE", "NR"]


class NetworkInfoIn(BaseModel):
    rat: RatType
    mcc: int = Field(ge=100, le=999)
    mnc: int = Field(ge=0, le=999)
    tac: int | None = Field(default=None, ge=0)
    cell_id: str = Field(min_length=1, max_length=64)
    pci: int | None = Field(default=None, ge=0, le=1007)


class RadioInfoIn(BaseModel):
    rsrp_dbm: float | None = Field(default=None, ge=-156.0, le=-44.0)
    rsrq_db: float | None = Field(default=None, ge=-34.0, le=3.0)
    rssi_dbm: float | None = Field(default=None, ge=-120.0, le=-20.0)
    timing_advance: int | None = Field(default=None, ge=0, le=1282)


class NeighborCellIn(BaseModel):
    cell_id: str = Field(min_length=1, max_length=64)
    pci: int | None = Field(default=None, ge=0, le=1007)
    rsrp_dbm: float | None = Field(default=None, ge=-156.0, le=-44.0)
    rsrq_db: float | None = Field(default=None, ge=-34.0, le=3.0)


class ReferencePositionIn(BaseModel):
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    accuracy_m: float = Field(gt=0.0, le=10000.0)
    source: str = Field(min_length=1, max_length=32)


class ProvenanceIn(BaseModel):
    authorisation_ref: str = Field(min_length=1, max_length=64)
    adapter_version: str = Field(default="1.0", max_length=32)
    schema_version: str = Field(default="1.0", max_length=16)


class MeasurementIn(BaseModel):
    measurement_id: str = Field(min_length=1, max_length=64)
    source_type: SourceType
    device_ref: str = Field(min_length=1, max_length=64)
    timestamp: datetime
    network: NetworkInfoIn
    radio: RadioInfoIn
    neighbors: list[NeighborCellIn] = Field(default_factory=list)
    reference_position: ReferencePositionIn | None = None
    provenance: ProvenanceIn

    @field_validator("device_ref")
    @classmethod
    def forbid_raw_phone_number(cls, v: str) -> str:
        stripped = v.strip()
        if stripped.startswith("+") or stripped.isdigit():
            raise ValueError("device_ref must be a pseudonymous identifier, not a raw phone number.")
        return stripped


class PositionRequestIn(BaseModel):
    device_ref: str = Field(min_length=1, max_length=64)
    authorisation_ref: str = Field(min_length=1, max_length=64)
    method: Literal["cell_id", "weighted_centroid", "multilateration_nls"] = "multilateration_nls"
    purpose: str = Field(default="controlled_research", min_length=1, max_length=128)
    max_age_seconds: int = Field(default=300, ge=1, le=86400)


class PositionResponseOut(BaseModel):
    request_id: str
    status: str
    latitude: float | None
    longitude: float | None
    crs: str
    method: str
    radius_m: float | None
    confidence_level: float | None
    calibration_status: str
    sources: list[str]
    warnings: list[str]
    failure_reason: str | None = None
    algorithm_version: str
    timestamp: datetime
