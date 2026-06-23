"""
REST + WebSocket endpoints for the frontend.

Endpoints:
  GET  /api/candles?symbol=BTCUSDT&limit=100  — historical candles
  GET  /api/signal?symbol=BTCUSDT             — current trading signal
  GET  /api/trades                            — trade history
  GET  /api/performance                       — P&L / win rate summary
  WS   /ws/live                               — real-time candle + signal stream
"""
from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query

from backend.data.collector import get_candles
from backend.indicators.engine import add_indicators
from backend.strategy.engine import generate_signal
from backend.bot.executor import paper_trader

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")


# ── REST endpoints ─────────────────────────────────────────────────────

@router.get("/candles")
async def candles(symbol: str = Query("BTCUSDT"), limit: int = Query(100, le=1000)):
    """Return OHLCV candles with technical indicators."""
    df = get_candles(symbol, limit)

    if df.empty:
        return {"symbol": symbol, "candles": []}

    df = add_indicators(df)

    # Convert DataFrame to list of dicts for JSON response
    records = []
    for ts, row in df.iterrows():
        records.append({
            "timestamp": ts.isoformat() if hasattr(ts, "isoformat") else str(ts),
            "open": round(row["open"], 2),
            "high": round(row["high"], 2),
            "low": round(row["low"], 2),
            "close": round(row["close"], 2),
            "volume": round(row["volume"], 2),
            "rsi": round(row["rsi"], 2) if "rsi" in row and row.get("rsi") == row.get("rsi") else None,
            "ema_50": round(row["ema_50"], 2) if "ema_50" in row and row.get("ema_50") == row.get("ema_50") else None,
            "ema_200": round(row["ema_200"], 2) if "ema_200" in row and row.get("ema_200") == row.get("ema_200") else None,
        })

    return {"symbol": symbol, "candles": records}


@router.get("/signal")
async def signal(symbol: str = Query("BTCUSDT")):
    """Generate and return the current trading signal."""
    df = get_candles(symbol, 500)
    sig = generate_signal(df, symbol)

    # Execute signal through the paper trader
    trade = paper_trader.execute_signal(sig)

    # Also check open positions against current price
    if not df.empty:
        current_price = df.iloc[-1]["close"]
        paper_trader.update(symbol, current_price)

    return {
        "signal": sig.model_dump(),
        "new_trade": trade.model_dump() if trade else None,
    }


@router.get("/trades")
async def trades():
    """Return all paper trades (open + closed)."""
    return {
        "trades": [t.model_dump() for t in paper_trader.get_trades()]
    }


@router.get("/performance")
async def performance():
    """Return aggregate performance metrics."""
    return paper_trader.get_performance().model_dump()


# ── WebSocket: push candle + signal every 60 seconds ──────────────────

@router.websocket("/ws/live")
async def websocket_live(ws: WebSocket):
    """
    Real-time stream. Sends a JSON message every 60 seconds with:
      - latest candle data
      - current signal
      - performance snapshot
    """
    await ws.accept()
    logger.info("WebSocket client connected")

    try:
        while True:
            symbol = "BTCUSDT"
            df = get_candles(symbol, 500)

            if not df.empty:
                sig = generate_signal(df, symbol)
                paper_trader.execute_signal(sig)

                current_price = df.iloc[-1]["close"]
                paper_trader.update(symbol, current_price)

                last_candle = df.iloc[-1]
                payload = {
                    "type": "update",
                    "timestamp": datetime.utcnow().isoformat(),
                    "candle": {
                        "open": round(last_candle["open"], 2),
                        "high": round(last_candle["high"], 2),
                        "low": round(last_candle["low"], 2),
                        "close": round(last_candle["close"], 2),
                        "volume": round(last_candle["volume"], 2),
                    },
                    "signal": sig.model_dump(mode="json"),
                    "performance": paper_trader.get_performance().model_dump(),
                }
                await ws.send_json(payload)

            await asyncio.sleep(60)

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
