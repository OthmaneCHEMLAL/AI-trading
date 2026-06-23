"""
Signal engine — generates BUY / SELL / HOLD trading signals.

Combines:
  1. Trend direction (EMA 50 vs 200)
  2. RSI levels
  3. AI model confidence

Signal rules:
  - BUY  if trend=UP   AND RSI < 35 AND AI confidence > 0.65
  - SELL if trend=DOWN  AND RSI > 65 AND AI confidence > 0.65
  - HOLD otherwise
"""
from __future__ import annotations

import logging
from datetime import datetime

import pandas as pd

from backend.data.models import Signal, SignalType, Indicators
from backend.indicators.engine import add_indicators, get_trend
from backend.ai.model import predict

logger = logging.getLogger(__name__)

# Thresholds
RSI_OVERSOLD = 35
RSI_OVERBOUGHT = 65
CONFIDENCE_THRESHOLD = 0.65


def generate_signal(df: pd.DataFrame, symbol: str = "BTCUSDT") -> Signal:
    """
    Evaluate the latest market data and produce a BUY / SELL / HOLD signal.

    Args:
        df: candle DataFrame (raw — indicators will be added)
        symbol: trading pair symbol

    Returns:
        Signal object with signal type, confidence, and indicator snapshot
    """
    # Add technical indicators
    df = add_indicators(df.copy())

    if df.empty or len(df) < 200:
        return Signal(
            symbol=symbol,
            signal=SignalType.HOLD,
            confidence=0.0,
            price=0.0,
            indicators=None,
        )

    # Get trend direction
    trend = get_trend(df)

    # Get AI confidence (probability of price going UP)
    confidence = predict(df)

    # Latest candle values
    last = df.iloc[-1]
    rsi = last.get("rsi", 50)
    price = last["close"]

    # Build indicator snapshot for the response
    indicators = Indicators(
        rsi=round(rsi, 2) if pd.notna(rsi) else None,
        macd=round(last.get("macd", 0), 4) if pd.notna(last.get("macd")) else None,
        macd_signal=round(last.get("macd_signal", 0), 4) if pd.notna(last.get("macd_signal")) else None,
        macd_hist=round(last.get("macd_hist", 0), 4) if pd.notna(last.get("macd_hist")) else None,
        ema_50=round(last.get("ema_50", 0), 2) if pd.notna(last.get("ema_50")) else None,
        ema_200=round(last.get("ema_200", 0), 2) if pd.notna(last.get("ema_200")) else None,
        bb_upper=round(last.get("bb_upper", 0), 2) if pd.notna(last.get("bb_upper")) else None,
        bb_middle=round(last.get("bb_middle", 0), 2) if pd.notna(last.get("bb_middle")) else None,
        bb_lower=round(last.get("bb_lower", 0), 2) if pd.notna(last.get("bb_lower")) else None,
    )

    # ── Decision logic ─────────────────────────────────────────────────
    signal_type = SignalType.HOLD

    if trend == "UP" and rsi < RSI_OVERSOLD and confidence > CONFIDENCE_THRESHOLD:
        signal_type = SignalType.BUY
        logger.info(f"BUY signal: trend={trend}, RSI={rsi:.1f}, confidence={confidence:.2f}")

    elif trend == "DOWN" and rsi > RSI_OVERBOUGHT and confidence > CONFIDENCE_THRESHOLD:
        signal_type = SignalType.SELL
        logger.info(f"SELL signal: trend={trend}, RSI={rsi:.1f}, confidence={confidence:.2f}")

    else:
        logger.debug(f"HOLD: trend={trend}, RSI={rsi:.1f}, confidence={confidence:.2f}")

    return Signal(
        symbol=symbol,
        signal=signal_type,
        confidence=round(confidence, 4),
        price=round(price, 2),
        timestamp=datetime.utcnow(),
        indicators=indicators,
    )
