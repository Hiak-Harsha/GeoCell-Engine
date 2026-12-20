# Canonical Data Dictionary

All adapters produce the canonical measurement schema (`schema_version = "1.0"`).

| Field | Type | Constraints / Units | Notes |
|---|---|---|---|
| `measurement_id` | UUID | Required | Unique measurement identifier |
| `source_type` | Enum | `android_collector`, `operator`, `public_reference`, `synthetic` | Must never mix `synthetic` into real data |
| `device_ref` | String | Pseudonymous ID | Never a raw phone number |
| `timestamp` | ISO-8601 UTC | Required | Original measurement timestamp |
| `network.rat` | Enum | `GSM`, `UMTS`, `LTE`, `NR` | Radio Access Technology |
| `network.mcc` | Int | 100–999 | Mobile Country Code |
| `network.mnc` | Int | 0–999 | Mobile Network Code |
| `network.tac` | Int / Null | >= 0 | Tracking/Location Area Code |
| `network.cell_id` | String | Required | Cell identity |
| `network.pci` | Int / Null | 0–1007 | Physical Cell Identity |
| `radio.rsrp_dbm` | Float / Null | -156 to -44 dBm | Missing must stay `null`, never `0` |
| `radio.rsrq_db` | Float / Null | -34 to 3 dB | Reference Signal Received Quality |
| `radio.rssi_dbm` | Float / Null | -120 to -20 dBm | Received Signal Strength Indicator |
| `radio.timing_advance` | Int / Null | >= 0 | LTE/NR Timing Advance |
| `neighbors` | List | Optional | Neighbouring cell observations |
| `reference_position` | Object / Null | `latitude` [-90,90], `longitude` [-180,180], `accuracy_m` > 0 | GNSS ground truth when available |
| `provenance.authorisation_ref` | String | Required | Linked consent/contract scope |
