from enum import StrEnum

import numpy as np


class DemandCategory(StrEnum):
    SMOOTH = "SMOOTH"
    INTERMITTENT = "INTERMITTENT"
    ERRATIC = "ERRATIC"
    LUMPY = "LUMPY"


class SyntetosBoylanClassifier:
    """Classifies demand time series into four quadrants based on ADI and CV^2.

    Cutoffs:
        - ADI cutoff = 1.32 (average demand interval in periods)
        - CV^2 cutoff = 0.49 (squared coefficient of variation of non-zero quantities)
    """

    ADI_CUTOFF: float = 1.32
    CV2_CUTOFF: float = 0.49

    @classmethod
    def calculate_metrics(cls, demand_series: list[float]) -> tuple[float, float]:
        """Calculates Average Demand Interval (ADI) and Squared Coefficient of Variation (CV^2)."""
        series = np.array(demand_series, dtype=float)
        n = len(series)
        if n == 0:
            return float("inf"), float("inf")

        non_zero_demands = series[series > 0]
        k = len(non_zero_demands)

        if k == 0:
            return float("inf"), 0.0

        adi = n / k

        mean_demand = float(np.mean(non_zero_demands))
        if mean_demand == 0.0:
            cv2 = 0.0
        else:
            std_demand = float(np.std(non_zero_demands, ddof=1)) if k > 1 else 0.0
            cv2 = (std_demand / mean_demand) ** 2

        return adi, cv2

    @classmethod
    def classify(cls, demand_series: list[float]) -> DemandCategory:
        """Determines the appropriate demand category for model routing."""
        adi, cv2 = cls.calculate_metrics(demand_series)

        if adi < cls.ADI_CUTOFF and cv2 < cls.CV2_CUTOFF:
            return DemandCategory.SMOOTH
        elif adi >= cls.ADI_CUTOFF and cv2 < cls.CV2_CUTOFF:
            return DemandCategory.INTERMITTENT
        elif adi < cls.ADI_CUTOFF and cv2 >= cls.CV2_CUTOFF:
            return DemandCategory.ERRATIC
        else:
            return DemandCategory.LUMPY
