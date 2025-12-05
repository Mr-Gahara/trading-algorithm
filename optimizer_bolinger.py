import pandas as pd
from services.Bollinger_analysis_service import BollingerStrategy # Import Strategi Baru
from services.backtester import Backtester

# --- KONFIGURASI ---
csv_path = "data/raw/all_btc_5yrs.csv"
usd_to_idr = 16250         
initial_capital = 1000000  

# Inisialisasi Service Baru
strategy = BollingerStrategy()
backtester = Backtester(initial_capital=initial_capital, commission=0.001)

def load_and_clean_data(filepath):
    try:
        df = pd.read_csv(filepath)
        df = df.rename(columns={'Open time': 'Date', 'Open': 'Open', 'High': 'High', 'Low': 'Low', 'Close': 'Close', 'Volume': 'Volume'})
        df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
        df = df.dropna(subset=['Date'])
        df.set_index('Date', inplace=True)
        # Konversi ke IDR
        df[['Open', 'High', 'Low', 'Close']] = df[['Open', 'High', 'Low', 'Close']] * usd_to_idr
        return df
    except Exception as e:
        print(f"[Error] {e}")
        return pd.DataFrame()

def resample_data(df, rule):
    agg = {'Open': 'first', 'High': 'max', 'Low': 'min', 'Close': 'last', 'Volume': 'sum'}
    return df.resample(rule).agg(agg).dropna()

def run_optimization():
    print(f"--- UJI COBA STRATEGI BOLLINGER BANDS (Mean Reversion) ---\n")
    print(f"Modal Awal: Rp {initial_capital:,.0f}")
    
    # 1. Load Data
    print("1. Memuat Data CSV...")
    df_raw = load_and_clean_data(csv_path)
    if df_raw.empty: return
    
    # Ambil sampel data 1 tahun terakhir (sama seperti sebelumnya agar adil)
    df_sample = df_raw.tail(35000).copy()

    # 2. Skenario Pengujian
    # Bollinger Bands biasanya sangat ampuh di timeframe pendek-menengah (15m - 1H) saat sideways
    scenarios = [
        {'name': '15 Menit (Scalping)', 'rule': None},
        {'name': '1 Jam (Day Trade)',   'rule': '1h'},
        {'name': '4 Jam (Swing)',       'rule': '4h'},
    ]

    print("\n2. Hasil Turnamen Bollinger Bands:")
    print(f"{'TIMEFRAME':<20} | {'ROI (%)':<10} | {'WIN RATE':<10} | {'TRADES':<8} | {'HASIL (Rp)':<15}")
    print("-" * 80)

    results = []
    
    for sc in scenarios:
        # A. Resample
        if sc['rule']:
            df_test = resample_data(df_sample, sc['rule'])
        else:
            df_test = df_sample.copy()

        # B. Terapkan Strategi Bollinger
        # Kita gunakan setting standar: Period 20, Std Dev 2
        df_test = strategy.apply_strategy(df_test, bb_period=20, std_dev=2)

        # C. Backtest
        res = backtester.run_backtest(df_test)

        if 'error' not in res:
            results.append(res)
            # Warna output (hijau jika profit)
            roi_str = f"{res['roi']:>9.2f}%"
            print(f"{sc['name']:<20} | {roi_str} | {res['win_rate']:>9.1f}% | {res['total_trades']:>8} | Rp {res['final_equity']:,.0f}")
        else:
            print(f"{sc['name']:<20} | [ERROR]")

    print("-" * 80)
    
    # Cari Pemenang
    if results:
        best = max(results, key=lambda x: x['roi'])
        print(f"\n>>> KESIMPULAN <<<")
        if best['roi'] > 0:
            print(f"PROFIT! Strategi ini berhasil mencetak keuntungan {best['roi']:.2f}%.")
            print("Butler: Ini membuktikan pasar sedang Sideways, cocok untuk Bollinger Bands.")
        else:
            print("MASIH RUGI. Mungkin pasar sedang tren kuat satu arah (crash), sehingga mean reversion gagal.")

if __name__ == "__main__":
    run_optimization()