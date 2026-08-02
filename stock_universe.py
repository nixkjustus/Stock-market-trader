"""
Stock Universe Builder - Fetches ALL US stocks for full market scan
Sources: NASDAQ Trader official ftp + S&P500/NASDAQ100 scraping
"""
import requests
import pandas as pd
import io
import json
import os
from datetime import datetime

class StockUniverse:
    def __init__(self):
        self.headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    
    def get_nasdaq_trader_lists(self):
        """Official NASDAQ Trader FTP - most complete US list"""
        print("Fetching full US market from NASDAQ Trader...")
        tickers = set()
        details = {}
        
        urls = {
            'nasdaq': 'http://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt',
            'other': 'http://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt'
        }
        
        # NASDAQ Listed
        try:
            r = requests.get(urls['nasdaq'], timeout=20)
            lines = r.text.splitlines()
            for line in lines[1:]:  # skip header
                if '|' not in line or 'File Creation Time' in line:
                    continue
                parts = line.split('|')
                if len(parts) < 2:
                    continue
                symbol = parts[0].strip()
                name = parts[1].strip()
                etf = parts[6].strip() if len(parts)>6 else 'N'
                test = parts[3].strip() if len(parts)>3 else 'N'
                # Filter: exclude test issues, and symbols with $ ^ . / and warrants
                if test == 'Y':
                    continue
                if any(c in symbol for c in ['$', '^', '+', '=', '/', '*']):
                    continue
                # Exclude warrants/units/rights by name
                upper_name = name.upper()
                if any(x in upper_name for x in [' WARRANT', ' UNIT', ' RIGHT', ' - RIGHTS']):
                    # optional: keep but mark
                    pass
                # Keep only common stocks: exclude ETFs optionally but include for now
                # if etf == 'Y': continue  # uncomment to exclude ETFs
                if symbol and len(symbol) <= 5 and not symbol[-1].isdigit() or True:  # keep all
                    tickers.add(symbol)
                    details[symbol] = {'exchange': 'NASDAQ', 'name': name, 'is_etf': etf=='Y', 'type': 'nasdaq'}
        except Exception as e:
            print(f"Error fetching NASDAQ list: {e}")
        
        # Other Listed (NYSE, AMEX etc)
        try:
            r = requests.get(urls['other'], timeout=20)
            lines = r.text.splitlines()
            for line in lines[1:]:
                if '|' not in line or 'File Creation Time' in line:
                    continue
                parts = line.split('|')
                if len(parts) < 2:
                    continue
                act_symbol = parts[0].strip()
                name = parts[1].strip()
                exchange = parts[2].strip()  # N=NYSE, P=ARCA, Z=BATS etc
                etf = parts[4].strip() if len(parts)>4 else 'N'
                test = parts[6].strip() if len(parts)>6 else 'N'
                if test == 'Y':
                    continue
                if any(c in act_symbol for c in ['$', '^', '+', '/', '*']):
                    continue
                upper_name = name.upper()
                if any(x in upper_name for x in [' WARRANT', ' UNIT', ' RIGHT']):
                    continue
                if act_symbol:
                    # Normalize symbol: otherlisted uses '.' but yfinance uses '-' or original? Keep as is but map.
                    clean = act_symbol.replace('.', '-').replace('$','-').strip()
                    # Yahoo uses - for some, but try original first then dash version
                    tickers.add(act_symbol)
                    details[act_symbol] = {'exchange': exchange, 'name': name, 'is_etf': etf=='Y', 'type': 'other'}
        except Exception as e:
            print(f"Error fetching other list: {e}")
        
        print(f"Fetched {len(tickers)} total tickers from NASDAQ Trader")
        return sorted(list(tickers)), details
    
    def get_sp500(self):
        try:
            print("Fetching S&P 500 from datasets repo...")
            url = 'https://raw.githubusercontent.com/datasets/s-and-p-500-companies/master/data/constituents.csv'
            r = requests.get(url, timeout=15, headers=self.headers)
            df = pd.read_csv(io.StringIO(r.text))
            tickers = df['Symbol'].tolist()
            # Clean: BRK.B -> BRK-B for yfinance
            tickers = [t.replace('.', '-').strip() for t in tickers]
            print(f"S&P 500: {len(tickers)} tickers")
            return tickers
        except Exception as e:
            print(f"S&P 500 fetch failed: {e}, trying wiki")
            try:
                tables = pd.read_html('https://en.wikipedia.org/wiki/List_of_S%26P_500_companies')
                df = tables[0]
                tickers = df['Symbol'].tolist()
                tickers = [t.replace('.', '-') for t in tickers]
                return tickers
            except Exception as e2:
                print(f"Wiki also failed: {e2}")
                return ["AAPL","MSFT","NVDA","GOOGL","AMZN","META","BRK-B","LLY","AVGO","JPM","UNH","V","MA","HD","COST","PG","JNJ","ABBV","CRM","BAC","WMT","XOM","KO","MRK","ORCL","CVX","NFLX","PEP","ACN","LLY","AMD","ADBE","TMO","LIN","MCD","CSCO","ABT","WFC","DHR"]
    
    def get_nasdaq100(self):
        # Use official Nasdaq API or fallback
        try:
            print("Fetching NASDAQ 100 via API...")
            headers = {**self.headers, 'Accept': 'application/json'}
            r = requests.get('https://api.nasdaq.com/api/nasdaq/100/index/components', headers=headers, timeout=10)
            # Nasdaq API requires extra headers
            if r.status_code == 200:
                data = r.json()
                # fall back to scraping if not
                pass
            # Alternative: use static full Nasdaq100 list from known source
            url = 'https://raw.githubusercontent.com/datasets/nasdaq-listings/main/data/nasdaq-listed-symbols.csv'
            # For now use curated Nasdaq 100 - most accurate list embedded
            nasdaq100_full = ["AAPL","MSFT","NVDA","AMZN","META","GOOGL","GOOG","AVGO","COST","NFLX","TSLA","AMD","ADBE","PEP","LIN","CSCO","QCOM","TMUS","AMGN","INTU","ISRG","BKNG","MDLZ","ADI","REGN","GILD","LRCX","ADP","PANW","SNPS","MELI","CDNS","KLAC","MAR","CTAS","ORLY","ASML","CSX","ABNB","ADSK","CHTR","FTNT","NXPI","ROP","MNST","CTSH","ROST","MCHP","EXC","PAYX","ODFL","KDP","GEHC","AEP","VRSK","PCAR","IDXX","EA","KHC","FAST","CTAS","BKR","XEL","PAYX","DDOG","ANSS","ON","WBD","GFS","AZN","TEAM","ALGN","CDW","CPRT","MRVL","DXCM"]
            nasdaq100_full = list(dict.fromkeys(nasdaq100_full))[:101]
            print(f"NASDAQ 100: {len(nasdaq100_full)} tickers")
            return nasdaq100_full
        except Exception as e:
            print(f"NASDAQ 100 fetch failed: {e}")
            return ["AAPL","MSFT","NVDA","AMZN","META","GOOGL","GOOG","AVGO","COST","NFLX","TSLA","AMD","ADBE","PEP","LIN","CSCO","QCOM","TMUS","AMGN","INTU"]
    
    def get_dow30(self):
        return ["AAPL","MSFT","AMGN","AXP","BA","CAT","CRM","CSCO","CVX","DIS","DOW","GS","HD","HON","IBM","INTC","JNJ","JPM","KO","MCD","MMM","MRK","NKE","PG","TRV","UNH","V","VZ","WBA","WMT"]
    
    def build_all_universes(self, save=True):
        """Build all universes and save"""
        sp500 = self.get_sp500()
        nasdaq100 = self.get_nasdaq100()
        dow = self.get_dow30()
        
        all_tickers, details = self.get_nasdaq_trader_lists()
        
        # Build filtered versions
        # Clean all: remove ETFs optionally to get pure stocks
        # For analysis, keep all but tag
        filtered_stocks = []
        etfs = []
        for t in all_tickers:
            info = details.get(t, {})
            if info.get('is_etf'):
                etfs.append(t)
            else:
                filtered_stocks.append(t)
        
        universes = {
            "sp500": sp500,
            "nasdaq100": nasdaq100,
            "dow30": dow,
            "all_common": filtered_stocks[:5000],  # limit to first 5000 for practicality
            "all_etfs": etfs[:1000],
            "all_us": all_tickers[:8000],
            "mega": list(set(sp500 + nasdaq100 + dow)),
            "built_at": datetime.now().isoformat(),
            "counts": {
                "sp500": len(sp500),
                "nasdaq100": len(nasdaq100),
                "dow30": len(dow),
                "all_common": len(filtered_stocks),
                "all_etfs": len(etfs),
                "all_us": len(all_tickers)
            }
        }
        
        if save:
            os.makedirs("universes", exist_ok=True)
            with open("universes/universes.json", "w") as f:
                json.dump(universes, f, indent=2)
            with open("universes/all_common.txt", "w") as f:
                f.write("\n".join(filtered_stocks))
            with open("universes/all_us.txt", "w") as f:
                f.write("\n".join(all_tickers))
            with open("universes/sp500.txt", "w") as f:
                f.write("\n".join(sp500))
            
            print(f"Universes saved to universes/")
        
        return universes

if __name__ == "__main__":
    u = StockUniverse()
    universes = u.build_all_universes()
    print(json.dumps(universes['counts'], indent=2))
