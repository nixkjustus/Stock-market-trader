import yfinance as yf
import pandas as pd
import json
import datetime
from technicals import TechnicalAnalyzer
from fundamentals import FundamentalAnalyzer
from risk_manager import RiskManager
from market_context import MarketContextAnalyzer

class ProfessionalTradingAdvisor:
    def __init__(self, config_path="config.json"):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        self.watchlist = self.config['watchlist']
        self.settings = self.config['settings']
        self.risk_manager = RiskManager(
            account_size=self.settings['account_size'],
            risk_per_trade_percent=self.settings['risk_per_trade_percent']
        )
        self.fundamental_analyzer = FundamentalAnalyzer()
        self.market_analyzer = MarketContextAnalyzer()
    
    def analyze_ticker(self, ticker):
        print(f"\n{'='*60}")
        print(f"Analyzing {ticker}...")
        print(f"{'='*60}")
        
        try:
            # Fetch data
            period = self.settings.get('period', '1mo')
            interval = self.settings.get('interval', '15m')
            
            df = yf.Ticker(ticker).history(period=period, interval=interval)
            
            if df.empty or len(df) < 50:
                # fallback to 1d if intraday fails
                df = yf.Ticker(ticker).history(period="3mo", interval="1d")
                if df.empty:
                    return {"ticker": ticker, "error": "No data"}
            
            df = df.rename(columns=str.title) if 'close' in df.columns.str.lower().tolist() else df
            # Ensure standard columns
            df.columns = [col.capitalize() if col.lower() in ['open','high','low','close','volume'] else col for col in df.columns]
            
            # Technical
            tech_analyzer = TechnicalAnalyzer(df)
            df_ind = tech_analyzer.add_all_indicators()
            tech_result = tech_analyzer.generate_signals(df_ind)
            
            final_score = tech_result['score']
            all_reasons = tech_result['reasons'][:]
            
            # Fundamental adjustment
            fund_result = None
            if self.config['strategies']['use_fundamental'] and ticker not in ['SPY','QQQ','DIA','IWM','VIX','TLT']:
                fund_result = self.fundamental_analyzer.analyze(ticker)
                final_score += fund_result['score_adj']
                all_reasons.extend([f"[FUND] {r}" for r in fund_result['reasons']])
            
            final_score = max(0, min(100, final_score))
            
            # Calculate confidence
            confidence = final_score if tech_result['action'] in ['BUY','STRONG_BUY'] else 100-final_score if tech_result['action'] in ['SELL','STRONG_SELL'] else 50
            if tech_result['action'] == 'HOLD':
                confidence = 100 - abs(50 - final_score)*2
            
            # Risk plan
            risk_plan = self.risk_manager.calculate_plan(
                ticker=ticker,
                current_price=tech_result['indicators']['Close'],
                atr=tech_result['indicators']['ATR'] or tech_result['indicators']['Close']*0.02,
                action=tech_result['action'],
                confidence=confidence
            )
            
            # Generate professional summary
            summary = self._generate_professional_summary(ticker, tech_result, fund_result, risk_plan, final_score)
            
            return {
                "ticker": ticker,
                "timestamp": datetime.datetime.now().isoformat(),
                "price": tech_result['indicators']['Close'],
                "action": tech_result['action'],
                "final_score": int(final_score),
                "confidence": int(confidence),
                "technical": tech_result,
                "fundamental": fund_result,
                "risk_plan": risk_plan,
                "reasons": all_reasons,
                "summary": summary,
                "timeframe": f"{period}/{interval}"
            }
            
        except Exception as e:
            print(f"Error analyzing {ticker}: {e}")
            import traceback
            traceback.print_exc()
            return {"ticker": ticker, "error": str(e)}
    
    def _generate_professional_summary(self, ticker, tech, fund, risk, final_score):
        action = tech['action']
        close = tech['indicators']['Close']
        
        lines = []
        lines.append(f"TICKER: {ticker} @ ${close:.2f} | ACTION: {action} | SCORE: {final_score}/100")
        lines.append("")
        
        if action in ['STRONG_BUY', 'BUY']:
            lines.append(f"✅ BULLISH SETUP detected. Confidence {final_score}%")
            lines.append(f"Entry: ${close:.2f}")
            if risk and risk['stop_loss']:
                lines.append(f"Stop Loss: ${risk['stop_loss']} (-{risk['stop_pct']}%)")
                lines.append(f"TP1: ${risk['take_profit_1']} (R:R {risk['risk_reward_1']})")
                lines.append(f"TP2: ${risk['take_profit_2']} (R:R {risk['risk_reward_2']})")
                lines.append(f"Position: {risk['shares']} shares (${risk['position_size']}) = {risk['position_pct']}% of account")
        elif action in ['STRONG_SELL', 'SELL']:
            lines.append(f"🔻 BEARISH SETUP detected. Bearish score {100-final_score}%")
            lines.append(f"Short Entry / Exit Long: ${close:.2f}")
            if risk and risk['stop_loss']:
                lines.append(f"Stop Loss: ${risk['stop_loss']} (+{risk['stop_pct']}%)")
                lines.append(f"TP1: ${risk['take_profit_1']}")
                lines.append(f"TP2: ${risk['take_profit_2']}")
                if risk['shares']>0:
                    lines.append(f"Position: {risk['shares']} shares short (${risk['position_size']})")
        else:
            lines.append(f"⏸️ NEUTRAL / HOLD - Score {final_score}/100 - No high-probability edge")
            lines.append("Wait for better setup. Conserve capital.")
        
        return "\n".join(lines)
    
    def run_full_scan(self):
        print(f"\n{'#'*70}")
        print(f"# PROFESSIONAL STOCK ADVISOR - FULL SCAN START")
        print(f"# Time: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S %Z')}")
        print(f"{'#'*70}")
        
        # Market context first
        market_context = self.market_analyzer.get_market_overview()
        print("\n--- MARKET CONTEXT ---")
        for r in market_context['reasons']:
            print(f"  • {r}")
        print(f"Regime: {market_context['regime']} | Adjustment: {market_context['score_adj']}")
        
        results = []
        for ticker in self.watchlist:
            result = self.analyze_ticker(ticker)
            if "error" not in result:
                # Apply market adjustment
                result['final_score'] = max(0, min(100, result['final_score'] + market_context['score_adj']))
                result['market_context'] = market_context
                # Re-evaluate action after adjustment
                fs = result['final_score']
                if fs >= 70:
                    result['action'] = "STRONG_BUY" if fs >= 80 else "BUY"
                elif fs <= 30:
                    result['action'] = "STRONG_SELL" if fs <= 20 else "SELL"
                else:
                    result['action'] = "HOLD"
                
                results.append(result)
                
                # Print summary
                print("\n" + result['summary'])
                print("\nTop Reasons:")
                for reason in result['reasons'][:8]:
                    print(f"  - {reason}")
            else:
                print(f"Failed {ticker}: {result['error']}")
        
        # Sort by opportunity
        results_sorted = sorted(results, key=lambda x: abs(x['final_score']-50), reverse=True)
        
        print(f"\n{'='*70}")
        print("PRIORITIZED TRADE LIST (Highest conviction first):")
        print(f"{'='*70}")
        for i, r in enumerate(results_sorted, 1):
            print(f"{i}. {r['ticker']}: {r['action']} @ ${r['price']:.2f} | Score {r['final_score']} | Conf {r['confidence']}%")
            if r['risk_plan'] and r['risk_plan'].get('shares',0)>0:
                rp = r['risk_plan']
                print(f"   → {rp['direction']} {rp['shares']} shares | SL ${rp['stop_loss']} | TP1 ${rp['take_profit_1']} | R:R {rp['risk_reward_1']}")
        
        # Save reports
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        report = {
            "generated_at": datetime.datetime.now().isoformat(),
            "market_context": market_context,
            "watchlist": self.watchlist,
            "results": results_sorted,
            "account_settings": self.settings
        }
        
        with open(f"latest_report.json", "w") as f:
            json.dump(report, f, indent=2)
        
        with open(f"reports/report_{timestamp}.json", "w") as f:
            json.dump(report, f, indent=2)
        
        # Save CSV for dashboard
        try:
            df_out = pd.DataFrame([{
                "Ticker": r['ticker'],
                "Price": r['price'],
                "Action": r['action'],
                "Score": r['final_score'],
                "Confidence": r['confidence'],
                "RSI": r['technical']['indicators'].get('RSI'),
                "Vol_Ratio": r['technical']['indicators'].get('Vol_Ratio'),
                "Shares": r['risk_plan']['shares'] if r['risk_plan'] else 0,
                "Stop": r['risk_plan']['stop_loss'] if r['risk_plan'] and r['risk_plan']['stop_loss'] else None,
                "TP1": r['risk_plan']['take_profit_1'] if r['risk_plan'] and r['risk_plan']['take_profit_1'] else None,
            } for r in results_sorted])
            df_out.to_csv("latest_report.csv", index=False)
        except Exception as e:
            print(f"CSV error {e}")
        
        print(f"\nReports saved to latest_report.json and reports/report_{timestamp}.json")
        print(f"Next update in {self.settings['update_minutes']} minutes")
        
        return report
