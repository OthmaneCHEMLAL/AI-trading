"""
Technical indicator engine.
Calculates RSI, MACD, EMA 50/200, and Bollinger Bands on a candle DataFrame.
Uses the `ta` library (Technical Analysis) for robust calculations.
"""
from __future__ import annotations

import pandas as pd
import ta


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Enrich a candle DataFrame with all technical indicators.

    Expects columns: open, high, low, close, volume (index = timestamp).
    Returns the same DataFrame with new indicator columns added.
    """
    if df.empty or len(df) < 30:
        return df

    close = df["close"]
    high = df["high"]
    low = df["low"]

    # ── RSI (14-period) ────────────────────────────────────────────────
    df["rsi"] = ta.momentum.RSIIndicator(close=close, window=14).rsi()

    # ── MACD (12, 26, 9) ──────────────────────────────────────────────
    macd = ta.trend.MACD(close=close, window_slow=26, window_fast=12, window_sign=9)
    df["macd"] = macd.macd()
    df["macd_signal"] = macd.macd_signal()
    df["macd_hist"] = macd.macd_diff()

    # ── EMA 50 and EMA 200 ────────────────────────────────────────────
    df["ema_50"] = ta.trend.EMAIndicator(close=close, window=50).ema_indicator()
    df["ema_200"] = ta.trend.EMAIndicator(close=close, window=200).ema_indicator()

    # ── Bollinger Bands (20-period, 2 std) ─────────────────────────────
    bb = ta.volatility.BollingerBands(close=close, window=20, window_dev=2)
    df["bb_upper"] = bb.bollinger_hband()
    df["bb_middle"] = bb.bollinger_mavg()
    df["bb_lower"] = bb.bollinger_lband()

    # ── Derived: BB position (where price sits within the bands, 0-1) ─
    bb_range = df["bb_upper"] - df["bb_lower"]
    df["bb_position"] = ((close - df["bb_lower"]) / bb_range).clip(0, 1)

    # ── EMA diff (50 - 200): positive = bullish ───────────────────────
    df["ema_diff"] = df["ema_50"] - df["ema_200"]

    return df


def get_trend(df: pd.DataFrame) -> str:
    """
    Determine the current trend based on the latest EMA values.
    Returns 'UP', 'DOWN', or 'NEUTRAL'.
    """
    if df.empty or "ema_50" not in df.columns:
        return "NEUTRAL"

    last = df.iloc[-1]

    if pd.isna(last.get("ema_50")) or pd.isna(last.get("ema_200")):
        return "NEUTRAL"

    if last["ema_50"] > last["ema_200"]:
        return "UP"
    elif last["ema_50"] < last["ema_200"]:
        return "DOWN"
    return "NEUTRAL"
