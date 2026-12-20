from abc import ABC, abstractmethod
from dataclasses import dataclass

from backend.positioning.engine import PositionEstimate


@dataclass(frozen=True)
class OperatorIntegrationReport:
    """Honest status report for telecom operator positioning integration."""

    provider_name: str
    status: str  # BLOCKED_BY_EXTERNAL_DEPENDENCY | TEST_ENV | VERIFIED
    supported_interfaces: tuple[str, ...]
    missing_capabilities: tuple[str, ...]
    notes: str


class OperatorPositioningAdapter(ABC):
    """Provider-independent contract for authorised 3GPP LCS/LMF/LPP positioning."""

    @abstractmethod
    def integration_report(self) -> OperatorIntegrationReport:
        """Return documented integration status and capabilities."""

    @abstractmethod
    def request_network_position(
        self, *, device_ref: str, authorisation_ref: str, purpose: str
    ) -> PositionEstimate:
        """Request an operator-derived position estimate under active authorisation."""


class UnavailableOperatorAdapter(OperatorPositioningAdapter):
    """Explicit placeholder when no telecom operator credentials/APIs exist."""

    def integration_report(self) -> OperatorIntegrationReport:
        return OperatorIntegrationReport(
            provider_name="none_configured",
            status="BLOCKED_BY_EXTERNAL_DEPENDENCY",
            supported_interfaces=("3GPP TS 37.355 LPP (contract only)", "3GPP TS 38.305 NR (contract only)"),
            missing_capabilities=(
                "Operator LCS/LMF endpoint URL",
                "Operator OAuth2/mTLS credentials",
                "Commercial/research subscriber-location contract",
            ),
            notes="No telecom operator access available. Use Android collector & public/synthetic datasets.",
        )

    def request_network_position(
        self, *, device_ref: str, authorisation_ref: str, purpose: str
    ) -> PositionEstimate:
        return PositionEstimate(
            status="failed",
            latitude=None,
            longitude=None,
            method="operator_lcs",
            calibration_status="unavailable",
            failure_reason=(
                "BLOCKED_BY_EXTERNAL_DEPENDENCY: No authorised telecom operator interface configured."
            ),
        )
