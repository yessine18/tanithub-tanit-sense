"""Hash, deduplication, tenant scope, and declared provenance validation."""

import hashlib
from datetime import date

from tanit_sense.core.exceptions import DataQualityException


class IngestionValidator:
    @staticmethod
    def compute_file_hash(file_bytes: bytes) -> str:
        return hashlib.sha256(file_bytes).hexdigest()

    @staticmethod
    def check_duplicate_batch(file_hash: str, processed_hashes: set[str]) -> bool:
        return file_hash in processed_hashes

    @staticmethod
    def verify_provenance_window(
        *, data_cutoff: date, valid_until: date, current_date: date, source_name: str
    ) -> bool:
        if data_cutoff > current_date:
            raise DataQualityException(
                f"{source_name} data cutoff is in the future",
                circuit_tripped=True,
            )
        if current_date > valid_until:
            raise DataQualityException(
                f"{source_name} is past its declared validity window",
                circuit_tripped=True,
            )
        return True
