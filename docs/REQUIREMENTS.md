# Requirements & Traceability Matrix

## Implementation State Legend
- `IMPLEMENTED`
- `IMPLEMENTED_AND_TESTED`
- `PARTIALLY_IMPLEMENTED`
- `MOCKED`
- `SIMULATED`
- `BLOCKED_BY_EXTERNAL_DEPENDENCY`
- `NOT_IMPLEMENTED`
- `DEFERRED`

## Traceability Matrix

| Req ID | Description | Module | Source Files | Tests | Status | External Deps | Acceptance Criteria |
|---|---|---|---|---|---|---|---|
| FR-01 | Identity, RBAC, Device Registry, Consent & Revocation | `backend/identity`, `backend/consent`, `backend/authorisation` | Planned | Planned | `NOT_IMPLEMENTED` | None | Enrolled device required; revoked consent blocks positioning; audit logged |
| FR-02A | Telecom Operator Adapter (3GPP LCS/LMF/LPP) | `backend/acquisition/operator` | Planned | Planned | `BLOCKED_BY_EXTERNAL_DEPENDENCY` | Operator API & credentials | Interface contract & mock replay harness implemented; marked unavailable |
| FR-02B | Android Kotlin Measurement Collector | `apps/android-collector` | Planned | Planned | `NOT_IMPLEMENTED` | Android Studio / JDK + test phone | Foreground indicator, explicit consent, CellInfo + GNSS upload |
| FR-02C | Public Dataset Adapter (OpenCelliD/OSM) | `backend/acquisition/public` | Planned | Planned | `NOT_IMPLEMENTED` | None | Preserves provenance & license; never treated as live subscriber location |
| FR-02D | Deterministic Synthetic Dataset Adapter | `backend/acquisition/synthetic` | Planned | Planned | `NOT_IMPLEMENTED` | None | Clearly labelled `SIMULATED`; deterministic seed |
| FR-03 | Mathematical Positioning Engine (Cell ID, Weighted Centroid, Multilateration, Path Loss, KF/EKF) | `backend/positioning`, `backend/propagation` | Planned | Planned | `NOT_IMPLEMENTED` | None | Unit tested against synthetic ground truth; explicit failure states |
| FR-04 | ML Research Engine (LR, RF, XGBoost, Residual Correction, Spatial/Temporal/Device Holdouts) | `backend/ml`, `backend/experiments` | Planned | Planned | `NOT_IMPLEMENTED` | Real/synthetic dataset | Outperforms baseline on held-out spatial/temporal splits without leakage |
| FR-05 | Position Fusion & Uncertainty Calibration Engine | `backend/fusion`, `backend/uncertainty` | Planned | Planned | `NOT_IMPLEMENTED` | None | Conflict detection, freshness check, calibrated coverage / abstention |
| FR-06 | Geospatial Dashboard (10 Screens, React + TS + MapLibre GL JS) | `apps/web` | Planned | Planned | `NOT_IMPLEMENTED` | Backend API | Real backend state; no hardcoded metrics or dead controls |
| NFR-01 | Security, Privacy & Audit (DPDP Act 2023 alignment, pseudonymisation) | `backend/audit`, `backend/core` | Planned | Planned | `NOT_IMPLEMENTED` | Legal review for prod | Phone numbers excluded from ML; immutable audit trail |
