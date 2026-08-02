import yfinance as yf
import pandas as pd

class MarketContextAnalyzer:
    def __init__(self):
        self.market_tickers = {
            "SPY": "S&P 500",
            "QQQ": "Nasdaq",
            "DIA": "Dow",
            "IWM": "Russell 2000",
            "VIX": "Fear Index",
            "TLT": "Bonds",
            "DXY": "Dollar",
        }
    
    def get_market_overview(self):
        result = {}
        reasons = []
        market_score_adj = 0
        
        try:
            for ticker in ["SPY", "QQQ", "VIX"]:
                data = yf.Ticker(ticker).history(period="5d", interval="1d")
                if len(data) < 2:
                    continue
                last = data.iloc[-1]
                prev = data.iloc[-2]
                change = (last['Close'] - prev['Close']) / prev['Close'] * 100
                
                result[ticker] = {
                    "price": float(last['Close']),
                    "change_pct": round(change, 2),
                    "volume": float(last['Volume'])
                }
            
            # SPY analysis
            if "SPY" in result:
                if result["SPY"]["change_pct"] > 1:
                    reasons.append(f"SPY up {result['SPY']['change_pct']}% - Risk ON, bullish market")
                    market_score_adj += 5
                elif result["SPY"]["change_pct"] < -1:
                    reasons.append(f"SPY down {result['SPY']['change_pct']}% - Risk OFF, bearish market")
                    market_score_adj -= 5
                else:
                    reasons.append(f"SPY {result['SPY']['change_pct']}% - Market neutral")
            
            # VIX analysis
            if "VIX" in result:
                vix_price = result["VIX"]["price"]
                if vix_price > 30:
                    reasons.append(f"VIX {vix_price:.1f} HIGH - Extreme fear, high volatility, caution")
                    market_score_adj -= 4
                elif vix_price > 20:
                    reasons.append(f"VIX {vix_price:.1f} elevated - Increased fear")
                    market_score_adj -= 2
                elif vix_price < 15:
                    reasons.append(f"VIX {vix_price:.1f} low - Complacency, possible toppy")
                    market_score_adj += 2
                else:
                    reasons.append(f"VIX {vix_price:.1f} normal")
            
            # QQQ vs SPY = tech strength
            if "QQQ" in result and "SPY" in result:
                if result["QQQ"]["change_pct"] > result["SPY"]["change_pct"] + 0.5:
                    reasons.append("Tech leading (QQQ > SPY) - Growth bullish")
                    market_score_adj += 2
                elif result["SPY"]["change_pct"] > result["QQQ"]["change_pct"] + 0.5:
                    reasons.append("Defensive rotation, Tech lagging - Value favored")
                    market_score_adj -= 1
            
            # Determine regime
            if market_score_adj >= 5:
                regime = "BULLISH"
            elif market_score_adj <= -5:
                regime = "BEARISH"
            elif abs(market_score_adj) <= 2:
                regime = "NEUTRAL / CHOPPY"
            else:
                regime = "MIXED"
            
        except Exception as e:
            reasons.append(f"Market context error: {e}")
            regime = "UNKNOWN"
        
        return {
            "market_data": result,
            "score_adj": market_score_adj,
            "reasons": reasons,
            "regime": regime
        }
