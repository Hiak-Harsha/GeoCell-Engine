# Changelog

## [0.5.0] - 2026-12-04 (Phase 7 Hardening & Live Device Validation)
- Connected physical Android phone wirelessly (`192.168.31.192`) to FastAPI backend (`0.0.0.0:8000`) and verified live LTE + GNSS measurement ingestion (`11` records in `mngre_dev.db`).
- Added `tests/integration/test_failure_modes.py` covering non-enrolled devices, purpose mismatch, stale measurements, insufficient cell geometry, and expired consent.
- Verified full regression: `ruff` (0 errors), `pytest` (19 passed), and `apps/web` `tsc -b && vite build`.

## [0.4.0] - 2026-12-04 (Phases 5 & 6 Complete)
- Implemented Split Conformal Prediction (`backend/uncertainty/conformal.py`) with empirical coverage & abstention.
- Implemented inverse-variance UTM fusion, conflict detection, freshness filtering, and 2D Kalman tracker with Mahalanobis gating (`backend/fusion/engine.py`).
- Added `POST /api/v1/position/fuse` endpoint and 4 unit tests in `tests/unit/test_phase5_fusion_uncertainty.py`.
- Built React + TypeScript + MapLibre GL JS + Recharts research dashboard (`apps/web/src/App.tsx`, `MapExplorer.tsx`, `api/client.ts`) and verified `tsc -b && vite build`.
- Added GitHub Actions CI workflow (`.github/workflows/ci.yml`).
- Verified `ruff check backend tests` (0 errors) and `pytest -v` (18 passed).

## [0.3.0] - 2026-12-04 (Phase 4 Complete)
- Implemented crowd-calibrated log-distance path-loss fitting (`backend/propagation/calibrator.py`).
- Implemented leak-free cross-device differential RSRP feature engineering (`backend/ml/features.py`).
- Implemented Linear Regression, Random Forest, and XGBoost residual-correction models (`backend/ml/trainer.py`).
- Implemented temporal, spatial, and device holdout splits + geodesic error metrics (`backend/evaluation/splits.py`).
- Added `POST /api/v1/experiments/ml-benchmark` endpoint and verified with 14/14 passing tests.

## [0.2.0] - 2026-12-04 (Phase 2 Complete)
- Added Alembic configuration and initial schema migration (`c26b8b90f6f6_initial_schema.py`).
- Implemented data-quality reporting pipeline (`backend/data_quality/pipeline.py`) and `/api/v1/data-quality`.
- Implemented OpenCelliD CSV public dataset adapter (`backend/acquisition/public_opencellid.py`) and `/api/v1/cells/import-opencellid`.
- Implemented `OperatorPositioningAdapter` contract & `UnavailableOperatorAdapter` (`BLOCKED_BY_EXTERNAL_DEPENDENCY`).
- Scaffolded native Kotlin Android measurement collector (`apps/android-collector`) with foreground service, explicit consent, `TelephonyManager` + GNSS capture, modem diagnostics, and offline sync queue.
- Verified with `ruff` (0 errors) and `pytest` (11 passed).

## [0.1.0] - 2026-12-04
- Initialized MNGRE monorepo structure, 15 persistent docs, Identity/Consent/Audit, Canonical Schemas, and Mathematical Positioning Engine.
