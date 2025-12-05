import pandas as pd
from services.strategy_adaptive import AdaptiveStrategy
from services.backtester import Backtester

# --- KONFIGURASI ---
csv_path = "data/raw/all_btc_5yrs.csv"
usd_to_idr = 16250
initial_capital = 1000000

def run_adaptive_bot():
    print(f"--- MENJALANKAN ADAPTIVE BOT (MACD + STOCHASTIC + ADX) ---\n")
    
    # 1. Load Data
    print("1. Memuat Data & Konversi IDR...")
    df = pd.read_csv(csv_path)
    df = df.rename(columns={'Open time': 'Date', 'Open': 'Open', 'High': 'High', 'Low': 'Low', 'Close': 'Close', 'Volume': 'Volume'})
    df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
    df = df.dropna(subset=['Date'])
    df.set_index('Date', inplace=True)
    df[['Open', 'High', 'Low', 'Close']] = df[['Open', 'High', 'Low', 'Close']] * usd_to_idr
    
    # 2. Resample ke 4 Jam (H4) - Sweet Spot kita
    print("2. Resampling ke Timeframe 4 Jam (H4)...")
    agg = {'Open': 'first', 'High': 'max', 'Low': 'min', 'Close': 'last', 'Volume': 'sum'}
    df_h4 = df.resample('4h').agg(agg).dropna()
    df_test = df_h4.tail(2000).copy() # Ambil ~1 tahun terakhir

    # 3. Terapkan Strategi Adaptif
    print("3. Menghitung ADX, MACD, dan Stochastic...")
    strategy = AdaptiveStrategy()
    df_test = strategy.apply_strategy(df_test)

    # 4. Backtest
    print("4. Menjalankan Simulasi Trading...")
    backtester = Backtester(initial_capital=initial_capital, commission=0.001)
    res = backtester.run_backtest(df_test)

    # 5. Laporan Kinerja
    print("\n" + "="*50)
    print(f" HASIL AKHIR: ADAPTIVE BOT (H4)")
    print("="*50)
    print(f" Modal Awal    : Rp {res['initial_capital']:,.0f}")
    print(f" Modal Akhir   : Rp {res['final_equity']:,.0f}")
    
    # Warna ROI
    roi_label = "PROFIT" if res['roi'] > 0 else "LOSS"
    print(f" ROI           : {res['roi']:.2f}% ({roi_label})")
    print(f" Total Trades  : {res['total_trades']}")
    print(f" Win Rate      : {res['win_rate']:.1f}%")
    print("="*50)

    # 6. Bedah Transaksi (Audit Logika)
    # Mari kita lihat 5 transaksi terakhir untuk melihat apakah dia benar-benar ganti strategi
    if res['trades']:
        print("\n[LOG TRANSAKSI TERAKHIR]")
        last_trades = res['trades'][-5:]
        for t in last_trades:
            # Cari baris data pada tanggal trade untuk melihat strategi apa yang aktif
            try:
                row_data = df_test.loc[t['date']]
                used = row_data['Strategy_Used']
                adx_val = row_data['ADX']
                print(f"> {t['type']} pada {t['date']} | PnL: Rp {t.get('pnl', 0):,.0f} | Mode: {used} (ADX: {adx_val:.1f})")
            except:
                print(f"> {t['type']} pada {t['date']}")

    from services.visualizer import StrategyVisualizer
    visualizer = StrategyVisualizer()

    visualizer.plot_adaptive_strategy(df_test.tail(1000), "Adaptive Strategy Bot - BTC (4H) - EMA Filter")

if __name__ == "__main__":
    run_adaptive_bot()