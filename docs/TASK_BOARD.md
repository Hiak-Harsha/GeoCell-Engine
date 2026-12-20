# Task Board

## Phase 0 — Repository & Feasibility Audit
- [x] Inspect workspace and installed tools
- [x] Initialize `mngre` git repository and monorepo structure
- [x] Create 15 persistent documentation files

## Phase 1 — Foundation
- [x] Create Python 3.13 `.venv`, `pyproject.toml`, and `docker-compose.yml`
- [x] Scaffold FastAPI app with `/api/v1/health` and `/api/v1/ready`
- [x] Implement SQLAlchemy models (Users, Devices, Consents, AuditLogs, CellSites, Measurements, PositionEstimates)
- [x] Implement Identity, Device Registry, Consent & Revocation API + unit/integration tests
- [x] Scaffold React + TypeScript + Vite + MapLibre GL JS config (`apps/web`)
- [x] Add Alembic migrations (`c26b8b90f6f6_initial_schema.py`)
- [ ] Build React dashboard screens

## Phase 2 — Data Acquisition & Canonical Schema
- [x] Canonical measurement schema (`MeasurementIn`) + deterministic synthetic generator
- [x] Data-quality summary pipeline & OpenCelliD CSV public dataset adapter
- [x] Android Kotlin measurement collector app (`apps/android-collector`)
- [x] Operator adapter interface contract (`BLOCKED_BY_EXTERNAL_DEPENDENCY`)

## Phase 3 — Mathematical Positioning Engine
- [x] Geodesic & UTM projection utilities (`pyproj`)
- [x] Cell ID, Weighted Centroid, Log-Distance Path Loss, Nonlinear Least Squares Multilateration
- [x] Unit tests & synthetic verification (`8 passed`)
