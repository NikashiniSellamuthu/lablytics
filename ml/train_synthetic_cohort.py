#!/usr/bin/env python3
"""Train an optional cohort-level IsolationForest demonstration model using
100% SYNTHETIC data only. No real patient records are ever used.

This artifact is strictly for software testing and demonstration.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import random

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest


def generate_synthetic_cohort(n_samples: int = 400, seed: int = 2026) -> dict[str, np.ndarray]:
    rng = random.Random(seed)
    # Synthetic numeric distributions matching scripts/generate_synthetic_reports.py
    specs = {
        "hemoglobin": (13.8, 1.1),
        "creatinine": (0.9, 0.16),
        "alt": (26.0, 7.5),
        "total_cholesterol": (182.0, 22.0),
    }
    data: dict[str, np.ndarray] = {}
    for name, (mean, sd) in specs.items():
        vals = [rng.gauss(mean, sd) for _ in range(n_samples)]
        # Inject ~5% synthetic extreme values for ranking evaluation
        for i in range(int(n_samples * 0.05)):
            sign = -1 if i % 2 == 0 else 1
            vals[i] = mean + sign * rng.uniform(3.2, 4.5) * sd
        data[name] = np.array(vals, dtype=float).reshape(-1, 1)
    return data


def train_and_save(out_dir: Path | None = None) -> dict:
    artifacts_dir = out_dir or (Path(__file__).resolve().parent / "artifacts")
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    cohort = generate_synthetic_cohort()

    models: dict[str, IsolationForest] = {}
    metrics: dict[str, dict] = {}
    for test_name, arr in cohort.items():
        model = IsolationForest(n_estimators=100, contamination=0.05, random_state=42)
        preds = model.fit_predict(arr)
        outlier_count = int((preds == -1).sum())
        models[test_name] = model
        metrics[test_name] = {
            "n_synthetic_samples": int(len(arr)),
            "flagged_statistical_outliers": outlier_count,
            "outlier_rate": round(outlier_count / len(arr), 4),
        }

    model_path = artifacts_dir / "synthetic_cohort_iforest.joblib"
    joblib.dump(models, model_path)

    metadata = {
        "model_name": "synthetic_cohort_isolation_forest",
        "version": "1.0.0",
        "algorithm": "IsolationForest",
        "training_data_source": "SYNTHETIC",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "metrics": metrics,
        "artifact_path": str(model_path),
        "disclaimer": (
            "Demonstration model trained exclusively on synthetic numbers. "
            "Requires clinical validation before any real use."
        ),
    }
    meta_path = artifacts_dir / "synthetic_cohort_metadata.json"
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"Saved synthetic cohort model to {model_path}")
    return metadata


if __name__ == "__main__":
    train_and_save()
