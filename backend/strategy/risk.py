"""
Risk management module.
Calculates stop loss, take profit, and position sizing for every trade.
"""
from __future__ import annotations

import os
from dotenv import load_dotenv

load_dotenv()

# ── Configuration (from .env or defaults) ──────────────────────────────

INITIAL_CAPITAL = float(os.getenv("INITIAL_CAPITAL", "10000"))
RISK_PER_TRADE = float(os.getenv("RISK_PER_TRADE", "0.015"))   # 1.5% of capital
MAX_OPEN_TRADES = int(os.getenv("MAX_OPEN_TRADES", "3"))

STOP_LOSS_PCT = 0.02    # -2% from entry
TAKE_PROFIT_PCT = 0.04  # +4% from entry


def calculate_stop_loss(entry_price: float, side: str = "BUY") -> float:
    """Calculate the stop-loss price for a trade."""
    if side == "BUY":
        return round(entry_price * (1 - STOP_LOSS_PCT), 8)
    else:
        return round(entry_price * (1 + STOP_LOSS_PCT), 8)


def calculate_take_profit(entry_price: float, side: str = "BUY") -> float:
    """Calculate the take-profit price for a trade."""
    if side == "BUY":
        return round(entry_price * (1 + TAKE_PROFIT_PCT), 8)
    else:
        return round(entry_price * (1 - TAKE_PROFIT_PCT), 8)


def calculate_position_size(capital: float, entry_price: float) -> float:
    """
    Determine how much to buy based on max risk per trade.
    Risk amount = capital * RISK_PER_TRADE
    Position value = risk_amount / STOP_LOSS_PCT (so that hitting SL = losing risk_amount)
    Quantity = position_value / entry_price
    """
    risk_amount = capital * RISK_PER_TRADE
    position_value = risk_amount / STOP_LOSS_PCT
    # Cap at 50% of capital to avoid over-concentration
    position_value = min(position_value, capital * 0.5)
    quantity = position_value / entry_price
    return round(quantity, 8)


def can_open_trade(open_trade_count: int) -> bool:
    """Check if we're allowed to open another trade."""
    return open_trade_count < MAX_OPEN_TRADES


def check_exit(entry_price: float, current_price: float, side: str = "BUY") -> str | None:
    """
    Check if current price has hit stop-loss or take-profit.
    Returns 'STOP_LOSS', 'TAKE_PROFIT', or None.
    """
    sl = calculate_stop_loss(entry_price, side)
    tp = calculate_take_profit(entry_price, side)

    if side == "BUY":
        if current_price <= sl:
            return "STOP_LOSS"
        if current_price >= tp:
            return "TAKE_PROFIT"
    else:
        if current_price >= sl:
            return "STOP_LOSS"
        if current_price <= tp:
            return "TAKE_PROFIT"

    return None
