# System Architecture — MNGRE

## Architectural Style
Modular Monolith in Python (`FastAPI`) + PostgreSQL/PostGIS + React/TypeScript frontend + native Kotlin Android collector. External providers are isolated behind adapter interfaces.

## Layer Responsibilities
- **Presentation (`apps/web`):** React + TypeScript + Vite + Tailwind + MapLibre GL JS + TanStack Query.
- **API (`backend/api`):** Versioned `/api/v1/` REST endpoints, Pydantic validation, RBAC & scope enforcement, correlation IDs.
- **Identity & Governance (`backend/identity`, `backend/devices`, `backend/consent`, `backend/authorisation`, `backend/audit`):** Pseudonymous device refs, purpose-scoped consent, immediate revocation, tamper-evident audit logs.
- **Acquisition (`backend/acquisition`):** Adapter A (Operator contract), Adapter B (Android collector ingestion), Adapter C (Public datasets), Adapter D (Deterministic synthetic).
- **Scientific Core (`backend/positioning`, `backend/propagation`, `backend/geospatial`, `backend/ml`, `backend/fusion`, `backend/uncertainty`):** Independent of frontend and specific operators. Uses local projected CRS (UTM) for metric math and `EPSG:4326` for storage/API.
- **Storage (`infrastructure/database`):** PostgreSQL + PostGIS (`GEOGRAPHY(POINT, 4326)`), Alembic migrations.
