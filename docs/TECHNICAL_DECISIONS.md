# Technical Decisions (ADRs)

## ADR-001: Modular Monolith over Microservices
- **Decision:** Start with a FastAPI modular monolith (`backend/*` packages) rather than microservices/Kubernetes.
- **Rationale:** Reduces operational overhead for an individual researcher while preserving strict module boundaries.

## ADR-002: Strict Separation of Identity and Location
- **Decision:** Phone numbers and PII live only in the identity/device registry and are never stored in measurement or ML training tables; all downstream modules use `pseudonymous_device_ref`.
- **Rationale:** Enforces privacy by design (India DPDP Act 2023 alignment) and prevents identifier leakage into ML models.

## ADR-003: Collaborative Crowd-Calibrated Radio Mapping + Conformal Uncertainty
- **Decision:** Because no telecom operator access is available, MNGRE uses enrolled consenting Android devices to calibrate local per-cell path-loss parameters and train cross-device differential RSRP residual-correction models with Split Conformal Prediction.
- **Rationale:** Overcomes uncalibrated OpenCelliD centroids and device-to-device RSRP variance while providing statistically valid uncertainty radii.

## ADR-004: Local Projected CRS (UTM) for Mathematical Positioning
- **Decision:** Convert `EPSG:4326` (lat/lon) to local metric UTM coordinates via `pyproj` before computing centroids, multilateration, and ML residuals, then project back to `EPSG:4326`.
- **Rationale:** Averaging or minimising Euclidean residuals directly in degrees introduces latitude-dependent distortion.

## ADR-005: Python 3.13 Virtual Environment + Docker Compose
- **Decision:** Use `C:\Users\madha\miniforge3\python.exe` (3.13.13) for local `.venv` and Docker Compose for PostgreSQL/PostGIS deployment.
- **Rationale:** System Python 3.14.3 is too new for some scientific/geospatial binary wheels on Windows.
