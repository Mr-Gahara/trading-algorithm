import pandas as pd
import numpy as np

class AdaptiveStrategy:
    def __init__(self):
        pass

    # --- RUMUS INDIKATOR (Tidak Berubah) ---
    def calculate_macd(self, df, fast=12, slow=26, signal=9):
        exp1 = df['Close'].ewm(span=fast, adjust=False).mean()
        exp2 = df['Close'].ewm(span=slow, adjust=False).mean()
        macd_line = exp1 - exp2
        signal_line = macd_line.ewm(span=signal, adjust=False).mean()
        return macd_line, signal_line

    def calculate_stochastic(self, df, k_period=14, d_period=3):
        low_min = df['Low'].rolling(window=k_period).min()
        high_max = df['High'].rolling(window=k_period).max()
        k_line = 100 * ((df['Close'] - low_min) / (high_max - low_min))
        d_line = k_line.rolling(window=d_period).mean()
        return k_line, d_line

    def calculate_adx(self, df, period=14):
        plus_dm = df['High'].diff()
        minus_dm = df['Low'].diff()
        plus_dm = plus_dm.where((plus_dm > minus_dm) & (plus_dm > 0), 0.0)
        minus_dm = minus_dm.where((minus_dm > plus_dm) & (minus_dm > 0), 0.0)
        tr1 = df['High'] - df['Low']
        tr2 = (df['High'] - df['Close'].shift(1)).abs()
        tr3 = (df['Low'] - df['Close'].shift(1)).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean()
        plus_di = 100 * (plus_dm.ewm(alpha=1/period).mean() / atr)
        minus_di = 100 * (abs(minus_dm.ewm(alpha=1/period).mean()) / atr)
        dx = (abs(plus_di - minus_di) / abs(plus_di + minus_di)) * 100
        adx = dx.rolling(window=period).mean()
        return adx

    def calculate_ema(self, df, span=200):
        return df['Close'].ewm(span=span, adjust=False).mean()

    # --- LOGIKA UTAMA (DIROMBAK) ---
    def apply_strategy(self, df: pd.DataFrame):
        if df.empty: return df
        data = df.copy()

        # 1. Hitung Semua Indikator
        data['MACD'], data['MACD_Signal'] = self.calculate_macd(data)
        data['Stoch_K'], data['Stoch_D'] = self.calculate_stochastic(data)
        data['ADX'] = self.calculate_adx(data)
        data['EMA_200'] = self.calculate_ema(data, span=200)

        # 2. Inisialisasi
        data['Signal'] = 0
        data['Strategy_Used'] = 'WAIT'

        # 3. KONDISI "IKUT ARUS" (TREND FILTER)
        # Arus Utama: Apakah harga di atas EMA 200?
        is_uptrend_major = data['Close'] > data['EMA_200']
        
        # Kekuatan Arus: Apakah tren sedang kencang?
        is_strong_trend = data['ADX'] > 25

        # 4. DEFINISI SINYAL BELI (ENTRY)
        # Syarat Mutlak: WAJIB UPTREND (Harga > EMA 200). 
        # Jika harga di bawah EMA 200, semua sinyal beli dibatalkan otomatis.
        
        # A. MACD Buy (Untuk Momentum Kuat)
        macd_buy_signal = (data['MACD'] > data['MACD_Signal']) & \
                          (data['MACD'].shift(1) <= data['MACD_Signal'].shift(1))
        
        # B. Stochastic Buy (Untuk Pantulan/Diskon saat Uptrend)
        stoch_buy_signal = (data['Stoch_K'] < 20) & \
                           (data['Stoch_K'] > data['Stoch_D']) & \
                           (data['Stoch_K'].shift(1) <= data['Stoch_D'].shift(1))

        # 5. APLIKASI SINYAL BELI (Hanya jika Uptrend)
        
        # Skenario 1: Tren Kuat (ADX > 25) -> Pakai MACD
        data.loc[is_uptrend_major & is_strong_trend & macd_buy_signal, 'Signal'] = 1
        data.loc[is_uptrend_major & is_strong_trend & macd_buy_signal, 'Strategy_Used'] = 'MACD_TREND_FOLLOW'

        # Skenario 2: Tren Lemah/Sideways TAPI Masih di Atas EMA 200 -> Pakai Stochastic (Buy on Dip)
        # Ini disebut "Buying the Pullback" (Beli saat koreksi di tren naik)
        data.loc[is_uptrend_major & (~is_strong_trend) & stoch_buy_signal, 'Signal'] = 1
        data.loc[is_uptrend_major & (~is_strong_trend) & stoch_buy_signal, 'Strategy_Used'] = 'STOCH_PULLBACK'

        # 6. DEFINISI SINYAL JUAL (EXIT)
        # Jual tidak butuh filter EMA. Kalau indikator suruh jual, kita jual.
        
        macd_sell_signal = (data['MACD'] < data['MACD_Signal']) & \
                           (data['MACD'].shift(1) >= data['MACD_Signal'].shift(1))
                           
        stoch_sell_signal = (data['Stoch_K'] > 80) & \
                            (data['Stoch_K'] < data['Stoch_D']) & \
                            (data['Stoch_K'].shift(1) >= data['Stoch_D'].shift(1))

        # Aplikasi Jual
        # Jika Trending, jual pakai MACD
        data.loc[is_strong_trend & macd_sell_signal, 'Signal'] = -1
        data.loc[is_strong_trend & macd_sell_signal, 'Strategy_Used'] = 'MACD_EXIT'
        
        # Jika Sideways, jual pakai Stochastic
        data.loc[(~is_strong_trend) & stoch_sell_signal, 'Signal'] = -1
        data.loc[(~is_strong_trend) & stoch_sell_signal, 'Strategy_Used'] = 'STOCH_PROFIT'
        
        # Failsafe: Jika harga jebol ke bawah EMA 200 (Tren berubah jadi Bearish), pertimbangkan keluar?
        # Backtester kita sudah punya Stop Loss, jadi kita serahkan ke Backtester saja biar tidak terlalu sensitif.

        data['Position'] = data['Signal']
        return data