"""
Feature engineering pipeline for ML models.
Transforms a candle DataFrame (with indicators) into a feature matrix + labels.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


# Features the model uses for prediction
FEATURE_COLS = [
    "rsi",
    "macd_hist",
    "ema_diff",
    "bb_position",
    "volume_change",
    "price_change_pct",
]


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add ML feature columns to the DataFrame.
    Expects indicator columns (rsi, macd_hist, ema_diff, bb_position) to exist.
    Adds: volume_change, price_change_pct.
    """
    if df.empty:
        return df

    # Percentage change in volume from previous candle
    df["volume_change"] = df["volume"].pct_change().fillna(0).clip(-5, 5)

    # Percentage change in close price from previous candle
    df["price_change_pct"] = df["close"].pct_change().fillna(0).clip(-0.1, 0.1)

    return df


def build_labels(df: pd.DataFrame, threshold: float = 0.005, lookahead: int = 3) -> pd.Series:
    """
    Create binary labels for supervised learning.
    Label = 1 if price goes UP more than `threshold` (0.5%) within the next
    `lookahead` (3) candles, else 0.
    """
    # Max close price in the next `lookahead` candles
    future_max = df["close"].shift(-1).rolling(window=lookahead, min_periods=1).max().shift(-lookahead + 1)
    pct_gain = (future_max - df["close"]) / df["close"]

    labels = (pct_gain > threshold).astype(int)

    # Last `lookahead` rows have no valid label — mark as NaN
    labels.iloc[-lookahead:] = np.nan

    return labels


def prepare_dataset(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """
    Full pipeline: add features, build labels, drop NaN rows.
    Returns (X, y) ready for training.
    """
    df = build_features(df.copy())

    labels = build_labels(df)
    df["label"] = labels

    # Drop rows where any feature or the label is NaN
    clean = df.dropna(subset=FEATURE_COLS + ["label"])

    X = clean[FEATURE_COLS].copy()
    y = clean["label"].astype(int).copy()

    return X, y
