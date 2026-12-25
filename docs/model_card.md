# LABLYTICS Model Card

See the canonical, maintained model card at [`../ml/model_card.md`](../ml/model_card.md).

## Summary
- **Algorithm:** `scikit-learn` `IsolationForest` (unsupervised statistical outlier detection)
- **Intended Use:** Highlights values in a user's own confirmed history (minimum 5 samples) that differ statistically from their previous values. Relative ranking only — **NOT** a probability of illness.
- **Data Source:** User's own confirmed history (per-user mode) or 100% synthetic generated numbers (optional cohort demo model).
- **Status:** Demonstration only. Requires clinical validation before any real use.
- **Disclaimer:** LABLYTICS only helps you read and track values printed on your lab report. It does not diagnose conditions or recommend treatment. Please consult a qualified doctor for interpretation.
