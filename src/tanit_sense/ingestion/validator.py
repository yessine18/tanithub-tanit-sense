import hashlib
from datetime import date

from tanit_sense.core.exceptions import DataQualityException


class IngestionValidator:
    """Validates batch file integrity, deduplication, and pipeline freshness."""

    MAX_STALENESS_HOURS: int = 48

    @classmethod
    def compute_file_hash(cls, file_bytes: bytes) -> str:
        """Computes cryptographic SHA-256 hash of intake file."""
        return hashlib.sha256(file_bytes).hexdigest()

    @classmethod
    def check_duplicate_batch(cls, file_hash: str, processed_hashes: set[str]) -> bool:
        """Returns True if the batch file has already been processed within watermark window."""
        return file_hash in processed_hashes

    @classmethod
    def verify_data_freshness(cls, latest_date: date, current_date: date) -> bool:
        """Trips circuit breaker if data is older than MAX_STALENESS_HOURS."""
        delta = (current_date - latest_date).days
        if delta > (cls.MAX_STALENESS_HOURS // 24):
            raise DataQualityException(
                f"Data staleness ({delta} days) exceeds threshold of "
                f"{cls.MAX_STALENESS_HOURS} hours. Pipeline halted.",
                circuit_tripped=True,
            )
        return True
