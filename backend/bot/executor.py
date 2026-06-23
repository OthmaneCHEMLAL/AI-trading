"""
Paper trading bot — simulates trade execution with fake capital.

Uses an in-memory ledger (no real exchange connection needed).
Tracks open positions, P&L, and win rate.
All trades are logged and can be retrieved via the API.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import List, Optional

from backend.data.models import Trade, TradeStatus, SignalType, Signal, Performance
from backend.strategy.risk import (
    calculate_stop_loss,
    calculate_take_profit,
    calculate_position_size,
    can_open_trade,
    check_exit,
    INITIAL_CAPITAL,
)

logger = logging.getLogger(__name__)


class PaperTrader:
    """
    Simulated trading engine.
    Maintains a ledger of trades and tracks capital / performance.
    """

    def __init__(self, starting_capital: float = INITIAL_CAPITAL):
        self.capital: float = starting_capital
        self.starting_capital: float = starting_capital
        self.trades: List[Trade] = []
        self._next_id: int = 1

    # ── Open positions ─────────────────────────────────────────────────

    @property
    def open_trades(self) -> List[Trade]:
        return [t for t in self.trades if t.status == TradeStatus.OPEN]

    @property
    def closed_trades(self) -> List[Trade]:
        return [t for t in self.trades if t.status == TradeStatus.CLOSED]

    # ── Execute a signal ───────────────────────────────────────────────

    def execute_signal(self, signal: Signal) -> Optional[Trade]:
        """
        Process a trading signal. Opens a new position if conditions are met.
        Returns the Trade object if opened, or None if skipped.
        """
        if signal.signal == SignalType.HOLD:
            return None

        if not can_open_trade(len(self.open_trades)):
            logger.info("Max open trades reached — skipping signal")
            return None

        side = signal.signal  # BUY or SELL
        entry_price = signal.price
        quantity = calculate_position_size(self.capital, entry_price)

        if quantity * entry_price > self.capital:
            logger.warning("Insufficient capital for this trade")
            return None

        trade = Trade(
            id=self._next_id,
            symbol=signal.symbol,
            side=side,
            entry_price=entry_price,
            quantity=quantity,
            stop_loss=calculate_stop_loss(entry_price, side.value),
            take_profit=calculate_take_profit(entry_price, side.value),
            status=TradeStatus.OPEN,
            entry_time=datetime.utcnow(),
        )

        self._next_id += 1
        self.trades.append(trade)

        # Reserve capital for the position
        self.capital -= quantity * entry_price

        logger.info(
            f"OPENED trade #{trade.id}: {side.value} {quantity:.6f} {signal.symbol} "
            f"@ {entry_price} | SL={trade.stop_loss} TP={trade.take_profit}"
        )
        return trade

    # ── Update open trades with current price ──────────────────────────

    def update(self, symbol: str, current_price: float) -> List[Trade]:
        """
        Check all open trades against the current price.
        Closes any that hit stop-loss or take-profit.
        Returns list of newly closed trades.
        """
        closed_this_tick: List[Trade] = []

        for trade in self.open_trades:
            if trade.symbol != symbol:
                continue

            exit_reason = check_exit(trade.entry_price, current_price, trade.side.value)
            if exit_reason is None:
                continue

            # Close the trade
            trade.status = TradeStatus.CLOSED
            trade.exit_price = current_price
            trade.exit_time = datetime.utcnow()

            # Calculate P&L
            if trade.side == SignalType.BUY:
                trade.pnl = (current_price - trade.entry_price) * trade.quantity
            else:
                trade.pnl = (trade.entry_price - current_price) * trade.quantity

            trade.pnl_pct = round((trade.pnl / (trade.entry_price * trade.quantity)) * 100, 2)

            # Return capital + P&L
            self.capital += (trade.entry_price * trade.quantity) + trade.pnl

            logger.info(
                f"CLOSED trade #{trade.id} ({exit_reason}): "
                f"P&L=${trade.pnl:.2f} ({trade.pnl_pct:+.2f}%)"
            )
            closed_this_tick.append(trade)

        return closed_this_tick

    # ── Performance metrics ────────────────────────────────────────────

    def get_performance(self) -> Performance:
        """Calculate aggregate performance metrics."""
        closed = self.closed_trades
        total = len(closed)
        winners = [t for t in closed if t.pnl and t.pnl > 0]
        losers = [t for t in closed if t.pnl and t.pnl <= 0]

        total_pnl = sum(t.pnl for t in closed if t.pnl)
        win_rate = (len(winners) / total * 100) if total > 0 else 0.0

        return Performance(
            total_trades=total,
            winning_trades=len(winners),
            losing_trades=len(losers),
            win_rate=round(win_rate, 1),
            total_pnl=round(total_pnl, 2),
            total_pnl_pct=round((total_pnl / self.starting_capital) * 100, 2) if self.starting_capital else 0,
            current_capital=round(self.capital, 2),
            open_positions=len(self.open_trades),
        )

    # ── Trade history ──────────────────────────────────────────────────

    def get_trades(self) -> List[Trade]:
        """Return all trades (open + closed), most recent first."""
        return list(reversed(self.trades))


# ── Singleton instance used by the rest of the app ─────────────────────

paper_trader = PaperTrader()
