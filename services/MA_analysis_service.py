import pandas as pd
import numpy as np

class AnalysisService:
    def __init__(self):
        pass

    def calculate_rsi(self, series, period=14):
        """Menghitung Relative Strength Index (RSI)"""
        delta = series.diff()
        gain = (delta.where(delta > 0, 0)).fillna(0)
        loss = (-delta.where(delta < 0, 0)).fillna(0)

        # Gunakan Exponential Weighted Moving Average (EWMA) ala Wilder
        avg_gain = gain.ewm(com=period-1, min_periods=period).mean()
        avg_loss = loss.ewm(com=period-1, min_periods=period).mean()

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

    def apply_strategy(self, df: pd.DataFrame, fast_window=50, slow_window=200):
        """
        Menggabungkan MA Crossover dengan RSI.
        """
        if 'Close' not in df.columns:
            print("Error: Kolom 'Close' tidak ditemukan")
            return df

        data = df.copy()

        # 1. Hitung Moving Average
        data[f'MA_{fast_window}'] = data['Close'].rolling(window=fast_window).mean()
        data[f'MA_{slow_window}'] = data['Close'].rolling(window=slow_window).mean()

        # 2. Hitung RSI (Period 14 standar)
        data['RSI'] = self.calculate_rsi(data['Close'], period=14)

        # 3. Logika Sinyal Dasar (MA Crossover)
        # 1 = Bullish zone, 0 = Bearish zone
        data['MA_Signal'] = np.where(
            data[f'MA_{fast_window}'] > data[f'MA_{slow_window}'], 1.0, 0.0
        )

        # 4. Deteksi Perpotongan (Crossover)
        data['Position'] = data['MA_Signal'].diff()

        return data

    def get_last_signal(self, df: pd.DataFrame):
        if df.empty: return "No Data"
        last = df.iloc[-1]
        
        trend = "BULLISH" if last['MA_Signal'] == 1 else "BEARISH"
        rsi_val = last['RSI']
        
        rsi_status = "Netral"
        if rsi_val > 70: rsi_status = "Overbought (Mahal)"
        elif rsi_val < 30: rsi_status = "Oversold (Murah)"
        
        return f"{trend} | RSI: {rsi_val:.1f} ({rsi_status})"