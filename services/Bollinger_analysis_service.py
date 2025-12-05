import pandas as pd
import numpy as np

class BollingerStrategy:
    def __init__(self):
        pass

    def calculate_rsi(self, series, period=14):
        """Menghitung RSI"""
        delta = series.diff()
        gain = (delta.where(delta > 0, 0)).fillna(0)
        loss = (-delta.where(delta < 0, 0)).fillna(0)
        avg_gain = gain.ewm(com=period-1, min_periods=period).mean()
        avg_loss = loss.ewm(com=period-1, min_periods=period).mean()
        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))

    def apply_strategy(self, df: pd.DataFrame, bb_period=20, std_dev=2):
        """
        Strategi Mean Reversion: Bollinger Bands + RSI
        """
        if 'Close' not in df.columns:
            return df

        data = df.copy()

        # 1. Hitung Bollinger Bands
        # Middle Band = Simple Moving Average (SMA) 20
        data['BB_Middle'] = data['Close'].rolling(window=bb_period).mean()
        # Standar Deviasi
        data['BB_Std'] = data['Close'].rolling(window=bb_period).std()
        
        # Upper Band = Middle + (2 * Std Dev)
        data['BB_Upper'] = data['BB_Middle'] + (std_dev * data['BB_Std'])
        # Lower Band = Middle - (2 * Std Dev)
        data['BB_Lower'] = data['BB_Middle'] - (std_dev * data['BB_Std'])

        # 2. Hitung RSI
        data['RSI'] = self.calculate_rsi(data['Close'])

        # 3. Logika Sinyal (Signal Logic)
        # 0 = Hold, 1 = Buy Signal, -1 = Sell Signal
        data['Signal'] = 0

        # --- SINYAL BELI (Entry) ---
        # Syarat: Harga tembus Lower Band (Murah) DAN RSI < 35 (Oversold)
        # Kita pakai RSI 35 agar sedikit lebih longgar dari 30
        buy_condition = (data['Close'] < data['BB_Lower']) & (data['RSI'] < 35)
        
        # --- SINYAL JUAL (Exit) ---
        # Syarat: Harga tembus Upper Band (Mahal) ATAU RSI > 70 (Overbought)
        sell_condition = (data['Close'] > data['BB_Upper']) | (data['RSI'] > 70)

        # Terapkan kondisi
        data.loc[buy_condition, 'Signal'] = 1
        data.loc[sell_condition, 'Signal'] = -1

        # 4. Position (Untuk Backtester)
        # Berbeda dengan MA Crossover yang sinyalnya bersambung (1, 1, 1...), 
        # Mean Reversion sinyalnya sesaat (impulses).
        # Kita namakan kolom ini 'Position' agar kompatibel dengan Backtester.py Tuan.
        data['Position'] = data['Signal']

        return data