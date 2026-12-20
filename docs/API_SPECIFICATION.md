# API Specification (`/api/v1/`)

All endpoints return structured JSON errors and include request correlation IDs (`X-Request-ID`).

| Endpoint | Method | Purpose | Auth / Scope |
|---|---|---|---|
| `/api/v1/health` | GET | Liveness check | Public |
| `/api/v1/ready` | GET | Readiness check (DB connectivity) | Public |
| `/api/v1/auth/token` | POST | Issue JWT access token | Credentials |
| `/api/v1/devices/enroll` | POST | Enrol authorised test device | `devices:write` |
| `/api/v1/devices` | GET | List enrolled devices (pseudonymous) | `devices:read` |
| `/api/v1/consents` | POST / GET | Grant or inspect consent | `consent:manage` |
| `/api/v1/consents/{id}/revoke` | POST | Immediately revoke consent | `consent:manage` |
| `/api/v1/measurements` | POST / GET | Idempotent measurement ingestion & query | `measurements:write/read` |
| `/api/v1/position/estimate` | POST | Run positioning & return uncertainty | `positioning:execute` |
| `/api/v1/position/{id}` | GET | Retrieve estimate & provenance | `positioning:read` |
| `/api/v1/experiments` | POST / GET | Create & inspect experiments | `experiments:manage` |
| `/api/v1/models` | GET | List registered ML models | `models:read` |
| `/api/v1/evaluation` | POST | Run spatial/temporal/device evaluation | `evaluation:execute` |
| `/api/v1/audit` | GET | Inspect immutable audit logs | `audit:read` |
