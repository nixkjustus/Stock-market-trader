#!/usr/bin/env python3
"""
ProTrader AI - HTTP Server with Live Scan API
Serves dashboard and allows Scan Now button to actually work
"""
import http.server
import socketserver
import json
import os
import threading
import urllib.parse
from datetime import datetime

PORT = 8000
scan_lock = threading.Lock()
scan_status = {"is_scanning": False, "last_scan": None, "progress": "idle"}

class TradingHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        
        # API: trigger scan
        if path == "/api/scan":
            universe = query.get('universe', ['sp500'])[0]
            workers = int(query.get('workers', ['20'])[0])
            price_min = float(query.get('price_min', ['0'])[0])
            price_max = float(query.get('price_max', ['10000'])[0])
            
            # Check if already scanning
            global scan_status
            if scan_status["is_scanning"]:
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({
                    "status": "already_scanning",
                    "progress": scan_status["progress"]
                }).encode())
                return
            
            # Start scan in background thread
            def run_scan():
                global scan_status
                try:
                    scan_status["is_scanning"] = True
                    scan_status["progress"] = f"Starting scan {universe}..."
                    print(f"API triggered scan: universe={universe} workers={workers}")
                    
                    from full_market_scanner import FullMarketScanner
                    scanner = FullMarketScanner()
                    report = scanner.scan_universe(
                        universe_name=universe,
                        max_workers=workers,
                        price_min=price_min,
                        price_max=price_max,
                        use_fundamentals=False
                    )
                    
                    # Rebuild dashboard with embedded data
                    try:
                        import build_dashboard
                        build_dashboard.build_dashboard_with_embedded_data()
                        print("Dashboard rebuilt with embedded data")
                    except Exception as e:
                        print(f"Dashboard rebuild failed: {e}")
                    
                    scan_status["is_scanning"] = False
                    scan_status["last_scan"] = datetime.now().isoformat()
                    scan_status["progress"] = f"Done: {len(report['results'])} stocks"
                    scan_status["last_universe"] = universe
                    
                except Exception as e:
                    import traceback
                    print(f"Scan error: {e}")
                    traceback.print_exc()
                    scan_status["is_scanning"] = False
                    scan_status["progress"] = f"Error: {e}"
            
            threading.Thread(target=run_scan, daemon=True).start()
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({
                "status": "scan_started",
                "universe": universe,
                "workers": workers,
                "message": f"Scanning {universe} in background, dashboard will auto-refresh",
                "total": 503 if universe=="sp500" else 6924 if universe=="all_common" else 0
            }).encode())
            return
        
        # API: status
        if path == "/api/status":
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            # Also read dashboard_status.json if exists
            try:
                with open("dashboard_status.json") as f:
                    dash_status = json.load(f)
            except:
                dash_status = {}
            
            combined = {**scan_status, "dashboard": dash_status}
            self.wfile.write(json.dumps(combined).encode())
            return
        
        # API: universes list
        if path == "/api/universes":
            try:
                with open("universes/universes.json") as f:
                    uni = json.load(f)
                counts = uni.get('counts', {})
            except:
                counts = {"sp500":503, "all_common":6924, "all_us":12480}
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(counts).encode())
            return
        
        # Serve dashboard as default for /
        if path == "/" or path == "/dashboard" or path == "/dashboard/":
            self.path = "/dashboard/index.html"
        
        # Enable CORS for all
        return http.server.SimpleHTTPRequestHandler.do_GET(self)
    
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
        super().end_headers()

if __name__ == "__main__":
    os.chdir("/home/user")  # serve from workspace root
    
    # Ensure latest dashboard built
    try:
        import build_dashboard
        if os.path.exists("latest_report.json"):
            build_dashboard.build_dashboard_with_embedded_data()
    except Exception as e:
        print(f"Pre-build dashboard error: {e}")
    
    print(f"""
╔══════════════════════════════════════════════════════╗
║   ProTrader AI Server v2.1 - Mobile Fixed            ║
║   Port: {PORT}                                            ║
║   Dashboard: http://localhost:{PORT}/                     ║
║   Mobile:    http://localhost:{PORT}/dashboard/mobile.html ║
║   Standalone (works as file://): dashboard/standalone.html ║
║                                                      ║
║   Scan API:                                          ║
║   /api/scan?universe=sp500&workers=20               ║
║   /api/scan?universe=all_common&workers=30          ║
║   /api/status                                        ║
║                                                      ║
║   Now Scan Now button in dashboard WORKS!            ║
╚══════════════════════════════════════════════════════╝
    """)
    
    with socketserver.TCPServer(("0.0.0.0", PORT), TradingHandler) as httpd:
        print(f"Serving at 0.0.0.0:{PORT} - Open http://localhost:{PORT} in browser")
        print(f"For phone: use http://YOUR_COMPUTER_IP:{PORT}")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped")
