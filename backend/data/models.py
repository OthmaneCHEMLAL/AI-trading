"""
Pydantic data models for candles, signals, trades, and performance.
Used across the entire backend for type safety and serialization.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ── Enums ──────────────────────────────────────────────────────────────

class SignalType(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class TradeStatus(str, Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"


# ── Candle ─────────────────────────────────────────────────────────────

class Candle(BaseModel):
    """Single OHLCV candle."""
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    symbol: str = "BTCUSDT"


# ── Indicators (attached to a candle row) ──────────────────────────────

class Indicators(BaseModel):
    rsi: Optional[float] = None
    macd: Optional[float] = None
    macd_signal: Optional[float] = None
    macd_hist: Optional[float] = None
    ema_50: Optional[float] = None
    ema_200: Optional[float] = None
    bb_upper: Optional[float] = None
    bb_middle: Optional[float] = None
    bb_lower: Optional[float] = None


# ── Signal ─────────────────────────────────────────────────────────────

class Signal(BaseModel):
    """Trading signal produced by the strategy engine."""
    symbol: str
    signal: SignalType
    confidence: float = Field(ge=0, le=1, description="AI model confidence 0-1")
    price: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    indicators: Optional[Indicators] = None


# ── Trade ──────────────────────────────────────────────────────────────

class Trade(BaseModel):
    """A single paper trade (open or closed)."""
    id: Optional[int] = None
    symbol: str
    side: SignalType  # BUY or SELL
    entry_price: float
    exit_price: Optional[float] = None
    quantity: float
    stop_loss: float
    take_profit: float
    status: TradeStatus = TradeStatus.OPEN
    pnl: Optional[float] = None
    pnl_pct: Optional[float] = None
    entry_time: datetime = Field(default_factory=datetime.utcnow)
    exit_time: Optional[datetime] = None


# ── Performance summary ────────────────────────────────────────────────

class Performance(BaseModel):
    """Aggregate performance metrics."""
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: float = 0.0
    total_pnl: float = 0.0
    total_pnl_pct: float = 0.0
    current_capital: float = 10000.0
    open_positions: int = 0
