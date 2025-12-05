import pandas as pd
from services.btc_service import StockService
from services.MA_analysis_service import AnalysisService
from services.visualizer import StrategyVisualizer
from services.backtester import Backtester

# --- KONFIGURASI ---
symbol_source = "BTC-USD"  # Kita ambil data USD karena lebih stabil
usd_to_idr = 16250         # Kurs manual untuk konversi
initial_capital = 1000000  # Modal Rp 1 Juta

service = StockService()
analyzer = AnalysisService()
visualizer = StrategyVisualizer()
backtester = Backtester(initial_capital=initial_capital, commission=0.001)

print(f"--- SIMULASI TRADING ALGORITMA (MODAL: Rp {initial_capital:,.0f}) ---\n")

# ==========================================
# 1. ANALISIS HARIAN (DATA LIVE DIKONVERSI KE IDR)
# ==========================================
print(f"[1] Mengambil Data Live ({symbol_source})...")
df_daily = service.get_daily_history(symbol_source, period="2y")

if not df_daily.empty and 'Close' in df_daily.columns:
    # KONVERSI KE RUPIAH
    print(f"    -> Mengonversi harga ke IDR (Kurs: Rp {usd_to_idr:,.0f})...")
    df_daily['Close'] = df_daily['Close'] * usd_to_idr
    
    # Terapkan Strategi Baru (MA + RSI)
    df_daily = analyzer.apply_strategy(df_daily, fast_window=50, slow_window=200)

    print(f"    -> Status Pasar: {analyzer.get_last_signal(df_daily)}")

    # Backtest
    print("    -> Menjalankan Backtest Harian (IDR)...")
    res_daily = backtester.run_backtest(df_daily)

    if 'error' not in res_daily:
        print(f"    [HASIL] Akhir: Rp {res_daily['final_equity']:,.0f} | ROI: {res_daily['roi']:.2f}%")
        print(f"    [STATS] Trades: {res_daily['total_trades']} | Win Rate: {res_daily['win_rate']:.1f}%")
    else:
        print(f"    [ERROR] Backtest Gagal: {res_daily['error']}")

    # Plotting
    last_date = df_daily.index[-1].date()
    visualizer.plot_ma_crossover(df_daily, f"Harian (IDR) - BTC - {last_date}")

else:
    print("    [ERROR] Gagal mengambil data harian dari Yahoo Finance.")


# ==========================================
# 2. ANALISIS INTRADAY (DATA CSV DIKONVERSI KE IDR)
# ==========================================
print(f"\n[2] Menguji Data CSV (Intraday 15m)...")
try:
    stocks = pd.read_csv("data/raw/all_btc_5yrs.csv")

    # Cleaning
    stocks = stocks.rename(columns={'Open time': 'Date', 'Open': 'Open', 'High': 'High', 'Low': 'Low', 'Close': 'Close', 'Volume': 'Volume'})
    stocks['Date'] = pd.to_datetime(stocks['Date'], errors='coerce')
    stocks = stocks.dropna(subset=['Date'])
    stocks.set_index('Date', inplace=True)
    
    # Ambil sampel data
    df_intraday = stocks.tail(5000).copy() 
    
    # KONVERSI KE RUPIAH (Agar simulasi modal 1 Juta masuk akal)
    df_intraday['Close'] = df_intraday['Close'] * usd_to_idr

    # Terapkan Strategi (Fast 20 / Slow 50 untuk Intraday)
    df_intraday = analyzer.apply_strategy(df_intraday, fast_window=20, slow_window=50)

    # Backtest
    print("    -> Menjalankan Backtest Intraday dengan Strategi Cerdas (RSI + Stop Loss)...")
    res_intraday = backtester.run_backtest(df_intraday)

    if 'error' not in res_intraday:
        print(f"    [HASIL] Akhir: Rp {res_intraday['final_equity']:,.0f} | ROI: {res_intraday['roi']:.2f}%")
        print(f"    [STATS] Trades: {res_intraday['total_trades']} | Win Rate: {res_intraday['win_rate']:.1f}%")
        
        # Cek Trade Terakhir
        if res_intraday['trades']:
            last_trade = res_intraday['trades'][-1]
            print(f"    [INFO] Trade Terakhir: {last_trade['type']} pada {last_trade['date']} karena {last_trade.get('reason')}")
    else:
         print(f"    [ERROR] Backtest Gagal: {res_intraday['error']}")

    last_local = df_intraday.index[-1]
    visualizer.plot_ma_crossover(df_intraday.tail(500), f"Intraday Smart Strategy (IDR) - {last_local}", fast_col='MA_20', slow_col='MA_50')

except FileNotFoundError:
    print("    [ERROR] File CSV tidak ditemukan. Pastikan path 'data/raw/all_btc_5yrs.csv' benar.")
except Exception as e:
    print(f"    [ERROR] Terjadi kesalahan: {e}")

print("\n--- SELESAI ---")