<p align="center">
  <img src="docs/assets/hero-banner.svg" alt="GeoCell-Engine (MNGRE) — Mobile Network Geolocation Research Engine" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/Hiak-Harsha/GeoCell-Engine/actions/workflows/ci.yml"><img src="https://github.com/Hiak-Harsha/GeoCell-Engine/actions/workflows/ci.yml/badge.svg" alt="CI Pipeline" /></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.12%2B-0F3D5E?style=flat-square&logo=python&logoColor=white" alt="Python 3.12+" /></a>
  <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/FastAPI-0.115%2B-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" /></a>
  <a href="https://xgboost.readthedocs.io/"><img src="https://img.shields.io/badge/ML-XGBoost%20%7C%20scikit--learn-1E6091?style=flat-square" alt="XGBoost and scikit-learn" /></a>
  <a href="https://kotlinlang.org/"><img src="https://img.shields.io/badge/Android-Kotlin%20Collector-7F52FF?style=flat-square&logo=kotlin&logoColor=white" alt="Android Kotlin Collector" /></a>
  <a href="https://opensource.org/licenses/MIT"><img src="https://img.shields.io/badge/License-MIT-green.svg?style=flat-square" alt="License: MIT" /></a>
</p>

> **Fundamental Principle:** A phone number is an identifier, not a location signal. Identity resolution is strictly separated from consent-based cellular positioning.

**GeoCell-Engine** *(formerly MNGRE — Mobile Network Geolocation Research Engine)* is an extensible, consent-based geospatial intelligence and telecommunications research platform for estimating, calibrating, and visualising mobile-device positions with **statistically valid uncertainty** and **traceable measurement provenance**—without requiring telecom operator core-network APIs (LMF/LCS).

---

<p align="center">
  <img src="docs/assets/pipeline.svg" alt="GeoCell-Engine End-to-End Pipeline" width="100%" />
</p>

---

## Core Research Methodology

1. **Collaborative Crowd-Calibrated Radio Mapping**
   Enrolled consenting Android devices collect paired `(Serving + Neighbour CellInfo, GNSS ground truth)` to calibrate per-cell effective tower centroids and local path-loss exponents ($n_{\text{cell}}$), reducing bias from noisy public cell databases.
2. **Cross-Device Heterogeneity Normalisation**
   Differential signal features ($\Delta\text{RSRP} = \text{RSRP}_{\text{neighbor}} - \text{RSRP}_{\text{serving}}$) and per-device offset estimation allow models trained on one phone model to generalise across heterogeneous Android hardware, verified via **Device Holdout** splits.
3. **Physics-Informed ML Residual Correction + Conformal Uncertainty**
   A mathematical baseline (Weighted Centroid / Calibrated Multilateration) is refined in local projected metres $(\Delta E, \Delta N)$ by ML (**Random Forest / XGBoost**) and wrapped in **Split Conformal Prediction** for calibrated error radii and explicit **abstention** on sparse or out-of-distribution inputs.

---

## Architecture Overview

```mermaid
flowchart LR
    A["Android Collector (Kotlin)<br/>Consent + CellInfo + GNSS"] --> B["FastAPI Ingestion<br/>Schema & Quality Checks"]
    B --> C["Propagation Calibrator<br/>Centroids & Path-Loss (n)"]
    C --> D["Physics Baseline<br/>Weighted Centroid / Multilat"]
    D --> E["ML Residual Model<br/>RF / XGBoost (ΔE, ΔN)"]
    E --> F["Split Conformal Layer<br/>Error Radius & Abstention"]
    F --> G["Web Map Explorer<br/>React + TypeScript + Vite"]
```

---

## Tech Stack

| Layer | Technologies |
| --- | --- |
| **Backend API** | Python 3.12+, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.0, Alembic |
| **Geospatial & Physics** | PyProj (local projected metres), NumPy, SciPy |
| **ML & Uncertainty** | scikit-learn (Random Forest), XGBoost, Split Conformal Prediction |
| **Mobile Collector** | Android (Kotlin) foreground service collecting `CellInfo` + GNSS with explicit consent |
| **Web Frontend** | React, TypeScript, Vite (`apps/web/`) |
| **Security & Auth** | RBAC, JWT (`python-jose`), bcrypt (`passlib`), audit logging, DPDP Act 2023 alignment |
| **Testing & Tooling** | `pytest`, `httpx`, `ruff`, Docker Compose, GitHub Actions CI |

---

## Repository Structure

```text
GeoCell-Engine/
├── apps/
│   ├── android-collector/   # Kotlin Android app for consent-based CellInfo + GNSS capture
│   └── web/                 # React + TypeScript map explorer UI
├── backend/
│   ├── acquisition/         # Synthetic, public OpenCellID & operator adapters
│   ├── api/                 # FastAPI entrypoint (/api/v1/)
│   ├── audit/               # Traceable provenance & audit logging
│   ├── consent/             # Explicit device enrollment & consent lifecycle
│   ├── core/                # Config, database session & ORM models
│   ├── data_quality/        # Measurement validation & outlier filtering
│   ├── evaluation/          # Spatial/temporal/device holdout splits
│   ├── fusion/              # Multi-source position fusion engine
│   ├── geospatial/          # WGS84 ↔ local projected metre transforms (PyProj)
│   ├── identity/            # Auth & RBAC security helpers
│   ├── infrastructure/      # Alembic migrations
│   ├── ml/                  # Differential RF feature engineering & residual training
│   ├── positioning/         # Weighted centroid & multilateration baseline
│   ├── propagation/         # Path-loss modeling & per-cell calibration
│   └── uncertainty/         # Split conformal prediction & abstention logic
├── docs/                    # Full architecture, API, methodology & privacy docs
├── infrastructure/docker/   # Backend & frontend Dockerfiles
├── tests/                   # Unit, integration, failure-mode & ML evaluation suites
├── docker-compose.yml
├── pyproject.toml
└── PROJECT_MASTER.md
```

---

## Quick Start

### 1. Backend Setup

```bash
git clone https://github.com/Hiak-Harsha/GeoCell-Engine.git
cd GeoCell-Engine

python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

pip install -e ".[dev]"
cp .env.example .env
```

### 2. Run API Server

```bash
uvicorn backend.api.main:app --reload
```

Interactive OpenAPI docs will be available at `http://localhost:8000/docs`.

### 3. Run Tests & Linter

```bash
pytest
ruff check .
```

### 4. Web Explorer (Optional)

```bash
cd apps/web
npm install
npm run dev
```

### 5. Docker Compose (Optional)

```bash
docker compose up --build
```

---

## Documentation Index

Start with [PROJECT_MASTER.md](PROJECT_MASTER.md) for the complete index, or jump straight to a specification:

- **Architecture & Decisions:** [ARCHITECTURE.md](docs/ARCHITECTURE.md) · [TECHNICAL_DECISIONS.md](docs/TECHNICAL_DECISIONS.md) · [REQUIREMENTS.md](docs/REQUIREMENTS.md)
- **Data & API:** [DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) · [API_SPECIFICATION.md](docs/API_SPECIFICATION.md)
- **Research & Evaluation:** [RESEARCH_METHODOLOGY.md](docs/RESEARCH_METHODOLOGY.md) · [TESTING_STRATEGY.md](docs/TESTING_STRATEGY.md) · [KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md)
- **Security & Operations:** [SECURITY_AND_PRIVACY.md](docs/SECURITY_AND_PRIVACY.md) · [DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md) · [IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md)

---

## Privacy, Ethics & Compliance

- **Consent-First:** Only explicitly enrolled devices participate in radio-map collection; consent revocation is first-class in `backend/consent/`.
- **DPDP Act 2023 Alignment:** Data minimisation, RBAC access controls, and auditable provenance logs are documented in [SECURITY_AND_PRIVACY.md](docs/SECURITY_AND_PRIVACY.md).
- **No Unauthorised Tracking:** Designed strictly for legitimate geospatial research, calibration, and uncertainty-quantification experiments.

---

## License

MIT License — see [LICENSE](LICENSE) for details.
