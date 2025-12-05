import pandas as pd
import yfinance as yf
from services.strategy_adaptive import AdaptiveStrategy
from services.backtester import Backtester
from services.visualizer import StrategyVisualizer

# --- KONFIGURASI PORTOFOLIO "DREAM TEAM" ---
portfolio = [
    {"symbol": "ETH-USD",  "allocation": 0.40}, # 40% Modal
    {"symbol": "BTC-USD",  "allocation": 0.40}, # 40% Modal
    {"symbol": "SHIB-USD", "allocation": 0.20}  # 20% Modal
]

usd_to_idr = 16250
total_capital = 1000000 # Rp 1 Juta

def get_live_data(symbol):
    try:
        # Download data Live
        df = yf.download(symbol, period="1y", progress=False, auto_adjust=True)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        
        # Konversi ke IDR
        cols = ['Open', 'High', 'Low', 'Close']
        for c in cols:
            df[c] = df[c] * usd_to_idr
            
        # Resample H4 (Wajib)
        agg = {'Open': 'first', 'High': 'max', 'Low': 'min', 'Close': 'last', 'Volume': 'sum'}
        df_h4 = df.resample('4h').agg(agg).dropna()
        return df_h4
    except:
        return pd.DataFrame()

def run_portfolio():
    print(f"--- MENJALANKAN PORTOFOLIO LIVE (THE DREAM TEAM) ---\n")
    print(f"Total Modal: Rp {total_capital:,.0f}")
    print("Strategi   : Adaptive H4 (EMA Filter + ADX)")
    print("-" * 60)
    
    strategy = AdaptiveStrategy()
    visualizer = StrategyVisualizer()
    
    total_final_equity = 0
    portfolio_report = []

    for asset in portfolio:
        symbol = asset['symbol']
        alloc_pct = asset['allocation']
        allocated_money = total_capital * alloc_pct
        
        print(f"\n>>> Memproses {symbol} (Alokasi: Rp {allocated_money:,.0f})...")
        
        # 1. Ambil Data
        df = get_live_data(symbol)
        if df.empty:
            print("    [ERROR] Data tidak ditemukan.")
            total_final_equity += allocated_money # Uang utuh (tidak ditradingkan)
            continue

        # 2. Terapkan Strategi
        df = strategy.apply_strategy(df)

        # 3. Backtest
        # Gunakan parameter Stop Loss 5% / Trailing 3% yang sudah kita set di Backtester
        backtester = Backtester(initial_capital=allocated_money, commission=0.001)
        res = backtester.run_backtest(df)

        # 4. Catat Hasil
        roi = res['roi']
        final_eq = res['final_equity']
        total_final_equity += final_eq
        
        status = "PROFIT" if roi > 0 else "LOSS"
        print(f"    Hasil Akhir : Rp {final_eq:,.0f}")
        print(f"    ROI         : {roi:.2f}% ({status})")
        print(f"    Total Trades: {res['total_trades']}")
        
        portfolio_report.append({
            'symbol': symbol,
            'roi': roi,
            'profit_idr': final_eq - allocated_money
        })
        
        # Visualisasi Individual
        visualizer.plot_adaptive_strategy(df.tail(500), f"Portfolio Asset - {symbol}")

    # --- REKAPITULASI AKHIR ---
    print("\n" + "="*60)
    print(" LAPORAN KINERJA PORTOFOLIO GABUNGAN")
    print("="*60)
    
    total_profit_idr = total_final_equity - total_capital
    total_roi = (total_profit_idr / total_capital) * 100
    
    print(f" Modal Awal Gabungan : Rp {total_capital:,.0f}")
    print(f" Modal Akhir Gabungan: Rp {total_final_equity:,.0f}")
    print(f" Net Profit/Loss     : Rp {total_profit_idr:,.0f}")
    
    roi_label = "PROFIT (HIJAU)" if total_roi > 0 else "LOSS (MERAH)"
    print(f" TOTAL ROI           : {total_roi:.2f}% [{roi_label}]")
    print("-" * 60)
    
    # Breakdown Kontribusi
    print(" Kontribusi per Aset:")
    for item in portfolio_report:
        print(f" - {item['symbol']:<8}: Rp {item['profit_idr']:>10,.0f} ({item['roi']:>.2f}%)")

if __name__ == "__main__":
    run_portfolio()