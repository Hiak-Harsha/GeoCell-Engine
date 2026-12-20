# Security & Privacy Specification

## Core Principles
1. **Identity-Location Separation:** Phone numbers/device serials are hashed/pseudonymised into `device_ref` before storage in measurement tables and are strictly excluded from ML features.
2. **Purpose-Bound Consent & Immediate Revocation:** Every positioning request validates an active, non-expired, non-revoked `consent_id` and `authorisation_scope`.
3. **RBAC Roles:** `administrator`, `researcher`, `device_owner`, `operator_service`, `auditor`.
4. **Tamper-Evident Audit Logging:** Every enrolment, consent grant/revocation, ingestion, and positioning request writes an append-only audit record.
5. **India DPDP Act 2023 Alignment:** Lawful consent, data minimisation, configurable retention, and verified deletion workflows. Legal review is required before any production deployment.
