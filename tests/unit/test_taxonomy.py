from tanit_sense.domain.taxonomy import DemandCategory, SyntetosBoylanClassifier


def test_classify_smooth_demand():
    # Constant daily sales: ADI = 1.0 (< 1.32), CV^2 = 0.0 (< 0.49)
    series = [10.0, 12.0, 11.0, 10.0, 11.0, 12.0, 10.0]
    category = SyntetosBoylanClassifier.classify(series)
    assert category == DemandCategory.SMOOTH


def test_classify_intermittent_demand():
    # Sporadic sales with low variance in order size:
    # 3 non-zero days out of 10 -> ADI = 10/3 = 3.33 (>= 1.32)
    # Demand sizes are identical (5.0) -> CV^2 = 0.0 (< 0.49)
    series = [0.0, 0.0, 5.0, 0.0, 0.0, 5.0, 0.0, 0.0, 0.0, 5.0]
    category = SyntetosBoylanClassifier.classify(series)
    assert category == DemandCategory.INTERMITTENT


def test_classify_erratic_demand():
    # Sales every day (ADI = 1.0 < 1.32), but extreme volume swings (CV^2 >= 0.49)
    series = [1.0, 50.0, 2.0, 45.0, 1.0, 60.0, 2.0]
    category = SyntetosBoylanClassifier.classify(series)
    assert category == DemandCategory.ERRATIC


def test_classify_lumpy_demand():
    # Infrequent sales with large, volatile order quantities:
    # ADI >= 1.32 and CV^2 >= 0.49
    series = [0.0, 0.0, 2.0, 0.0, 0.0, 0.0, 80.0, 0.0, 0.0, 5.0]
    category = SyntetosBoylanClassifier.classify(series)
    assert category == DemandCategory.LUMPY
