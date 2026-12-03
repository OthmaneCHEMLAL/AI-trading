# Roadmap

This document outlines the current state and planned direction of the project.
Items are grouped by theme and are **aspirational** — they are not commitments
to a delivery date. Contributions toward any of these areas are welcome.

## Current status (implemented)

- FastAPI backend with REST + WebSocket API.
- Multi-source market data: Binance (REST + WS), yfinance, Twelve Data, Finnhub.
- Technical indicators suite (RSI, MACD, EMA, Bollinger, ATR, ADX, Stochastic,
  Williams %R, CCI, OBV ROC, momentum, volume metrics).
- Smart Money Concepts engine: market structure (BOS/CHOCH), order blocks,
  fair value gaps, liquidity zones, premium/discount.
- Market-phase classification (accumulation, distribution, retracement,
  manipulation/liquidity sweep, trend).
- Confluence scoring (0–100) blending structure and technicals.
- XGBoost + LightGBM ensemble with engineered features; model persistence.
- Short-term UP/DOWN prediction (5m/15m) with unified scoring, SL/TP levels.
- Multi-horizon price forecast with confidence bands.
- Paper trading engine with risk management and performance tracking.
- React + Vite + Tailwind dashboard with live charts and panels.

## Planned / under consideration

### Data & infrastructure
- [ ] Optional PostgreSQL/Redis persistence for candles, trades, and model metadata
      (dependencies are declared but the app currently runs in-memory).
- [ ] Backtesting framework to evaluate strategies on historical data.
- [ ] More symbols and timeframes configurable via the API/UI.
- [ ] Rate-limit-aware data caching to reduce external API usage.

### AI / signals
- [ ] Walk-forward / cross-validation evaluation reports for the ML models.
- [ ] Additional model types (e.g., sequence models) evaluated rigorously.
- [ ] Explainability layer (feature importance, SHAP-style attribution).
- [ ] Alerting (e.g., webhook/email) on high-confluence signals.

### Trading simulation
- [ ] More realistic fill/slippage modeling in the paper trader.
- [ ] Portfolio-level risk metrics (Sharpe, drawdown, exposure).
- [ ] Trade journaling and export.

### Frontend
- [ ] Dark/light theme toggle and configurable dashboard layout.
- [ ] Historical backtest visualization.
- [ ] Settings page for risk parameters and symbols.

### Security & operations
- [ ] Optional API authentication for the backend.
- [ ] Replace permissive CORS with an allowlist for deployment.
- [ ] Docker / docker-compose setup for reproducible local runs.
- [ ] CI pipeline (lint + tests + frontend build).

## Explicitly out of scope

- Real-money trading, live order execution, and brokerage/exchange integrations.
- Financial advice or guaranteed-performance claims.
