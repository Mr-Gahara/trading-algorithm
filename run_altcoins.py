import pandas as pd
import yfinance as yf
from services.strategy_adaptive import AdaptiveStrategy
from services.backtester import Backtester
from services.visualizer import StrategyVisualizer

# --- KONFIGURASI ---
coins = [
    "ETH-USD",  # Ethereum (Raja Altcoin)
    "SOL-USD",  # Solana (Sangat Volatil)
    "XRP-USD",  # Ripple (Sering bergerak sendiri)
    "DOGE-USD"  # Dogecoin (Meme Coin / Sangat Liar)
]
usd_to_idr = 16250
initial_capital = 1000000

def get_data(symbol, period="1y"):
    """Download data dari YFinance"""
    print(f"   -> Mengunduh data {symbol}...")
    try:
        df = yf.download(symbol, period=period, progress=False, auto_adjust=True)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        
        # Konversi ke IDR
        df['Close'] = df['Close'] * usd_to_idr
        df['Open'] = df['Open'] * usd_to_idr
        df['High'] = df['High'] * usd_to_idr
        df['Low'] = df['Low'] * usd_to_idr
        
        # Resample ke H4 (Penting!)
        agg = {'Open': 'first', 'High': 'max', 'Low': 'min', 'Close': 'last', 'Volume': 'sum'}
        df_h4 = df.resample('4h').agg(agg).dropna()
        return df_h4
    except Exception as e:
        print(f"   [ERROR] Gagal download {symbol}: {e}")
        return pd.DataFrame()

def run_multi_simulation():
    print(f"--- SIMULASI ALTCOINS (ADAPTIVE BOT H4) ---\n")
    
    results = []
    strategy = AdaptiveStrategy()
    visualizer = StrategyVisualizer()

    print(f"{'COIN':<10} | {'ROI (%)':<10} | {'WIN RATE':<10} | {'TRADES':<8} | {'STATUS AKHIR'}")
    print("-" * 75)

    for coin in coins:
        # 1. Ambil Data
        df_h4 = get_data(coin)
        
        if df_h4.empty:
            continue

        # 2. Terapkan Strategi (Adaptive: EMA Filter + ADX + MACD/Stoch)
        df_analyzed = strategy.apply_strategy(df_h4)

        # 3. Backtest
        backtester = Backtester(initial_capital=initial_capital, commission=0.001)
        res = backtester.run_backtest(df_analyzed)

        # 4. Simpan Hasil
        roi_str = f"{res['roi']:>.2f}%"
        status = "PROFIT" if res['roi'] > 0 else "LOSS"
        
        print(f"{coin:<10} | {roi_str:<10} | {res['win_rate']:>8.1f}% | {res['total_trades']:>8} | {status}")
        
        results.append({
            'coin': coin,
            'roi': res['roi'],
            'equity': res['final_equity']
        })

        # 5. Visualisasi (Simpan Gambar)
        # Kita ingin melihat apakah EMA 200 juga valid di Altcoin
        visualizer.plot_adaptive_strategy(df_analyzed.tail(500), f"Altcoin Test - {coin}")

    # --- KESIMPULAN ---
    print("-" * 75)
    best_coin = max(results, key=lambda x: x['roi'])
    worst_coin = min(results, key=lambda x: x['roi'])
    
    print(f"\n>>> ANALISIS PORTOFOLIO <<<")
    print(f"Kinerja Terbaik  : {best_coin['coin']} ({best_coin['roi']:.2f}%)")
    print(f"Kinerja Terburuk : {worst_coin['coin']} ({worst_coin['roi']:.2f}%)")
    
    if best_coin['roi'] < 0:
        print("\n[BUTLER WARNING]: Seluruh pasar (Bitcoin + Altcoin) sedang merah.")
        print("Strategi terbaik saat ini adalah 'Wait and See' atau Short Selling (Futures).")

if __name__ == "__main__":
    run_multi_simulation()