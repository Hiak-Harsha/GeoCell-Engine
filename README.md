# MNGRE — Mobile Network Geolocation Research Engine

An extensible, consent-based geospatial intelligence and telecommunications research platform for estimating, calibrating, and visualising mobile-device positions with statistically valid uncertainty and traceable measurement provenance.

---

## Core Methodology

1. **Collaborative Crowd-Calibrated Radio Mapping:** Enrolled consenting Android devices collect paired `(Serving + Neighbour CellInfo, GNSS ground truth)` to calibrate per-cell effective tower centroids and local path-loss exponents.
2. **Cross-Device Heterogeneity Normalisation:** Differential RSRP/RSRQ features and per-device offset estimation enable models trained on one device to generalise across heterogeneous Android hardware.
3. **Physics-Informed ML Residual Correction + Conformal Uncertainty:** A weighted centroid / calibrated multilateration baseline is refined in local projected metres by ML (Random Forest / XGBoost) and wrapped in Split Conformal Prediction for calibrated error radii and explicit abstention on sparse inputs.

---

## Tech Stack

- **Backend:** Python 3.12+, FastAPI, Uvicorn, SQLAlchemy, Alembic, Pydantic
- **Geospatial & ML:** PyProj, NumPy, SciPy, scikit-learn, XGBoost
- **Testing & Linting:** `pytest`, `httpx`, `ruff`
- **Infrastructure:** Docker Compose (`docker-compose.yml`), `.env.example`

---

## Quick Start

```bash
# Install package & dev dependencies
pip install -e ".[dev]"

# Run tests & linter
pytest
ruff check .
```

---

## Documentation

See [PROJECT_MASTER.md](PROJECT_MASTER.md) for the full documentation index, including architecture (`docs/ARCHITECTURE.md`), API specification (`docs/API_SPECIFICATION.md`), research methodology (`docs/RESEARCH_METHODOLOGY.md`), security & privacy (`docs/SECURITY_AND_PRIVACY.md`), and deployment (`docs/DEPLOYMENT_GUIDE.md`).

---

## License

MIT License — see [LICENSE](LICENSE) for details.
