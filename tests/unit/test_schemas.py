from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from backend.acquisition.schemas import MeasurementIn


def test_measurement_schema_rejects_raw_phone_number():
    with pytest.raises(ValidationError):
        MeasurementIn(
            measurement_id="m-001",
            source_type="android_collector",
            device_ref="+919876543210",
            timestamp=datetime.now(UTC),
            network={"rat": "LTE", "mcc": 404, "mnc": 10, "cell_id": "C1"},
            radio={"rsrp_dbm": -95.0},
            provenance={"authorisation_ref": "auth-001"},
        )


def test_measurement_schema_preserves_null_radio_fields():
    m = MeasurementIn(
        measurement_id="m-002",
        source_type="android_collector",
        device_ref="dev-abc123",
        timestamp=datetime.now(UTC),
        network={"rat": "LTE", "mcc": 404, "mnc": 10, "cell_id": "C1"},
        radio={"rsrp_dbm": -95.0, "timing_advance": None},
        provenance={"authorisation_ref": "auth-001"},
    )
    assert m.radio.timing_advance is None
    assert m.radio.rssi_dbm is None
