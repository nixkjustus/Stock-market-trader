import yfinance as yf

class FundamentalAnalyzer:
    def analyze(self, ticker):
        try:
            stock = yf.Ticker(ticker)
            info = stock.info
            
            # Avoid crash if info empty
            if not info or 'currentPrice' not in info and 'regularMarketPrice' not in info:
                return {"status": "limited", "score_adj": 0, "reasons": ["Fundamental data unavailable"], "data": {}}
            
            reasons = []
            score_adj = 0
            data = {}
            
            pe = info.get('trailingPE')
            forward_pe = info.get('forwardPE')
            peg = info.get('pegRatio')
            profit_margin = info.get('profitMargins')
            revenue_growth = info.get('revenueGrowth')
            earnings_growth = info.get('earningsGrowth')
            debt_to_equity = info.get('debtToEquity')
            roe = info.get('returnOnEquity')
            target_price = info.get('targetMeanPrice')
            current_price = info.get('currentPrice') or info.get('regularMarketPrice')
            recommendation = info.get('recommendationKey')
            
            data = {
                "pe": pe,
                "forward_pe": forward_pe,
                "peg": peg,
                "profit_margin": profit_margin,
                "revenue_growth": revenue_growth,
                "earnings_growth": earnings_growth,
                "debt_to_equity": debt_to_equity,
                "roe": roe,
                "target_price": target_price,
                "current_price": current_price,
                "recommendation": recommendation,
                "sector": info.get('sector'),
                "industry": info.get('industry')
            }
            
            # P/E analysis
            if pe:
                if pe < 15:
                    score_adj += 3
                    reasons.append(f"P/E {pe:.1f} - Undervalued")
                elif pe > 40:
                    score_adj -= 3
                    reasons.append(f"P/E {pe:.1f} - Overvalued high")
                else:
                    reasons.append(f"P/E {pe:.1f} - Reasonable")
            
            # PEG
            if peg:
                if peg < 1:
                    score_adj += 4
                    reasons.append(f"PEG {peg:.2f} excellent - growth undervalued")
                elif peg > 2:
                    score_adj -= 2
                    reasons.append(f"PEG {peg:.2f} high")
            
            # Profitability
            if profit_margin and profit_margin > 0.2:
                score_adj += 3
                reasons.append(f"Profit margin {profit_margin*100:.1f}% strong")
            elif profit_margin and profit_margin < 0:
                score_adj -= 5
                reasons.append(f"Profit margin {profit_margin*100:.1f}% negative - unprofitable")
            
            # Growth
            if revenue_growth and revenue_growth > 0.15:
                score_adj += 4
                reasons.append(f"Revenue growth {revenue_growth*100:.1f}% strong")
            elif revenue_growth and revenue_growth < 0:
                score_adj -= 4
                reasons.append(f"Revenue declining {revenue_growth*100:.1f}%")
            
            if earnings_growth and earnings_growth > 0.2:
                score_adj += 3
                reasons.append(f"Earnings growth {earnings_growth*100:.1f}% strong")
            
            # Target price upside
            if target_price and current_price:
                upside = (target_price - current_price) / current_price * 100
                data['upside'] = upside
                if upside > 20:
                    score_adj += 5
                    reasons.append(f"Analyst target ${target_price:.2f} -> {upside:+.1f}% upside")
                elif upside < -10:
                    score_adj -= 5
                    reasons.append(f"Analyst target ${target_price:.2f} -> {upside:+.1f}% downside risk")
                else:
                    reasons.append(f"Analyst target ${target_price:.2f} -> {upside:+.1f}% upside")
            
            # Recommendation
            if recommendation:
                if recommendation in ['buy', 'strong_buy']:
                    score_adj += 2
                    reasons.append(f"Analyst consensus: {recommendation}")
                elif recommendation in ['sell', 'strong_sell']:
                    score_adj -= 3
                    reasons.append(f"Analyst consensus: {recommendation}")
            
            # Debt
            if debt_to_equity and debt_to_equity > 200:
                score_adj -= 2
                reasons.append(f"High debt-to-equity {debt_to_equity:.0f}%")
            
            return {
                "status": "ok",
                "score_adj": score_adj,
                "reasons": reasons,
                "data": data
            }
        except Exception as e:
            return {"status": "error", "score_adj": 0, "reasons": [f"Fundamentals error: {str(e)}"], "data": {}}
