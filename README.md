# ProTrader AI v2.0 - FULL MARKET Edition

**Now scans EVERY stock on the market + Advanced Filters + Price Range**

## What's New in v2.0

### 1. FULL MARKET SCAN (Every Stock)
- **12,480 total US tickers** fetched from official NASDAQ Trader FTP
- **6,924 common stocks** (ex-ETF, ex-warrants) 
- **503 S&P 500**, **74 NASDAQ 100**, **30 DOW** + MEGA universe
- Parallel scanning with ThreadPool: 503 stocks in ~15 seconds, 6,924 in ~3-5 minutes
- Sector enrichment from S&P 500 constituents

Universes defined in `universes/universes.json`:
```json
{
  "sp500": 503, "nasdaq100": 74, "dow30": 30, 
  "all_common": 6924, "all_us": 12480
}
```

### 2. Advanced Filter System + Price Range (REQUESTED)
Dashboard `dashboard/index.html` now has:

**Filter Button** (opens expandable panel):
- 💰 **Price Range Filter**: Min/Max inputs + range sliders + quick presets (Under $20, Under $100, $100-$500)
- 🎯 **Action Filter**: Pills for STRONG_BUY, BUY, HOLD, SELL, STRONG_SELL (multi-select)
- 📊 **Score Range**: Min/Max numbers + sliders (0-100)
- 📈 **Technical Filters**:
  - RSI range 0-100 (find oversold <30, overbought >70)
  - Volume Ratio min (1.5x = 150% avg volume)
  - ADX min (trend strength >25 = strong)
  - Bollinger Band Position 0-1 (0=low, 1=high)
- 🏢 **Sector & Volume**:
  - Sector dropdown (dynamically populated, 11 S&P sectors)
  - Min daily volume, Confidence min
  - Only tradable (has position size) checkbox
- 🔍 **Search**: Ticker search live

**Preset Buttons** (one-click):
- 🔥 High Conviction Buys (≥80)
- 💧 Oversold Bounce RSI <30
- ⚠️ Overbought + Sell
- 💰 Cheap Under $20 + Buy
- 🚀 Momentum Vol>1.5x + ADX>25
- ⚡ Day Trade $0-$100 Vol>2x
- 🎲 Penny $0.1-$5

**Sorting**: Score high/low, Price high/low, RSI, Volume
**Pagination**: 24/48/96/200 per page + Prev/Next
**Export**: Export filtered results to CSV

### 3. Dashboard Features v2
- Universe selector (S&P 500 / NASDAQ / ALL STOCKS / ALL US)
- Stats: Total scanned, Strong Buys, Buys, Sells, Avg Score
- Market Regime banner (SPY, QQQ, live change %)
- Cards show: price, volume ratio, RSI, ADX, BB%, VWAP, sector tag
- Professional trade plan: Entry, SL, TP1 2R, TP2 3R, size, R:R
- Live countdown to next 30-min update

## Quick Start - Full Market

### 1. Build Universe (first time)
```bash
python stock_universe.py
# or
python main.py --build-universe
```

### 2. Scan Modes

```bash
# S&P 500 (503 stocks) ~15 sec
python main.py --universe sp500 --workers 20

# NASDAQ 100 ~5 sec
python main.py --universe nasdaq100 --workers 20

# MEGA cap (S&P + NQ combined) ~1 min
python main.py --universe mega --workers 25

# ALL COMMON STOCKS (6,924) ~3-5 min
python main.py --universe all_common --workers 30

# ALL US including ETFs (12,480) ~6-10 min
python main.py --universe all_us --workers 30

# With price range filter at scan time (pre-filter)
python full_market_scanner.py --universe all_common --price-min 0 --price-max 20 --workers 30
python full_market_scanner.py --universe sp500 --price-min 100 --price-max 500

# Auto-loop every 30 min (uses active universe from config.json)
python main.py --loop
```

Active universe set in `config.json`:
```json
"universes": { "active": "sp500" }
```

### 3. Dashboard
Open `dashboard/index.html` in your viewer (or browser)
- It auto-refreshes every 30 seconds
- Shows countdown to next scan
- Use Filter button to set price range and all other filters
- Export filtered list

### 4. Config
```json
{
  "universes": {"active": "sp500"},
  "filters": {"price_min": 0, "price_max": 10000},
  "settings": {
    "update_minutes": 30,
    "account_size": 10000,
    "risk_per_trade_percent": 1.0,
    "max_workers": 20
  }
}
```

## Output Files
- `latest_report.json` - Full enriched results + market context
- `dashboard_data.csv` - For spreadsheet
- `latest_report.csv` - Detailed
- `reports/full_scan_<universe>_<timestamp>.json` - History
- `dashboard_status.json` - Live status
- `logs/advisor.log` - Log
- `universes/` - All ticker lists

## Performance
- 10 workers: ~33 tickers/sec
- 20 workers: ~35 tickers/sec
- 503 S&P 500: ~0.2-0.3 min
- 6,924 all common: ~3.5 min
- Uses fast technical-only mode (fundamentals off by default for speed, enable with --fundamentals flag but slower)

## Architecture
- `stock_universe.py` - Builds universe from NASDAQ Trader FTP + datasets S&P 500 CSV
- `technicals.py` - 15+ indicators, pure pandas (no TA-lib)
- `fundamentals.py` - P/E, growth, target etc
- `risk_manager.py` - Position sizing
- `market_context.py` - SPY/QQQ/VIX regime
- `full_market_scanner.py` - Parallel scanner for every stock
- `trading_advisor.py` - Legacy single-scan
- `main.py` - Orchestrator with loop + universe selection
- `dashboard/index.html` - Pro v2 dashboard with full filter system including price range

## Example: Price Range Usage
User wants stocks under $20 that are Strong Buys:
1. Click Filters & Price Range
2. Set Min 0 Max 20 (or click preset "Under $20")
3. Set Score Min 65 or use preset "Cheap Under $20 + Buy"
4. Click Action pills: only STRONG_BUY + BUY checked
5. Results auto-filter + pagination + export CSV

---

Built for professional trading - Not financial advice
