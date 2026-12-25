"""Unit tests for statistical-only IsolationForest outlier detection."""
from ml.outlier_detector import (
    MSG_NOT_ENOUGH_DATA,
    MSG_OUTLIER,
    detect_statistical_outliers,
)


def test_below_minimum_sample_size_returns_insufficient_data():
    res = detect_statistical_outliers([13.2, 13.4, 13.5, 13.1], min_samples=5)
    assert res.status == "INSUFFICIENT_DATA"
    assert res.message == MSG_NOT_ENOUGH_DATA
    assert res.results == []


def test_flags_extreme_synthetic_value_with_safe_label():
    res = detect_statistical_outliers([13.5, 13.6, 13.4, 13.5, 13.7, 25.0], min_samples=5)
    assert res.status == "OK"
    extreme = res.results[-1]
    assert extreme.is_outlier is True
    assert extreme.label == MSG_OUTLIER
    assert 0.0 <= extreme.relative_rank_score <= 1.0
