# AI Trading Assistant

An experimental **AI-powered market analysis and trading-signal research project**. It combines
technical indicators, Smart Money Concepts (SMC) analysis, and machine-learning ensemble models
to generate trading signals and track simulated (paper) trades — with a live web dashboard.

> **Disclaimer — read before using.** This project is for **educational and research purposes only**.
> It does **not** place real-money trades, connect to any brokerage or live exchange execution,
> or provide financial advice. All trading shown is **simulated paper trading** with fake capital.
> Financial markets are highly unpredictable; past performance does not guarantee future results.

## Objectives

- Collect and store OHLCV market data from multiple sources (crypto, stocks, commodities).
- Compute technical indicators and detect market-structure patterns (SMC / Wyckoff).
- Train and serve machine-learning models (XGBoost + LightGBM ensemble) that estimate the
  probability of short-term upward price movement.
- Generate BUY / SELL / HOLD signals and short-term price forecasts with confidence bands.
- Simulate trade execution, risk management, and performance tracking (paper trading only).
- Present everything through a real-time React dashboard.

## Implemented features

- **Multi-source market data** — Binance REST + WebSocket (crypto), yfinance (stocks),
  Twelve Data (gold/silver), Finnhub WebSocket (live gold ticks).
- **Technical indicators** — RSI, MACD, EMAs, Bollinger Bands, ATR, ADX, Stochastic,
  Williams %R, CCI, OBV ROC, momentum, volume ratios, candle anatomy (see `backend/indicators/engine.py`).
- **Smart Money Concepts engine** (`backend/strategy/smart_money.py`) — swing detection,
  Break of Structure (BOS), Change of Character (CHOCH), Order Blocks, Fair Value Gaps,
  liquidity zones, premium/discount zones.
- **Market structure classification** (`backend/ai/market_structure.py`) — detects
  accumulation, distribution, retracement, manipulation (liquidity sweep), and pure trend phases.
- **Confluence scoring** (`backend/strategy/confluence.py`) — 0–100 bullish/bearish score
  blending SMC structure, order blocks, premium/discount, FVGs, and technical indicators.
- **ML ensemble** (`backend/ai/model.py`, `backend/ai/features.py`) — XGBoost + LightGBM
  classifiers over ~26 engineered features; persisted with joblib; time-series split validation.
- **Signal generation** (`backend/strategy/engine.py`) — BUY/SELL/HOLD rules combining trend
  (EMA 50 vs 200), RSI extremes, and model confidence.
- **Short-term prediction** (`GET /api/predict`) — 5m/15m UP/DOWN prediction with a unified
  score blending short-term signals and the forecast model, plus ATR-based SL/TP levels.
- **Price forecast** (`GET /api/forecast`) — predicted price paths for 5m/15m/30m/1h horizons
  with confidence bands.
- **Risk management** (`backend/strategy/risk.py`) — position sizing by fixed-fractional risk,
  stop-loss / take-profit calculation, max-open-trades limit, minimum 1.5:1 risk/reward enforcement.
- **Paper trading engine** (`backend/bot/executor.py`) — simulated capital ledger, automatic
  and manual trade open/close, P&L, win-rate tracking. **No real orders are ever placed.**
- **REST + WebSocket API** (`backend/api/routes.py`) — candles, price, signal, prediction,
  SMC analysis, trades, performance, forecast, and a live `/ws/live` stream.
- **React dashboard** — live candlestick chart, signal cards, prediction panel, confluence
  meter, SMC overlay, profit tracker, and trade history.

## Technology stack

| Layer     | Technologies |
|-----------|--------------|
| Backend   | Python 3.10+, FastAPI, Uvicorn, Pydantic v2, pandas, NumPy, `ta` |
| ML        | scikit-learn, XGBoost, LightGBM, joblib |
| Data      | CCXT, yfinance, Twelve Data REST, Finnhub WebSocket, websocket-client |
| Frontend  | React 18, Vite 5, Tailwind CSS, Recharts, lucide-react |
| Infra (optional) | PostgreSQL (asyncpg/SQLAlchemy), Redis — dependencies declared but the current implementation primarily uses in-memory stores |

## Architecture

```
┌────────────────────┐        HTTP/WS        ┌──────────────────────────────┐
│  React + Vite SPA  │ ───────────────────►  │  FastAPI backend (main.py)   │
│  (frontend/)       │ ◄───────────────────  │                              │
└────────────────────┘                       │  api/routes.py  (REST+WS)    │
                                             │       │                      │
                                             │       ▼                      │
                                             │  data/collector.py  (sources)│
                                             │       │                      │
                                             │  indicators/engine.py        │
                                             │       │                      │
                                             │  ┌────┴─────────────┐        │
                                             │  │ strategy/engine  │        │
                                             │  │  + smart_money   │        │
                                             │  │  + confluence    │        │
                                             │  └────┬─────────────┘        │
                                             │       │                      │
                                             │  ai/model.py (XGB+LGBM)      │
                                             │       │                      │
                                             │  bot/executor.py (paper)     │
                                             │  strategy/risk.py            │
                                             └──────────────────────────────┘
```

- Market data flows into an in-memory per-symbol candle store (`backend/data/collector.py`).
- On each request (or every 60s via `/ws/live`), indicators are computed, the signal engine
  runs, the paper trader updates, and ML predictions are blended into the response.
- Model artifacts are persisted under `backend/models/` (git-ignored `*.pkl`).

## Folder structure

```
AI-trading/
├── backend/
│   ├── main.py               # FastAPI app entry point, lifespan, startup pipeline
│   ├── requirements.txt      # Python dependencies (pinned)
│   ├── .env.example          # Backend env template
│   ├── api/
│   │   └── routes.py         # REST endpoints + /ws/live WebSocket
│   ├── ai/
│   │   ├── features.py       # Feature engineering + labeling
│   │   ├── model.py          # XGBoost + LightGBM ensemble, train/predict
│   │   └── market_structure.py  # Accumulation/distribution/manipulation phases
│   ├── bot/
│   │   └── executor.py       # Paper trading engine (simulated capital)
│   ├── data/
│   │   ├── collector.py      # Binance/yfinance/Twelve Data/Finnhub ingestion
│   │   └── models.py         # Pydantic models (Candle, Signal, Trade, ...)
│   ├── indicators/
│   │   └── engine.py         # Technical indicator computation
│   └── strategy/
│       ├── engine.py         # BUY/SELL/HOLD signal rules
│       ├── smart_money.py    # SMC detection (BOS, OB, FVG, liquidity)
│       ├── confluence.py     # 0-100 confluence scoring
│       └── risk.py           # Position sizing, SL/TP, risk limits
├── frontend/
│   ├── package.json
│   ├── vite.config.js        # Dev proxy: /api and /ws → localhost:8001
│   └── src/
│       ├── App.jsx
│       ├── main.jsx
│       └── components/       # Dashboard, LiveChart, SignalCard, PredictionDash,
│                             # ForecastPanel, ConfluenceMeter, SMCOverlay,
│                             # ProfitTracker, TradeHistory, TradePanel
└── .env.example              # Root env template (API keys)
```

## Installation

### Prerequisites

- Python 3.10+ and `pip`
- Node.js 18+ and `npm`
- (Optional) a Twelve Data API key and a Finnhub API key for gold/silver data

### Backend

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env   # or create .env at repo root — see below
uvicorn backend.main:app --reload --port 8001
```

The API is then available at `http://localhost:8001` (docs at `/docs`).

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The Vite dev server proxies `/api` and `/ws` to `http://localhost:8001`, so the dashboard
works out of the box while both servers run locally.

## Environment variable configuration

Create a `.env` file at the **repository root** (the backend loads it via `python-dotenv`).
Never commit real values — `.env` is git-ignored.

| Variable | Required | Description |
|----------|----------|-------------|
| `TWELVEDATA_API_KEY` | For XAUUSD/XAGUSD data | Twelve Data API key (free tier works) |
| `FINNHUB_API_KEY` | For live gold ticks | Finnhub API key |
| `BINANCE_API_KEY` / `BINANCE_SECRET_KEY` / `BINANCE_TESTNET` | Optional | Reserved for future exchange connectivity — **currently unused** for execution |
| `DATABASE_URL` | Optional | PostgreSQL connection string (declared dependency; not required by current code paths) |
| `REDIS_URL` | Optional | Redis connection string (declared dependency; not required by current code paths) |
| `INITIAL_CAPITAL` | Optional | Paper-trading starting capital (default `10000`) |
| `MAX_OPEN_TRADES` | Optional | Max simultaneous paper positions (default `3`) |
| `RISK_PER_TRADE` | Optional | Fraction of capital risked per trade (default `0.015`) |

See `backend/.env.example` for a template.

## API overview

| Endpoint | Description |
|----------|-------------|
| `GET /api/candles?symbol=BTCUSDT&limit=100` | OHLCV candles + indicators |
| `GET /api/price?symbol=BTCUSDT` | Latest price |
| `GET /api/signal?symbol=BTCUSDT` | Current signal + confluence score |
| `GET /api/predict?symbol=BTCUSDT` | 5m/15m prediction with SL/TP and unified model score |
| `GET /api/forecast?symbol=BTCUSDT` | Multi-horizon price forecast with confidence bands |
| `GET /api/smc?symbol=BTCUSDT` | Full Smart Money Concepts analysis |
| `GET /api/trades` | Paper trade history |
| `GET /api/performance` | P&L, win rate, and related metrics |
| `POST /api/trade/open` | Manually open a paper trade (BUY/SELL + entry/SL/TP) |
| `POST /api/trade/close/{id}` | Close a paper trade at market |
| `WS /api/ws/live` | Live candle + signal + performance updates every 60s |
| `GET /health` | Health check |

## Contributing

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.
Please also read our [Code of Conduct](CODE_OF_CONDUCT.md) and [Security Policy](SECURITY.md).

## License

This project is licensed under the [MIT License](LICENSE).

## Disclaimer

This software is provided **for educational and research purposes only**. It is **not** financial
advice and does not constitute a recommendation to buy or sell any asset. The project does **not**
execute real-money trades and contains **no brokerage or live exchange integration**. Trading
involves substantial risk of loss. Use at your own risk.
