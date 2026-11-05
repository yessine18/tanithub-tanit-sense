class TanitSenseException(Exception):
    """Base domain exception for Tanit-Sense."""

    def __init__(self, message: str, code: str = "INTERNAL_ERROR"):
        super().__init__(message)
        self.message = message
        self.code = code


class DataQualityException(TanitSenseException):
    """Raised when ingestion validation or freshness checks fail."""

    def __init__(self, message: str, circuit_tripped: bool = False):
        super().__init__(message, code="DATA_QUALITY_ERROR")
        self.circuit_tripped = circuit_tripped


class TenantAuthorizationException(TanitSenseException):
    """Raised when tenant boundary is violated or unauthorized role executes action."""

    def __init__(self, message: str = "Access denied for current tenant context"):
        super().__init__(message, code="UNAUTHORIZED_TENANT")


class UpstreamSourcingException(TanitSenseException):
    """Raised when upstream B2B inventory or pricing fails validation."""

    def __init__(self, message: str):
        super().__init__(message, code="UPSTREAM_SOURCING_ERROR")


class BudgetExceededException(TanitSenseException):
    """Raised when proposed purchase order exceeds store monthly budget cap."""

    def __init__(self, message: str):
        super().__init__(message, code="BUDGET_CAP_EXCEEDED")
