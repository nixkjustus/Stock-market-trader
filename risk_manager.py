import math

class RiskManager:
    def __init__(self, account_size=10000, risk_per_trade_percent=1.0):
        self.account_size = account_size
        self.risk_percent = risk_per_trade_percent
    
    def calculate_plan(self, ticker, current_price, atr, action, confidence):
        if not current_price or not atr:
            return None
        
        risk_amount = self.account_size * (self.risk_percent / 100)
        
        # Stop loss based on ATR x 1.5
        atr_stop = atr * 1.5
        
        # Also use % fallback
        percent_stop = current_price * 0.03
        
        stop_distance = max(atr_stop, percent_stop)
        
        # Take Profit 2:1 and 3:1
        if action in ['BUY', 'STRONG_BUY']:
            stop_loss = current_price - stop_distance
            take_profit_1 = current_price + stop_distance * 2
            take_profit_2 = current_price + stop_distance * 3
            direction = "LONG"
        elif action in ['SELL', 'STRONG_SELL']:
            stop_loss = current_price + stop_distance
            take_profit_1 = current_price - stop_distance * 2
            take_profit_2 = current_price - stop_distance * 3
            direction = "SHORT"
        else:
            return {
                "direction": "NEUTRAL",
                "note": "No trade - HOLD",
                "position_size": 0,
                "shares": 0,
                "stop_loss": None,
                "take_profit_1": None,
                "take_profit_2": None,
                "risk_reward": None,
                "risk_amount": 0
            }
        
        # Position sizing: risk_amount / stop_distance
        shares = math.floor(risk_amount / stop_distance) if stop_distance > 0 else 0
        position_size = shares * current_price
        
        # Don't exceed 25% of account in single position
        max_position = self.account_size * 0.25
        if position_size > max_position:
            shares = math.floor(max_position / current_price)
            position_size = shares * current_price
        
        # Kelly-ish: scale down if low confidence
        confidence_factor = confidence / 100
        shares = math.floor(shares * confidence_factor)
        position_size = shares * current_price
        
        rr1 = abs(take_profit_1 - current_price) / abs(current_price - stop_loss) if stop_loss != current_price else 0
        rr2 = abs(take_profit_2 - current_price) / abs(current_price - stop_loss) if stop_loss != current_price else 0
        
        return {
            "direction": direction,
            "shares": shares,
            "position_size": round(position_size, 2),
            "position_pct": round(position_size / self.account_size * 100, 2) if self.account_size else 0,
            "stop_loss": round(stop_loss, 2),
            "take_profit_1": round(take_profit_1, 2),
            "take_profit_2": round(take_profit_2, 2),
            "stop_pct": round(abs(current_price - stop_loss)/current_price*100, 2),
            "risk_amount": round(risk_amount, 2),
            "risk_reward_1": round(rr1, 2),
            "risk_reward_2": round(rr2, 2),
            "atr": round(atr, 2)
        }
