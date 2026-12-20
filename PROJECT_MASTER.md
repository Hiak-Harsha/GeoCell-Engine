# MNGRE — Mobile Network Geolocation Research Engine

**Status:** Phase 1 — Foundation & Core Positioning Engine  
**Classification:** Research-grade Telecommunications, Geospatial Intelligence, Machine Learning, and Full-Stack Platform  
**Repository:** `C:\Users\madha\Workspace\03_Development_Projects\mngre`

---

## Core Mission & Scientific Breakthrough

MNGRE estimates, validates, and visualises mobile-device geographical positions with **calibrated uncertainty** and **traceable measurement provenance**.

> **Fundamental Principle:** A phone number is an identifier, not a location signal. Identity resolution is strictly separated from location estimation.

### Our Research Breakthrough (No Operator Access Required)
Because telecom operator core-network APIs (LMF/LCS) are not accessible to independent researchers, MNGRE pioneers a **three-part consent-based methodology** using enrolled Android test devices and public cell reference data:

1. **Collaborative Crowd-Calibrated Radio Mapping:** Enrolled consenting devices collect paired `(Serving + Neighbour CellInfo, GNSS ground truth)` to calibrate per-cell effective tower centroids and local path-loss exponents $n_{\text{cell}}$ rather than relying blindly on noisy crowdsourced centroids.
2. **Cross-Device Heterogeneity Normalisation:** Differential RSRP/RSRQ features ($\Delta\text{RSRP} = \text{RSRP}_{\text{neighbor}} - \text{RSRP}_{\text{serving}}$) and per-device offset estimation allow models trained on one phone model to generalise across friends' heterogeneous Android devices (verified via **Device Holdout**).
3. **Physics-Informed ML Residual Correction + Conformal Uncertainty:** A mathematical baseline (Weighted Centroid / Calibrated Multilateration) is corrected in local projected metres $(\Delta E, \Delta N)$ by ML (Random Forest / XGBoost) and wrapped in **Split Conformal Prediction** to provide statistically valid error radii and explicit **abstention** on out-of-distribution/sparse inputs.

---

## Persistent Project Documentation Index

1. [PROJECT_MASTER.md](PROJECT_MASTER.md) (this file)
2. [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md) — Functional/non-functional requirements & traceability matrix
3. [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — Modular monolith architecture & data flow
4. [docs/TECHNICAL_DECISIONS.md](docs/TECHNICAL_DECISIONS.md) — ADRs and rationale
5. [docs/IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md) — Honest feature state registry
6. [docs/TASK_BOARD.md](docs/TASK_BOARD.md) — Active sprint & backlog
7. [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) — Canonical measurement schema
8. [docs/API_SPECIFICATION.md](docs/API_SPECIFICATION.md) — `/api/v1/` contract
9. [docs/SECURITY_AND_PRIVACY.md](docs/SECURITY_AND_PRIVACY.md) — RBAC, consent, DPDP Act 2023 alignment
10. [docs/TESTING_STRATEGY.md](docs/TESTING_STRATEGY.md) — Unit, integration, E2E, failure, and research tests
11. [docs/RESEARCH_METHODOLOGY.md](docs/RESEARCH_METHODOLOGY.md) — RQ1–RQ5, holdouts, anti-leakage protocol
12. [docs/INTEGRATION_BLOCKERS.md](docs/INTEGRATION_BLOCKERS.md) — External dependencies (Operator, JDK, Docker daemon)
13. [docs/DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md) — Docker Compose & production guidance
14. [docs/CHANGELOG.md](docs/CHANGELOG.md) — Versioned change history
15. [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) — Explicit technical & legal boundaries
