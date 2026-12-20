# Testing Strategy

## Four Testing Layers
1. **Unit Tests (`tests/unit`):** Geodesic/UTM math, Cell ID, Weighted Centroid, Multilateration, Path-Loss models, schema validation, RBAC/consent guards.
2. **Integration Tests (`tests/integration`):** FastAPI endpoints + DB persistence, idempotent ingestion, consent revocation blocking positioning, audit logging.
3. **End-to-End & Failure Tests:** Enrol -> Consent -> Ingest -> Estimate -> Inspect Audit -> Revoke -> Reject; stale data, missing neighbors, degenerate tower geometry, GNSS/cellular conflict.
4. **Research Validation (`tests/evaluation`):** Spatial, temporal, and device holdouts; empirical uncertainty coverage.
