"""
XGBoost + LightGBM ensemble model for trade signal prediction.

- Trains two classifiers on the same feature set
- Ensemble: averages their predicted probabilities
- Saves / loads models from the /models/ directory
- Exposes predict() and retrain() for the strategy engine
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier

from backend.ai.features import FEATURE_COLS, prepare_dataset

logger = logging.getLogger(__name__)

# Directory where trained models are saved
MODEL_DIR = Path(__file__).resolve().parent.parent / "models"
MODEL_DIR.mkdir(exist_ok=True)

XGB_PATH = MODEL_DIR / "xgb_model.pkl"
LGB_PATH = MODEL_DIR / "lgb_model.pkl"

# ── Global model instances ─────────────────────────────────────────────

_xgb_model: XGBClassifier | None = None
_lgb_model: LGBMClassifier | None = None


def _create_xgb() -> XGBClassifier:
    """Create an XGBoost classifier with sensible defaults for trading."""
    return XGBClassifier(
        n_estimators=200,
        max_depth=5,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        use_label_encoder=False,
        eval_metric="logloss",
        random_state=42,
    )


def _create_lgb() -> LGBMClassifier:
    """Create a LightGBM classifier with sensible defaults for trading."""
    return LGBMClassifier(
        n_estimators=200,
        max_depth=5,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        verbose=-1,
    )


def train(df: pd.DataFrame) -> dict:
    """
    Train both models on the provided candle DataFrame (must include indicators).
    Returns a dict with training metrics.
    """
    global _xgb_model, _lgb_model

    X, y = prepare_dataset(df)

    if len(X) < 50:
        logger.warning(f"Not enough data to train ({len(X)} rows). Need at least 50.")
        return {"error": "insufficient_data", "rows": len(X)}

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, shuffle=False  # time-series: no shuffle
    )

    # Train XGBoost
    _xgb_model = _create_xgb()
    _xgb_model.fit(X_train, y_train)
    xgb_acc = _xgb_model.score(X_test, y_test)

    # Train LightGBM
    _lgb_model = _create_lgb()
    _lgb_model.fit(X_train, y_train)
    lgb_acc = _lgb_model.score(X_test, y_test)

    # Save models to disk
    joblib.dump(_xgb_model, XGB_PATH)
    joblib.dump(_lgb_model, LGB_PATH)

    metrics = {
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "xgb_accuracy": round(xgb_acc, 4),
        "lgb_accuracy": round(lgb_acc, 4),
        "ensemble_accuracy": round((xgb_acc + lgb_acc) / 2, 4),
    }
    logger.info(f"Training complete: {metrics}")
    return metrics


def load_models() -> bool:
    """Load previously saved models from disk. Returns True if successful."""
    global _xgb_model, _lgb_model

    if XGB_PATH.exists() and LGB_PATH.exists():
        _xgb_model = joblib.load(XGB_PATH)
        _lgb_model = joblib.load(LGB_PATH)
        logger.info("Models loaded from disk")
        return True

    logger.warning("No saved models found — call train() first")
    return False


def predict(df: pd.DataFrame) -> float:
    """
    Predict the probability of price going UP using the ensemble.
    Returns a float between 0 and 1.
    Falls back to 0.5 (neutral) if models aren't trained yet.
    """
    global _xgb_model, _lgb_model

    # Try loading from disk if not in memory
    if _xgb_model is None or _lgb_model is None:
        if not load_models():
            return 0.5  # neutral when no model available

    # Build feature row from the latest candle
    from backend.ai.features import build_features
    df = build_features(df.copy())

    last_row = df[FEATURE_COLS].iloc[[-1]].copy()

    # Drop any NaN features — can't predict without all features
    if last_row.isna().any(axis=1).iloc[0]:
        return 0.5

    xgb_prob = _xgb_model.predict_proba(last_row)[0][1]
    lgb_prob = _lgb_model.predict_proba(last_row)[0][1]

    # Ensemble: simple average of the two probabilities
    ensemble_prob = (xgb_prob + lgb_prob) / 2
    return round(float(ensemble_prob), 4)


def retrain(df: pd.DataFrame) -> dict:
    """
    Convenience wrapper — re-trains both models with fresh data.
    Call periodically (e.g., every 500 new candles) to keep models current.
    """
    logger.info("Retraining models with fresh data...")
    return train(df)
