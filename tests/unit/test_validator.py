from datetime import date

import pytest

from tanit_sense.core.exceptions import DataQualityException
from tanit_sense.ingestion.validator import IngestionValidator


def test_hash_and_duplicate_detection() -> None:
    digest = IngestionValidator.compute_file_hash(b"governed-result")
    assert len(digest) == 64
    assert IngestionValidator.check_duplicate_batch(digest, {digest})


def test_declared_provenance_window() -> None:
    assert IngestionValidator.verify_provenance_window(
        data_cutoff=date(2026, 11, 18),
        valid_until=date(2026, 11, 21),
        current_date=date(2026, 11, 19),
        source_name="BI",
    )
    with pytest.raises(DataQualityException, match="validity window"):
        IngestionValidator.verify_provenance_window(
            data_cutoff=date(2026, 11, 10),
            valid_until=date(2026, 11, 15),
            current_date=date(2026, 11, 19),
            source_name="BI",
        )
