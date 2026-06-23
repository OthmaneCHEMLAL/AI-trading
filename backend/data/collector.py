"""
Data collector — fetches historical + real-time OHLCV candles.

Sources:
  - Binance REST API for initial 500 candles + WebSocket for live updates (crypto)
  - yfinance for stock data (AAPL, etc.)

All candle data is stored in per-symbol pandas DataFrames in memory.
"""
from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, Optional

import numpy as np
import pandas as pd
import requests
import websocket
import threading
import yfinance as yf

logger = logging.getLogger(__name__)

# ── In-memory candle store (symbol -> DataFrame) ──────────────────────

_candle_store: Dict[str, pd.DataFrame] = {}

# Column layout for every candle DataFrame
COLUMNS = ["timestamp", "open", "high", "low", "close", "volume"]


# ── Binance REST: fetch historical candles ─────────────────────────────

def fetch_binance_candles(symbol: str = "BTCUSDT", interval: str = "1m", limit: int = 500) -> pd.DataFrame:
    """
    Fetch the last `limit` candles from Binance public REST API.
    No API key required for public kline data.
    """
    url = "https://api.binance.com/api/v3/klines"
    params = {"symbol": symbol, "interval": interval, "limit": limit}

    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    raw = resp.json()

    rows = []
    for k in raw:
        rows.append({
            "timestamp": datetime.utcfromtimestamp(k[0] / 1000),
            "open": float(k[1]),
            "high": float(k[2]),
            "low": float(k[3]),
            "close": float(k[4]),
            "volume": float(k[5]),
        })

    df = pd.DataFrame(rows, columns=COLUMNS)
    df.set_index("timestamp", inplace=True)
    return df


# ── yfinance: fetch stock candles ──────────────────────────────────────

def fetch_stock_candles(ticker: str = "AAPL", period: str = "5d", interval: str = "1m") -> pd.DataFrame:
    """
    Fetch recent intraday candles for a stock via yfinance.
    Free, no API key needed.
    """
    data = yf.download(ticker, period=period, interval=interval, progress=False)

    if data.empty:
        logger.warning(f"No data returned for {ticker}")
        return pd.DataFrame(columns=COLUMNS).set_index("timestamp")

    # yfinance returns MultiIndex columns when single ticker — flatten
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)

    df = pd.DataFrame({
        "timestamp": data.index,
        "open": data["Open"].values,
        "high": data["High"].values,
        "low": data["Low"].values,
        "close": data["Close"].values,
        "volume": data["Volume"].values,
    })
    df.set_index("timestamp", inplace=True)
    return df


# ── Binance WebSocket: live candle stream ──────────────────────────────

class BinanceWebSocket:
    """
    Connects to Binance kline WebSocket for a given symbol.
    Each completed candle is appended to the in-memory store.
    """

    def __init__(self, symbol: str = "btcusdt", interval: str = "1m"):
        self.symbol = symbol.lower()
        self.interval = interval
        self.ws: Optional[websocket.WebSocketApp] = None
        self._thread: Optional[threading.Thread] = None

    def _on_message(self, ws, message: str):
        """Handle incoming WebSocket message — append closed candles."""
        data = json.loads(message)
        kline = data.get("k", {})

        # Only process when the candle is closed (is_closed == True)
        if not kline.get("x", False):
            return

        symbol_upper = self.symbol.upper()
        new_row = pd.DataFrame([{
            "timestamp": datetime.utcfromtimestamp(kline["t"] / 1000),
            "open": float(kline["o"]),
            "high": float(kline["h"]),
            "low": float(kline["l"]),
            "close": float(kline["c"]),
            "volume": float(kline["v"]),
        }]).set_index("timestamp")

        if symbol_upper in _candle_store:
            _candle_store[symbol_upper] = pd.concat(
                [_candle_store[symbol_upper], new_row]
            ).tail(1000)  # keep last 1000 candles in memory
        else:
            _candle_store[symbol_upper] = new_row

        logger.info(f"[WS] New candle for {symbol_upper}: close={kline['c']}")

    def _on_error(self, ws, error):
        logger.error(f"[WS] Error: {error}")

    def _on_close(self, ws, close_status, close_msg):
        logger.warning("[WS] Connection closed")

    def _on_open(self, ws):
        logger.info(f"[WS] Connected — streaming {self.symbol}@kline_{self.interval}")

    def start(self):
        """Start the WebSocket listener in a background thread."""
        url = f"wss://stream.binance.com:9443/ws/{self.symbol}@kline_{self.interval}"
        self.ws = websocket.WebSocketApp(
            url,
            on_open=self._on_open,
            on_message=self._on_message,
            on_error=self._on_error,
            on_close=self._on_close,
        )
        self._thread = threading.Thread(target=self.ws.run_forever, daemon=True)
        self._thread.start()

    def stop(self):
        if self.ws:
            self.ws.close()


# ── Public helpers ─────────────────────────────────────────────────────

def init_candles(symbol: str = "BTCUSDT", source: str = "binance") -> pd.DataFrame:
    """
    Load initial historical candles into the in-memory store.
    Call this once on startup for each symbol you want to track.
    """
    if source == "binance":
        df = fetch_binance_candles(symbol)
    else:
        df = fetch_stock_candles(symbol)

    _candle_store[symbol.upper()] = df
    logger.info(f"Loaded {len(df)} initial candles for {symbol}")
    return df


def get_candles(symbol: str = "BTCUSDT", limit: int = 500) -> pd.DataFrame:
    """
    Return the last `limit` candles for a symbol from the in-memory store.
    If no data exists yet, returns an empty DataFrame.
    """
    df = _candle_store.get(symbol.upper(), pd.DataFrame(columns=COLUMNS).set_index("timestamp"))
    return df.tail(limit)
