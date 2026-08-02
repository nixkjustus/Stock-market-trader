import pandas as pd
import numpy as np

class TechnicalAnalyzer:
    def __init__(self, df):
        self.df = df.copy()
        
    def add_all_indicators(self):
        df = self.df
        # Moving Averages
        df['SMA_20'] = df['Close'].rolling(20).mean()
        df['SMA_50'] = df['Close'].rolling(50).mean()
        df['SMA_200'] = df['Close'].rolling(200).mean()
        df['EMA_9'] = df['Close'].ewm(span=9).mean()
        df['EMA_21'] = df['Close'].ewm(span=21).mean()
        df['EMA_50'] = df['Close'].ewm(span=50).mean()
        
        # RSI
        df['RSI'] = self._rsi(df['Close'], 14)
        
        # MACD
        ema12 = df['Close'].ewm(span=12).mean()
        ema26 = df['Close'].ewm(span=26).mean()
        df['MACD'] = ema12 - ema26
        df['MACD_Signal'] = df['MACD'].ewm(span=9).mean()
        df['MACD_Hist'] = df['MACD'] - df['MACD_Signal']
        
        # Bollinger Bands
        df['BB_Mid'] = df['Close'].rolling(20).mean()
        std = df['Close'].rolling(20).std()
        df['BB_Upper'] = df['BB_Mid'] + 2*std
        df['BB_Lower'] = df['BB_Mid'] - 2*std
        df['BB_Width'] = (df['BB_Upper'] - df['BB_Lower']) / df['BB_Mid']
        df['BB_Position'] = (df['Close'] - df['BB_Lower']) / (df['BB_Upper'] - df['BB_Lower'])
        
        # ATR
        df['ATR'] = self._atr(df, 14)
        
        # Stochastic
        df['Stoch_K'], df['Stoch_D'] = self._stochastic(df, 14, 3)
        
        # Volume indicators
        df['Vol_SMA_20'] = df['Volume'].rolling(20).mean()
        df['Vol_Ratio'] = df['Volume'] / df['Vol_SMA_20']
        df['OBV'] = self._obv(df)
        
        # ADX approximation
        df['ADX'] = self._adx(df, 14)
        
        # VWAP (for intraday)
        df['VWAP'] = (df['Close'] * df['Volume']).cumsum() / df['Volume'].cumsum()
        
        # Support / Resistance
        df['Recent_High'] = df['High'].rolling(20).max()
        df['Recent_Low'] = df['Low'].rolling(20).min()
        
        return df

    def _rsi(self, series, period=14):
        delta = series.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))
    
    def _atr(self, df, period=14):
        hl = df['High'] - df['Low']
        hc = (df['High'] - df['Close'].shift()).abs()
        lc = (df['Low'] - df['Close'].shift()).abs()
        tr = pd.concat([hl, hc, lc], axis=1).max(axis=1)
        return tr.rolling(period).mean()
    
    def _stochastic(self, df, k_period=14, d_period=3):
        low_min = df['Low'].rolling(k_period).min()
        high_max = df['High'].rolling(k_period).max()
        k = 100 * (df['Close'] - low_min) / (high_max - low_min)
        d = k.rolling(d_period).mean()
        return k, d
    
    def _obv(self, df):
        obv = (np.sign(df['Close'].diff()) * df['Volume']).fillna(0).cumsum()
        return obv
    
    def _adx(self, df, period=14):
        # Simplified ADX
        plus_dm = df['High'].diff()
        minus_dm = df['Low'].diff().multiply(-1)
        plus_dm[plus_dm < 0] = 0
        minus_dm[minus_dm < 0] = 0
        tr = self._atr(df, 1)
        atr = tr.rolling(period).mean()
        plus_di = 100 * (plus_dm.rolling(period).mean() / atr)
        minus_di = 100 * (minus_dm.rolling(period).mean() / atr)
        dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
        adx = dx.rolling(period).mean()
        return adx

    def generate_signals(self, df):
        last = df.iloc[-1]
        prev = df.iloc[-2] if len(df) > 1 else last
        
        signals = []
        score = 50  # neutral start
        reasons = []
        
        # Trend Analysis
        if last['EMA_9'] > last['EMA_21'] > last['EMA_50']:
            signals.append("BULLISH_TREND_STRONG")
            score += 15
            reasons.append("EMA 9 > 21 > 50 - Strong uptrend")
        elif last['EMA_9'] > last['EMA_21']:
            signals.append("BULLISH_TREND_WEAK")
            score += 7
            reasons.append("EMA 9 > 21 - Weak uptrend")
        elif last['EMA_9'] < last['EMA_21'] < last['EMA_50']:
            signals.append("BEARISH_TREND_STRONG")
            score -= 15
            reasons.append("EMA 9 < 21 < 50 - Strong downtrend")
        elif last['EMA_9'] < last['EMA_21']:
            signals.append("BEARISH_TREND_WEAK")
            score -= 7
            reasons.append("EMA 9 < 21 - Weak downtrend")
        
        # Price vs SMA200
        if last['Close'] > last['SMA_200']:
            score += 5
            reasons.append(f"Price above SMA200 - Long-term bullish")
        else:
            score -= 5
            reasons.append(f"Price below SMA200 - Long-term bearish")
        
        # RSI
        if last['RSI'] < 30:
            signals.append("OVERSOLD_RSI")
            score += 12
            reasons.append(f"RSI {last['RSI']:.1f} oversold - Potential bounce")
        elif last['RSI'] > 70:
            signals.append("OVERBOUGHT_RSI")
            score -= 12
            reasons.append(f"RSI {last['RSI']:.1f} overbought - Potential pullback")
        elif 40 < last['RSI'] < 60:
            reasons.append(f"RSI {last['RSI']:.1f} neutral")
        elif last['RSI'] > 55:
            score += 3
            reasons.append(f"RSI {last['RSI']:.1f} bullish momentum")
        elif last['RSI'] < 45:
            score -= 3
            reasons.append(f"RSI {last['RSI']:.1f} bearish momentum")
        
        # MACD
        if last['MACD'] > last['MACD_Signal'] and prev['MACD'] <= prev['MACD_Signal']:
            signals.append("MACD_BULL_CROSS")
            score += 10
            reasons.append("MACD bullish crossover")
        elif last['MACD'] < last['MACD_Signal'] and prev['MACD'] >= prev['MACD_Signal']:
            signals.append("MACD_BEAR_CROSS")
            score -= 10
            reasons.append("MACD bearish crossover")
        elif last['MACD'] > last['MACD_Signal']:
            score += 4
            reasons.append("MACD above signal - bullish momentum")
        else:
            score -= 4
            reasons.append("MACD below signal - bearish momentum")
        
        # Bollinger
        if last['BB_Position'] < 0.1:
            score += 8
            reasons.append(f"Near BB lower ({last['BB_Position']:.2f}) - oversold bounce setup")
        elif last['BB_Position'] > 0.9:
            score -= 8
            reasons.append(f"Near BB upper ({last['BB_Position']:.2f}) - overbought fade setup")
        
        if last['BB_Width'] < df['BB_Width'].rolling(50).mean().iloc[-1] * 0.7:
            signals.append("BB_SQUEEZE")
            reasons.append("Bollinger squeeze - volatility expansion coming")
        
        # Volume
        if last['Vol_Ratio'] > 1.5:
            if last['Close'] > prev['Close']:
                score += 6
                reasons.append(f"High volume {last['Vol_Ratio']:.1f}x up day - strong buying")
            else:
                score -= 6
                reasons.append(f"High volume {last['Vol_Ratio']:.1f}x down day - strong selling")
        
        # VWAP
        if last['Close'] > last['VWAP']:
            score += 4
            reasons.append("Price above VWAP - intraday bullish")
        else:
            score -= 4
            reasons.append("Price below VWAP - intraday bearish")
        
        # Stochastic
        if last['Stoch_K'] < 20 and last['Stoch_D'] < 20:
            score += 5
            reasons.append(f"Stoch oversold K:{last['Stoch_K']:.1f} D:{last['Stoch_D']:.1f}")
        elif last['Stoch_K'] > 80 and last['Stoch_D'] > 80:
            score -= 5
            reasons.append(f"Stoch overbought K:{last['Stoch_K']:.1f} D:{last['Stoch_D']:.1f}")
        
        # ADX Trend Strength
        if last['ADX'] > 25:
            reasons.append(f"ADX {last['ADX']:.1f} - Strong trend")
        else:
            reasons.append(f"ADX {last['ADX']:.1f} - Weak / ranging market")
        
        # Support Resistance
        dist_to_high = (last['Recent_High'] - last['Close']) / last['Close'] * 100
        dist_to_low = (last['Close'] - last['Recent_Low']) / last['Close'] * 100
        reasons.append(f"Distance to 20-bar high: +{dist_to_high:.2f}%, to low: -{dist_to_low:.2f}%")
        
        # Clamp score 0-100
        score = max(0, min(100, score))
        
        # Decision
        if score >= 70:
            action = "STRONG_BUY" if score >= 80 else "BUY"
        elif score <= 30:
            action = "STRONG_SELL" if score <= 20 else "SELL"
        else:
            action = "HOLD"
        
        return {
            "score": int(score),
            "action": action,
            "signals": signals,
            "reasons": reasons,
            "indicators": {
                "RSI": float(last['RSI']) if pd.notna(last['RSI']) else None,
                "MACD": float(last['MACD']) if pd.notna(last['MACD']) else None,
                "MACD_Signal": float(last['MACD_Signal']) if pd.notna(last['MACD_Signal']) else None,
                "EMA_9": float(last['EMA_9']),
                "EMA_21": float(last['EMA_21']),
                "EMA_50": float(last['EMA_50']),
                "SMA_200": float(last['SMA_200']),
                "BB_Position": float(last['BB_Position']) if pd.notna(last['BB_Position']) else None,
                "ATR": float(last['ATR']) if pd.notna(last['ATR']) else None,
                "Vol_Ratio": float(last['Vol_Ratio']) if pd.notna(last['Vol_Ratio']) else None,
                "VWAP": float(last['VWAP']),
                "ADX": float(last['ADX']) if pd.notna(last['ADX']) else None,
                "Close": float(last['Close'])
            }
        }
