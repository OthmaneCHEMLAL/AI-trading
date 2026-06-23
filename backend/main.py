"""
FastAPI application entry point.
Starts the server, loads initial data, trains the AI model, and starts the WebSocket stream.
"""
from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes import router
from backend.data.collector import init_candles, BinanceWebSocket
from backend.indicators.engine import add_indicators
from backend.ai.model import train, load_models

load_dotenv()

# ── Logging setup ──────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# ── WebSocket instance (started at boot) ───────────────────────────────

ws_stream: BinanceWebSocket | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup: load candles, compute indicators, train AI model, start live stream.
    Shutdown: stop the WebSocket.
    """
    global ws_stream

    logger.info("=== AI Trading Assistant starting up ===")

    # 1. Load initial candle history
    try:
        df = init_candles("BTCUSDT", source="binance")
        logger.info(f"Loaded {len(df)} BTC candles")
    except Exception as e:
        logger.error(f"Failed to fetch Binance candles: {e}")
        logger.info("Starting with empty candle store — will fill via WebSocket")
        df = None

    # 2. Try loading stock data too
    try:
        init_candles("AAPL", source="stock")
        logger.info("Loaded AAPL stock candles")
    except Exception as e:
        logger.warning(f"Could not load AAPL data: {e}")

    # 3. Train AI model if we have enough data
    if df is not None and len(df) >= 200:
        df_with_indicators = add_indicators(df.copy())
        metrics = train(df_with_indicators)
        logger.info(f"AI model trained: {metrics}")
    else:
        loaded = load_models()
        if loaded:
            logger.info("Loaded pre-trained AI models from disk")
        else:
            logger.warning("Not enough data for training and no saved models — AI will return neutral signals")

    # 4. Start Binance WebSocket for live candle updates
    try:
        ws_stream = BinanceWebSocket(symbol="btcusdt", interval="1m")
        ws_stream.start()
        logger.info("Binance WebSocket stream started")
    except Exception as e:
        logger.warning(f"Could not start WebSocket stream: {e}")

    logger.info("=== Startup complete ===")
    yield

    # Shutdown
    if ws_stream:
        ws_stream.stop()
    logger.info("=== Shutdown complete ===")


# ── FastAPI app ────────────────────────────────────────────────────────

app = FastAPI(
    title="AI Trading Assistant",
    description="Crypto + Stock trading signals powered by AI (XGBoost + LightGBM ensemble)",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS — allow the React frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount all API routes
app.include_router(router)


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "AI Trading Assistant"}
