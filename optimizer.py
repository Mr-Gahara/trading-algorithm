import pandas as pd
from services.MA_analysis_service import AnalysisService
from services.backtester import Backtester

# --- KONFIGURASI ---
csv_path = "data/raw/all_btc_5yrs.csv"
usd_to_idr = 16250         # Kurs Konversi
initial_capital = 1000000  # Modal Rp 1 Juta

# Inisialisasi Service
analyzer = AnalysisService()
backtester = Backtester(initial_capital=initial_capital, commission=0.001) # Fee 0.1%

def load_and_clean_data(filepath):
    """Memuat dan membersihkan data CSV 15 menit"""
    try:
        df = pd.read_csv(filepath)
        # Rename kolom agar standar
        df = df.rename(columns={
            'Open time': 'Date', 'Open': 'Open', 'High': 'High', 
            'Low': 'Low', 'Close': 'Close', 'Volume': 'Volume'
        })
        # Konversi tanggal
        df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
        df = df.dropna(subset=['Date'])
        df.set_index('Date', inplace=True)
        
        # Konversi ke Rupiah (Penting!)
        cols_to_convert = ['Open', 'High', 'Low', 'Close']
        for col in cols_to_convert:
            df[col] = df[col] * usd_to_idr
            
        return df
    except Exception as e:
        print(f"[Error] Gagal memuat CSV: {e}")
        return pd.DataFrame()

def resample_data(df, timeframe_rule):
    """
    Mengubah timeframe data (Resampling).
    Rule: '1h' = 1 Jam, '4h' = 4 Jam, '1d' = 1 Hari
    """
    # Logic Agregasi OHLCV
    agg_dict = {
        'Open': 'first',  # Harga buka candle pertama
        'High': 'max',    # Harga tertinggi dari grup
        'Low': 'min',     # Harga terendah dari grup
        'Close': 'last',  # Harga tutup candle terakhir
        'Volume': 'sum'   # Total volume
    }
    
    # Lakukan Resampling
    resampled_df = df.resample(timeframe_rule).agg(agg_dict)
    
    # Hapus baris kosong (jika ada gap data)
    return resampled_df.dropna()

def run_optimization():
    print(f"--- MEMULAI OPTIMASI TIMEFRAME (MODAL: Rp {initial_capital:,.0f}) ---\n")
    
    # 1. Load Data Mentah (15 Menit)
    print("1. Memuat Data CSV (15 Menit)...")
    df_15m = load_and_clean_data(csv_path)
    
    if df_15m.empty:
        return

    # Ambil sampel data (misal 1 tahun terakhir agar proses cepat tapi akurat)
    # Data 15 menit 1 tahun itu sekitar 35.000 baris
    df_raw = df_15m.tail(35000).copy() 
    print(f"   -> Data siap: {len(df_raw)} baris (Mulai: {df_raw.index[0]} s/d {df_raw.index[-1]})")

    # 2. Daftar Timeframe yang akan diuji
    # Format Pandas: '1h' = 1 Jam, '4h' = 4 Jam, '1d' = 1 Hari
    scenarios = [
        {'name': '15 Menit (Raw)', 'rule': None,   'fast': 20, 'slow': 50}, # Scalping
        {'name': '1 Jam (H1)',     'rule': '1h',   'fast': 20, 'slow': 50}, # Day Trading
        {'name': '4 Jam (H4)',     'rule': '4h',   'fast': 20, 'slow': 50}, # Swing Trading
        {'name': 'Harian (D1)',    'rule': '1D',   'fast': 50, 'slow': 200} # Investing
    ]

    results = []

    # 3. Loop Pengujian
    print("\n2. Menjalankan Turnamen Backtest...")
    print(f"{'TIMEFRAME':<15} | {'ROI (%)':<10} | {'WIN RATE':<10} | {'TRADES':<8} | {'HASIL AKHIR (Rp)':<20}")
    print("-" * 80)

    for scenario in scenarios:
        # A. Siapkan Data (Resampling jika perlu)
        if scenario['rule']:
            df_test = resample_data(df_raw, scenario['rule'])
        else:
            df_test = df_raw.copy() # Gunakan data asli 15m

        # B. Terapkan Strategi (MA + RSI)
        df_test = analyzer.apply_strategy(
            df_test, 
            fast_window=scenario['fast'], 
            slow_window=scenario['slow']
        )

        # C. Jalankan Backtest
        res = backtester.run_backtest(df_test)
        
        # D. Simpan & Tampilkan Hasil
        if 'error' not in res:
            results.append(res)
            print(f"{scenario['name']:<15} | {res['roi']:>9.2f}% | {res['win_rate']:>9.1f}% | {res['total_trades']:>8} | Rp {res['final_equity']:,.0f}")
        else:
            print(f"{scenario['name']:<15} | [ERROR] {res['error']}")

    # 4. Kesimpulan
    print("-" * 80)
    best_result = max(results, key=lambda x: x['roi'])
    # Cari nama scenario berdasarkan ROI (sedikit hacky tapi cepat)
    # Di sistem real, kita simpan nama scenario di dalam dict result
    
    print(f"\n>>> KESIMPULAN OPTIMASI <<<")
    if best_result['roi'] > 0:
        print(f"JUARA: Strategi dengan ROI Tertinggi adalah {best_result['roi']:.2f}%")
        print("Saran: Gunakan Timeframe ini untuk trading selanjutnya.")
    else:
        print("PERINGATAN: Semua timeframe menghasilkan kerugian.")
        print("Saran: Strategi MA Crossover mungkin tidak cocok untuk kondisi pasar saat ini (Sideways).")

if __name__ == "__main__":
    run_optimization()