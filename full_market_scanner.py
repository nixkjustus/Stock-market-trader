"""
Full Market Scanner - Analyzes EVERY stock with parallel processing
Handles 7000+ tickers with batching, threading, and progress saving
"""
import yfinance as yf
import pandas as pd
import json
import os
import time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from technicals import TechnicalAnalyzer
from fundamentals import FundamentalAnalyzer
from risk_manager import RiskManager
from market_context import MarketContextAnalyzer
from stock_universe import StockUniverse
import threading

class FullMarketScanner:
    def __init__(self, config_path="config.json"):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        self.settings = self.config.get('settings', {})
        self.risk_manager = RiskManager(
            account_size=self.settings.get('account_size', 10000),
            risk_per_trade_percent=self.settings.get('risk_per_trade_percent', 1.0)
        )
        self.market_analyzer = MarketContextAnalyzer()
        self.fundamental_enabled = self.config.get('strategies', {}).get('use_fundamental', True)
        
        # Thread-safe
        self.lock = threading.Lock()
        self.results = []
        self.failed = []
        self.progress = {"done": 0, "total": 0}
    
    def analyze_single_ticker_fast(self, ticker, period="3mo", interval="1d", use_fundamentals=False):
        """Fast technical-only analysis for bulk scanning"""
        try:
            stock = yf.Ticker(ticker)
            df = stock.history(period=period, interval=interval)
            
            if df.empty or len(df) < 50:
                return None
            
            # Normalize columns
            if 'Close' not in df.columns:
                return None
            
            tech_analyzer = TechnicalAnalyzer(df)
            df_ind = tech_analyzer.add_all_indicators()
            tech_result = tech_analyzer.generate_signals(df_ind)
            
            price = tech_result['indicators']['Close']
            if price <= 0:
                return None
            
            final_score = tech_result['score']
            confidence = final_score if tech_result['action'] in ['BUY','STRONG_BUY'] else 100-final_score if tech_result['action'] in ['SELL','STRONG_SELL'] else 50
            if tech_result['action'] == 'HOLD':
                confidence = 100 - abs(50 - final_score)*2
            
            # Risk plan
            atr = tech_result['indicators']['ATR'] or price*0.02
            risk_plan = self.risk_manager.calculate_plan(ticker, price, atr, tech_result['action'], confidence)
            
            # Basic fund data for market cap/sector if needed (optional)
            sector = None
            market_cap = None
            volume = float(df['Volume'].iloc[-1]) if 'Volume' in df.columns else 0
            
            if use_fundamentals and ticker not in ['SPY','QQQ']:
                try:
                    info = stock.info
                    sector = info.get('sector') or info.get('industry')
                    market_cap = info.get('marketCap')
                except:
                    pass
            
            import math
            def cf(x):
                try:
                    if x is None: return None
                    # handle pandas NA, numpy nan, inf
                    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
                        return None
                    fx = float(x)
                    if math.isnan(fx) or math.isinf(fx):
                        return None
                    return fx
                except:
                    return None

            return {
                "ticker": ticker,
                "price": cf(price),
                "action": tech_result['action'],
                "final_score": int(final_score),
                "confidence": int(confidence),
                "rsi": cf(tech_result['indicators']['RSI']),
                "volume_ratio": cf(tech_result['indicators']['Vol_Ratio']),
                "atr": cf(atr),
                "ema_9": cf(tech_result['indicators']['EMA_9']),
                "ema_21": cf(tech_result['indicators']['EMA_21']),
                "sma_200": cf(tech_result['indicators']['SMA_200']),
                "bb_position": cf(tech_result['indicators']['BB_Position']),
                "vwap": cf(tech_result['indicators']['VWAP']),
                "adx": cf(tech_result['indicators']['ADX']),
                "volume": cf(volume),
                "sector": sector,
                "market_cap": cf(market_cap) if market_cap else None,
                "reasons": tech_result['reasons'][:6],
                "signals": tech_result['signals'],
                "risk_plan": risk_plan,
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            return None
    
    def scan_universe(self, universe_name="all_common", max_workers=20, batch_size=100, 
                      price_min=0, price_max=10000, use_fundamentals=False, 
                      progress_callback=None):
        """
        Scan entire universe with parallel processing
        universe_name: sp500, nasdaq100, dow30, all_common, all_us, all_etfs, mega
        """
        # Load sector map for S&P 500 enrichment (helps filtering)
        sector_map = {}
        try:
            import requests, io
            import pandas as pd2
            url = 'https://raw.githubusercontent.com/datasets/s-and-p-500-companies/master/data/constituents.csv'
            r = requests.get(url, timeout=10, headers={'User-Agent':'Mozilla/5.0'})
            if r.status_code == 200:
                df = pd2.read_csv(io.StringIO(r.text))
                for _, row in df.iterrows():
                    sym = str(row['Symbol']).replace('.','-').strip()
                    sector_map[sym] = str(row['GICS Sector']).strip()
                print(f"Loaded {len(sector_map)} S&P500 sector mappings")
        except Exception as e:
            print(f"Sector map load skipped: {e}")

        print(f"\n{'='*70}")
        print(f"FULL MARKET SCAN START: {universe_name}")
        print(f"Workers: {max_workers}, Batch size: {batch_size}")
        print(f"Price filter: ${price_min} - ${price_max}")
        print(f"{'='*70}")
        
        # Load universe
        universe_path = "universes/universes.json"
        if os.path.exists(universe_path):
            with open(universe_path, 'r') as f:
                universes = json.load(f)
        else:
            # Build it
            print("Building universes first...")
            builder = StockUniverse()
            universes = builder.build_all_universes()
        
        if universe_name not in universes:
            print(f"Universe {universe_name} not found, available: {list(universes.keys())}")
            universe_name = "sp500"
        
        tickers = universes[universe_name]
        total = len(tickers)
        print(f"Scanning {total} tickers from {universe_name}...")
        
        self.results = []
        self.failed = []
        self.progress = {"done": 0, "total": total}
        
        # Market context
        market_context = self.market_analyzer.get_market_overview()
        print(f"Market Regime: {market_context['regime']}")
        
        start_time = time.time()
        
        # Use ThreadPool for parallel
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(self.analyze_single_ticker_fast, ticker, 
                                       use_fundamentals=use_fundamentals): ticker for ticker in tickers}
            
            for i, future in enumerate(as_completed(futures)):
                ticker = futures[future]
                try:
                    result = future.result()
                    with self.lock:
                        self.progress["done"] += 1
                        done = self.progress["done"]
                        if result:
                            # Apply price filter immediately
                            if price_min <= result['price'] <= price_max:
                                # Apply market adjustment
                                result['final_score'] = max(0, min(100, result['final_score'] + market_context['score_adj']))
                                # Recalc action
                                fs = result['final_score']
                                if fs >= 80:
                                    result['action'] = "STRONG_BUY"
                                elif fs >= 65:
                                    result['action'] = "BUY"
                                elif fs <= 20:
                                    result['action'] = "STRONG_SELL"
                                elif fs <= 35:
                                    result['action'] = "SELL"
                                else:
                                    result['action'] = "HOLD"
                                self.results.append(result)
                            else:
                                self.failed.append(ticker)
                        else:
                            self.failed.append(ticker)
                        
                        # Progress callback or print
                        if done % 50 == 0 or done == total:
                            elapsed = time.time() - start_time
                            rate = done / elapsed if elapsed>0 else 0
                            eta = (total-done)/rate if rate>0 else 0
                            print(f"Progress: {done}/{total} ({done/total*100:.1f}%) | Found: {len(self.results)} | Rate: {rate:.1f}/s | ETA: {eta/60:.1f}min | Last: {ticker}")
                            if progress_callback:
                                progress_callback(done, total, len(self.results))
                
                except Exception as e:
                    with self.lock:
                        self.failed.append(ticker)
                        self.progress["done"] += 1
        
        elapsed = time.time() - start_time
        print(f"\nScan complete in {elapsed/60:.1f} minutes")
        print(f"Successful: {len(self.results)} | Failed/filtered: {len(self.failed)}")
        
        # Enrich with sector map if available and sector is None
        for r in self.results:
            if not r.get('sector') and r['ticker'] in sector_map:
                r['sector'] = sector_map[r['ticker']]
        
        # Sort by score distance from 50 (conviction)
        results_sorted = sorted(self.results, key=lambda x: abs(x['final_score']-50), reverse=True)
        
        # Save reports
        os.makedirs("reports", exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report = {
            "generated_at": datetime.now().isoformat(),
            "universe": universe_name,
            "total_scanned": total,
            "total_found": len(self.results),
            "market_context": market_context,
            "filters_applied": {
                "price_min": price_min,
                "price_max": price_max
            },
            "results": results_sorted,
            "scan_time_seconds": elapsed
        }
        
        with open("latest_report.json", "w") as f:
            json.dump(report, f, indent=2)
        
        with open(f"reports/full_scan_{universe_name}_{timestamp}.json", "w") as f:
            json.dump(report, f, indent=2)
        
        # Save CSV
        try:
            import pandas as pd
            df_out = pd.DataFrame(results_sorted)
            if not df_out.empty:
                df_out.to_csv("latest_report.csv", index=False)
                # Also filtered version with key columns for dashboard
                df_dashboard = pd.DataFrame([{
                    "Ticker": r['ticker'],
                    "Price": r['price'],
                    "Action": r['action'],
                    "Score": r['final_score'],
                    "Confidence": r['confidence'],
                    "RSI": r['rsi'],
                    "Vol_Ratio": r['volume_ratio'],
                    "Sector": r.get('sector',''),
                    "Volume": r.get('volume',0),
                    "ADX": r.get('adx'),
                    "BB_Position": r.get('bb_position'),
                    "Shares": r['risk_plan']['shares'] if r.get('risk_plan') else 0,
                    "Stop": r['risk_plan']['stop_loss'] if r.get('risk_plan') else None,
                } for r in results_sorted])
                df_dashboard.to_csv("dashboard_data.csv", index=False)
        except Exception as e:
            print(f"CSV save error: {e}")
        
        # Dashboard status
        status = {
            "last_update": datetime.now().isoformat(),
            "next_update": datetime.now().timestamp() + self.settings.get('update_minutes', 30)*60,
            "status": "OK",
            "universe": universe_name,
            "tickers_analyzed": len(self.results),
            "scan_time": f"{elapsed/60:.1f}min",
            "top_pick": results_sorted[0]['ticker'] if results_sorted else None
        }
        with open("dashboard_status.json", "w") as f:
            json.dump(status, f, indent=2)
        
        # Auto rebuild dashboard with embedded data for mobile offline support
        try:
            import build_dashboard
            build_dashboard.build_dashboard_with_embedded_data()
            print("Dashboard rebuilt with embedded data - mobile offline ready")
        except Exception as e:
            print(f"Dashboard rebuild skipped: {e}")
        
        return report

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--universe", default="sp500", help="sp500, nasdaq100, all_common, all_us, mega")
    parser.add_argument("--workers", type=int, default=20, help="Parallel workers")
    parser.add_argument("--price-min", type=float, default=0)
    parser.add_argument("--price-max", type=float, default=10000)
    parser.add_argument("--fundamentals", action="store_true", help="Include fundamentals (slower)")
    args = parser.parse_args()
    
    scanner = FullMarketScanner()
    scanner.scan_universe(
        universe_name=args.universe,
        max_workers=args.workers,
        price_min=args.price_min,
        price_max=args.price_max,
        use_fundamentals=args.fundamentals
    )
