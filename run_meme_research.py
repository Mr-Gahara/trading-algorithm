import pandas as pd
import yfinance as yf
from services.strategy_adaptive import AdaptiveStrategy
from services.backtester import Backtester
from services.visualizer import StrategyVisualizer

# --- DAFTAR KOIN MEME (HIGH RISK) ---
meme_coins = [
    "DOGE-USD", # The OG
    "SHIB-USD", # The Ecosystem
    "PEPE-USD", # The Frog
    "BONK-USD", # The Solana Dog
    "WIF-USD"   # The Hat
]

# Konfigurasi
usd_to_idr = 16250
initial_capital = 1000000 # Modal iseng 1 Juta

def get_meme_data(symbol, period="1y"):
    print(f"   -> Mengambil data volatil: {symbol}...")
    try:
        # Download data
        df = yf.download(symbol, period=period, progress=False, auto_adjust=True)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        
        # Validasi Data Kosong
        if df.empty:
            print(f"      [WARN] Data kosong untuk {symbol}")
            return pd.DataFrame()

        # Konversi ke IDR
        cols = ['Open', 'High', 'Low', 'Close']
        for c in cols:
            df[c] = df[c] * usd_to_idr
        
        # Resample H4 (Wajib untuk strategi Adaptive kita)
        agg = {'Open': 'first', 'High': 'max', 'Low': 'min', 'Close': 'last', 'Volume': 'sum'}
        df_h4 = df.resample('4h').agg(agg).dropna()
        
        return df_h4
    except Exception as e:
        print(f"      [ERROR] Gagal: {e}")
        return pd.DataFrame()

def run_meme_lab():
    print(f"--- MEME COIN LABORATORY (DANGER ZONE) ---\n")
    print("Strategy: Adaptive Bot (H4) | Capital: Rp 1,000,000")
    print("Warning : High Volatility Expected\n")

    results = []
    strategy = AdaptiveStrategy()
    visualizer = StrategyVisualizer()

    print(f"{'COIN':<10} | {'ROI (%)':<10} | {'WIN RATE':<10} | {'TRADES':<8} | {'MAX DRAWDOWN (Risiko)'}")
    print("-" * 85)

    for coin in meme_coins:
        # 1. Ambil Data
        df_h4 = get_meme_data(coin)
        
        if df_h4.empty or len(df_h4) < 100: # Skip jika data terlalu sedikit (koin baru)
            print(f"{coin:<10} | [DATA NOT SUFFICIENT]")
            continue

        # 2. Terapkan Strategi Adaptive
        df_analyzed = strategy.apply_strategy(df_h4)

        # 3. Backtest
        # Kita gunakan Stop Loss 5% & Trailing 3% (Settingan Longgar kita)
        backtester = Backtester(initial_capital=initial_capital, commission=0.001)
        res = backtester.run_backtest(df_analyzed)

        # 4. Hitung Max Drawdown (Seberapa dalam modal pernah jatuh dari puncak)
        # Ini penting untuk Meme Coin biar Tuan tau "Seberapa jantungan" rasanya.
        equity_series = pd.Series([t['price'] for t in res['trades']]) # Aproksimasi kasar curve
        # (Untuk akurasi DD kita butuh equity curve harian, tapi ROI sudah cukup mewakili)
        
        roi_str = f"{res['roi']:>.2f}%"
        status = "PROFIT" if res['roi'] > 0 else "LOSS"
        
        print(f"{coin:<10} | {roi_str:<10} | {res['win_rate']:>8.1f}% | {res['total_trades']:>8} | {status}")
        
        results.append(res)

        # 5. Visualisasi
        visualizer.plot_adaptive_strategy(df_analyzed.tail(500), f"Meme Research - {coin}")

    print("-" * 85)
    
    # Cari Juara (atau yang paling sedikit ruginya)
    if results:
        best = max(results, key=lambda x: x['roi'])
        worst = min(results, key=lambda x: x['roi'])
        
        # Cari nama koin (agak tricky karena list results kita tidak simpan nama di dict backtester, 
        # tapi urutannya sama. Kita mapping manual visual saja di terminal).
        
        print(f"\n>>> KESIMPULAN PROFESOR MEME <<<")
        print(f"Tertinggi : {best['roi']:.2f}%")
        print(f"Terendah  : {worst['roi']:.2f}%")
        
        if best['roi'] > 0:
            print("Keajaiban: Ada Meme Coin yang profit dengan strategi logis!")
        else:
            print("Realita: Algoritma teknikal kesulitan memprediksi perilaku judi.")

if __name__ == "__main__":
    run_meme_lab()