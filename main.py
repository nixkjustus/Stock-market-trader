#!/usr/bin/env python3
"""
Professional Stock Trading Advisor - Full Market Edition
Supports single scan, full market scan, and 30-min auto loop
"""
import time
import json
import os
import sys
from datetime import datetime
from trading_advisor import ProfessionalTradingAdvisor
from full_market_scanner import FullMarketScanner
from stock_universe import StockUniverse

def ensure_dirs():
    os.makedirs("reports", exist_ok=True)
    os.makedirs("logs", exist_ok=True)
    os.makedirs("universes", exist_ok=True)
    os.makedirs("dashboard", exist_ok=True)

def log_message(msg):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {msg}"
    print(line)
    with open("logs/advisor.log", "a") as f:
        f.write(line + "\n")

def run_once():
    ensure_dirs()
    try:
        # Check config for active universe
        with open("config.json") as f:
            cfg = json.load(f)
        active_universe = cfg.get('universes', {}).get('active', 'sp500')
        price_min = cfg.get('filters', {}).get('price_min', 0)
        price_max = cfg.get('filters', {}).get('price_max', 10000)
        
        # If watchlist only mode and universe is small like sp500, use full scanner anyway
        if active_universe in ['sp500','nasdaq100','dow30','mega'] or cfg['settings'].get('full_market_fast_mode'):
            scanner = FullMarketScanner("config.json")
            report = scanner.scan_universe(
                universe_name=active_universe,
                max_workers=cfg['settings'].get('max_workers', 20),
                price_min=price_min,
                price_max=price_max,
                use_fundamentals=cfg['strategies'].get('use_fundamental', False)
            )
        else:
            advisor = ProfessionalTradingAdvisor("config.json")
            report = advisor.run_full_scan()
        
        # Write status for dashboard
        status = {
            "last_update": datetime.now().isoformat(),
            "next_update": (datetime.now().timestamp() + cfg['settings'].get('update_minutes',30)*60),
            "status": "OK",
            "universe": active_universe,
            "tickers_analyzed": len(report['results']),
            "top_pick": report['results'][0]['ticker'] if report['results'] else None
        }
        with open("dashboard_status.json", "w") as f:
            json.dump(status, f, indent=2)
        
        # Rebuild dashboard with embedded data
        try:
            import build_dashboard
            build_dashboard.build_dashboard_with_embedded_data()
        except Exception as e:
            print(f"Dashboard rebuild note: {e}")
        
        log_message(f"Scan completed. {len(report['results'])} tickers analyzed. Universe: {active_universe}")
        return True
    except Exception as e:
        import traceback
        err = traceback.format_exc()
        log_message(f"ERROR: {e}\n{err}")
        with open("dashboard_status.json", "w") as f:
            json.dump({
                "last_update": datetime.now().isoformat(),
                "status": f"ERROR: {e}",
                "next_update": datetime.now().timestamp() + 1800
            }, f, indent=2)
        return False

def loop_30min():
    ensure_dirs()
    with open("config.json") as f:
        cfg = json.load(f)
        interval_min = cfg['settings'].get('update_minutes',30)
        active_universe = cfg.get('universes',{}).get('active','sp500')
    
    print(f"""
╔══════════════════════════════════════════════════════════════╗
║   PROFESSIONAL TRADING ADVISOR v2.0 - FULL MARKET EDITION   ║
║   Mode: Auto-Update every {interval_min} minutes                         ║
║   Universe: {active_universe:<48} ║
║   Dashboard: open dashboard/index.html                      ║
║   Filters: Price Range, Action, RSI, Volume, Sector etc    ║
║   Press Ctrl+C to stop                                       ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    while True:
        log_message(f"Starting scheduled FULL MARKET scan - Universe: {active_universe} (every {interval_min} min)")
        run_once()
        log_message(f"Sleeping for {interval_min} minutes...")
        try:
            time.sleep(interval_min * 60)
        except KeyboardInterrupt:
            log_message("Stopped by user")
            print("\nAdvisor stopped.")
            sys.exit(0)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Professional Trading Advisor - Full Market")
    parser.add_argument("--once", action="store_true", help="Run once with active universe from config")
    parser.add_argument("--loop", action="store_true", help="Run loop every 30 min")
    parser.add_argument("--universe", type=str, default=None, help="Override universe: sp500, nasdaq100, dow30, mega, all_common (6924), all_us (12480)")
    parser.add_argument("--workers", type=int, default=20, help="Parallel workers for full scan")
    parser.add_argument("--price-min", type=float, default=None, help="Filter min price")
    parser.add_argument("--price-max", type=float, default=None, help="Filter max price")
    parser.add_argument("--build-universe", action="store_true", help="Build fresh universe lists")
    args = parser.parse_args()
    
    if args.build_universe:
        print("Building all universes...")
        builder = StockUniverse()
        builder.build_all_universes()
        sys.exit(0)
    
    if args.universe:
        # Direct full market scan with universe override
        ensure_dirs()
        scanner = FullMarketScanner()
        price_min = args.price_min if args.price_min is not None else 0
        price_max = args.price_max if args.price_max is not None else 10000
        scanner.scan_universe(
            universe_name=args.universe,
            max_workers=args.workers,
            price_min=price_min,
            price_max=price_max,
            use_fundamentals=False
        )
    elif args.once:
        run_once()
    elif args.loop:
        loop_30min()
    else:
        run_once()
        print("\nOptions:")
        print("  python main.py --once                     # Scan active universe from config (default sp500)")
        print("  python main.py --universe sp500           # Scan S&P 500 (503 stocks)")
        print("  python main.py --universe all_common      # Scan ALL US stocks (6,924) ~15-30 min")
        print("  python main.py --universe all_us          # Scan ALL incl ETFs (12,480) ~30-60 min")
        print("  python main.py --universe mega --workers 30  # Fast parallel")
        print("  python main.py --loop                     # Auto-update every 30 min")
        print("  python main.py --build-universe           # Refresh ticker lists")
        print("\nPrice filter examples:")
        print("  python full_market_scanner.py --universe all_common --price-min 0 --price-max 20 --workers 30")
        print("  python full_market_scanner.py --universe sp500 --price-min 100 --price-max 500")
