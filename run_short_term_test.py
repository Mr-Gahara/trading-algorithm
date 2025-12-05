import pandas as pd
import yfinance as yf
from datetime import timedelta
from services.strategy_adaptive import AdaptiveStrategy
from services.backtester import Backtester

# --- KONFIGURASI ---
portfolio = [
    {"symbol": "ETH-USD",  "allocation": 0.40}, 
    {"symbol": "BTC-USD",  "allocation": 0.40}, 
    {"symbol": "SHIB-USD", "allocation": 0.20} 
]

usd_to_idr = 16250
total_capital = 1000000 

def get_data_and_calculate_indicators(symbol):
    try:
        # [FIX 1] Tambahkan interval="1h" agar data presisi per jam
        # Kita ambil period="1y" agar EMA 200 bisa terbentuk dulu
        df = yf.download(symbol, period="1y", interval="1h", progress=False, auto_adjust=True)
        
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        
        # Konversi IDR
        cols = ['Open', 'High', 'Low', 'Close']
        for c in cols:
            df[c] = df[c] * usd_to_idr
            
        # Resample ke H4
        agg = {'Open': 'first', 'High': 'max', 'Low': 'min', 'Close': 'last', 'Volume': 'sum'}
        df_h4 = df.resample('4h').agg(agg).dropna()
        
        # Hitung Indikator
        strategy = AdaptiveStrategy()
        df_analyzed = strategy.apply_strategy(df_h4)
        
        return df_analyzed
    except Exception as e:
        print(f"Error {symbol}: {e}")
        return pd.DataFrame()

def run_scenario(days_back):
    scenario_name = f"{days_back} HARI TERAKHIR"
    print(f"\n" + "="*65)
    print(f" PENGUJIAN SKENARIO: {scenario_name}")
    print("="*65)
    
    total_profit = 0
    active_trades = 0
    
    for asset in portfolio:
        symbol = asset['symbol']
        money = total_capital * asset['allocation']
        
        # 1. Ambil Data Full
        df_full = get_data_and_calculate_indicators(symbol)
        
        if df_full.empty: continue
            
        # 2. [FIX 2] POTONG BERDASARKAN TANGGAL (Lebih Akurat)
        last_date = df_full.index[-1]
        start_date = last_date - timedelta(days=days_back)
        
        # Filter data: Ambil hanya yang tanggalnya >= start_date
        df_slice = df_full.loc[df_full.index >= start_date].copy()
        
        if df_slice.empty:
            print(f" {symbol:<8} | Data tidak cukup untuk rentang waktu ini.")
            continue

        real_start = df_slice.index[0].date()
        real_end = df_slice.index[-1].date()
        
        # 3. Backtest
        backtester = Backtester(initial_capital=money, commission=0.001)
        res = backtester.run_backtest(df_slice)
        
        profit = res['final_equity'] - money
        total_profit += profit
        active_trades += res['total_trades']
        
        status = "UNTUNG" if profit > 0 else ("RUGI" if profit < 0 else "DIAM")
        
        print(f" {symbol:<8} | {real_start} s/d {real_end} | ROI: {res['roi']:>6.2f}%")
        print(f"           | Trades: {res['total_trades']:<2} | PnL: Rp {profit:>9,.0f} ({status})")

    print("-" * 65)
    print(f" TOTAL PROFIT/LOSS: Rp {total_profit:,.0f}")
    if active_trades > 0:
        print(f" [ANALISIS]: Robot aktif trading {active_trades} kali dalam {days_back} hari.")
    else:
        print(" [ANALISIS]: Pasar terlalu buruk, robot memilih Wait & See (Aman).")

if __name__ == "__main__":
    # Tes 1 Bulan (30 Hari)
    run_scenario(30)
    
    # Tes 3 Bulan (90 Hari)
    run_scenario(90)

    # Tes 1 Tahun (365 Hari) - Sebagai pembanding
    run_scenario(365)