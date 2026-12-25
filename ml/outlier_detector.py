"""LABLYTICS statistical outlier detection module (Isolation Forest).

IMPORTANT DISCLAIMER / LIMITATION:
This module is a statistical demonstration ONLY. It performs unsupervised
outlier detection on a user's own confirmed historical test values (or on
100% synthetic cohort data). It does NOT diagnose diseases, assess clinical
risk, or replace a qualified doctor. Clinical validation is required before
any real-world medical use.
"""
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional
import numpy as np

MSG_OUTLIER = "Statistical outlier compared with your previous values."
MSG_NORMAL_VARIATION = "Within typical variation of your previous values."
MSG_NOT_ENOUGH_DATA = "Not enough data for statistical comparison."


@dataclass
class OutlierPointResult:
    index: int
    value: float
    is_outlier: bool
    # Relative ranking score normalized to [0, 1] where higher = more unusual
    # relative to the user's own history. This is NOT a probability of illness.
    relative_rank_score: float
    label: str


@dataclass
class OutlierSeriesResult:
    status: str  # OK | INSUFFICIENT_DATA
    message: str
    min_samples: int
    results: List[OutlierPointResult]


def detect_statistical_outliers(
    values: List[float],
    *,
    min_samples: int = 5,
    contamination: float | str = "auto",
    random_state: int = 42,
) -> OutlierSeriesResult:
    """Run scikit-learn IsolationForest over a single user's confirmed history
    for a single canonical test.

    If len(values) < min_samples, returns INSUFFICIENT_DATA with:
      "Not enough data for statistical comparison."
    """
    if len(values) < min_samples:
        return OutlierSeriesResult(
            status="INSUFFICIENT_DATA",
            message=MSG_NOT_ENOUGH_DATA,
            min_samples=min_samples,
            results=[],
        )

    arr = np.array(values, dtype=float).reshape(-1, 1)

    # If all values are identical, no point is a statistical outlier.
    if float(np.std(arr)) == 0.0:
        return OutlierSeriesResult(
            status="OK",
            message=MSG_NORMAL_VARIATION,
            min_samples=min_samples,
            results=[
                OutlierPointResult(
                    index=i,
                    value=float(v),
                    is_outlier=False,
                    relative_rank_score=0.0,
                    label=MSG_NORMAL_VARIATION,
                )
                for i, v in enumerate(values)
            ],
        )

    from sklearn.ensemble import IsolationForest

    model = IsolationForest(
        n_estimators=100,
        contamination=contamination,
        random_state=random_state,
    )
    preds = model.fit_predict(arr)  # -1 = statistical outlier, 1 = typical
    # decision_function: lower (more negative) = more isolated/unusual
    raw_scores = -model.decision_function(arr)

    min_s, max_s = float(raw_scores.min()), float(raw_scores.max())
    if max_s - min_s > 1e-9:
        norm_scores = (raw_scores - min_s) / (max_s - min_s)
    else:
        norm_scores = np.zeros_like(raw_scores)

    results: List[OutlierPointResult] = []
    any_outlier = False
    for i, (val, pred, rank) in enumerate(zip(values, preds, norm_scores)):
        is_out = bool(pred == -1)
        if is_out:
            any_outlier = True
        results.append(
            OutlierPointResult(
                index=i,
                value=float(val),
                is_outlier=is_out,
                relative_rank_score=round(float(rank), 3),
                label=MSG_OUTLIER if is_out else MSG_NORMAL_VARIATION,
            )
        )

    summary_msg = (
        MSG_OUTLIER if any_outlier else MSG_NORMAL_VARIATION
    )
    return OutlierSeriesResult(
        status="OK",
        message=summary_msg,
        min_samples=min_samples,
        results=results,
    )


def load_synthetic_cohort_model(artifact_path: Optional[Path] = None):
    """Optionally load a cohort IsolationForest model trained ONLY on synthetic data."""
    import joblib

    path = artifact_path or (
        Path(__file__).resolve().parent / "artifacts" / "synthetic_cohort_iforest.joblib"
    )
    if not path.exists():
        return None
    return joblib.load(path)
