import time
import pandas as pd
import yfinance as yf
import json
import os
from datetime import datetime
from services.strategy_adaptive import AdaptiveStrategy

# --- KONFIGURASI ---
portfolio = [
    {"symbol": "ETH-USD",  "allocation": 0.40}, 
    {"symbol": "BTC-USD",  "allocation": 0.40}, 
    {"symbol": "SHIB-USD", "allocation": 0.20} 
]
total_capital = 1000000 
usd_to_idr = 16250
WALLET_FILE = "paper_wallet.json"

def play_alert():
    os.system('spd-say "Sinyal trading terdeteksi."')

def load_wallet():
    if os.path.exists(WALLET_FILE):
        with open(WALLET_FILE, 'r') as f:
            return json.load(f)
    else:
        # Inisialisasi Dompet Baru
        wallet = {
            "cash_idr": total_capital,
            "positions": {
                "ETH-USD": {"qty": 0, "entry_price": 0},
                "BTC-USD": {"qty": 0, "entry_price": 0},
                "SHIB-USD": {"qty": 0, "entry_price": 0}
            },
            "history": []
        }
        save_wallet(wallet)
        return wallet

def save_wallet(wallet):
    with open(WALLET_FILE, 'w') as f:
        json.dump(wallet, f, indent=4)

def get_live_signal(symbol):
    try:
        # Ambil data cukup banyak untuk EMA 200
        df = yf.download(symbol, period="3mo", interval="1h", progress=False, auto_adjust=True)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        
        # Konversi & Resample
        df[['Open', 'High', 'Low', 'Close']] = df[['Open', 'High', 'Low', 'Close']] * usd_to_idr
        agg = {'Open': 'first', 'High': 'max', 'Low': 'min', 'Close': 'last', 'Volume': 'sum'}
        df_h4 = df.resample('4h').agg(agg).dropna()
        
        # Analisis
        strategy = AdaptiveStrategy()
        df_analyzed = strategy.apply_strategy(df_h4)
        
        last_row = df_analyzed.iloc[-1]
        return last_row, df_analyzed.index[-1]
    except Exception as e:
        print(f"[Error {symbol}] {e}")
        return None, None

def run_bot_cycle():
    print(f"\n--- SIKLUS ROBOT: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---")
    wallet = load_wallet()
    
    total_asset_value = wallet['cash_idr']
    
    for asset in portfolio:
        symbol = asset['symbol']
        allocation = total_capital * asset['allocation']
        
        # 1. Analisis Pasar
        print(f"Checking {symbol}...", end=" ")
        data, last_time = get_live_signal(symbol)
        
        if data is None: 
            print("Gagal ambil data.")
            continue
            
        current_price = data['Close']
        ema_200 = data['EMA_200']
        signal = data['Signal'] # 1 (Buy), -1 (Sell), 0 (Wait)
        mode = data.get('Strategy_Used', 'WAIT')
        
        # Cek status posisi di dompet
        pos = wallet['positions'][symbol]
        has_position = pos['qty'] > 0

        # Tentukan format angka: Kalau harga < 100 perak, pakai 4 desimal. Kalau besar, pakai 0 desimal.
        fmt = "{:,.4f}" if current_price < 100 else "{:,.0f}"
        
        if has_position:
            asset_val = pos['qty'] * current_price
            total_asset_value += asset_val
            pnl_pct = ((current_price - pos['entry_price']) / pos['entry_price']) * 100
            
            # Print dengan format dinamis
            price_str = fmt.format(current_price)
            ema_str = fmt.format(ema_200)
            print(f"HOLDING (PnL: {pnl_pct:.2f}%) | Harga: {price_str} | EMA: {ema_str}")
        else:
            price_str = fmt.format(current_price)
            ema_str = fmt.format(ema_200)
            print(f"WAITING | Harga: {price_str} | EMA: {ema_str} | Mode: {mode}")

        # --- LOGIKA EKSEKUSI (SIMULASI) ---
        
        # 1. BELI (Jika ada sinyal 1 DAN belum punya barang)
        if signal == 1 and not has_position:
            # Cek apakah cash cukup (Sesuai alokasi)
            # Sederhana: Beli senilai alokasi max, atau sisa cash
            buy_amount = min(allocation, wallet['cash_idr'])
            
            if buy_amount > 50000: # Min beli 50rb
                qty = buy_amount / current_price
                wallet['positions'][symbol] = {"qty": qty, "entry_price": current_price}
                wallet['cash_idr'] -= buy_amount
                
                log = f"ACTION: BUY {symbol} @ {current_price:,.0f} ({mode})"
                print(f"   >>> {log}")
                play_alert() # <--- TAMBAHKAN INI (BUNYI!)
                play_alert() # Bunyi 2x biar sadar
                wallet['history'].append({"time": str(datetime.now()), "action": log})
                save_wallet(wallet)
            


        # 2. JUAL (Jika ada sinyal -1 DAN punya barang)
        # Note: Stop Loss & Trailing Stop idealnya dihitung di sini juga, 
        # tapi untuk versi simpel kita ikut sinyal strategi dulu.
        elif signal == -1 and has_position:
            qty = pos['qty']
            sell_value = qty * current_price
            
            wallet['positions'][symbol] = {"qty": 0, "entry_price": 0}
            wallet['cash_idr'] += sell_value
            
            pnl = sell_value - (qty * pos['entry_price'])
            
            log = f"ACTION: SELL {symbol} @ {current_price:,.0f} | PnL: Rp {pnl:,.0f} ({mode})"
            print(f"   >>> {log}")
            play_alert() # <--- TAMBAHKAN INI (BUNYI!)
            play_alert() # Bunyi 2x biar sadar
            wallet['history'].append({"time": str(datetime.now()), "action": log})
            save_wallet(wallet)
            
    print(f"--- ESTIMASI TOTAL ASET: Rp {total_asset_value:,.0f} ---")
    print("Menunggu siklus berikutnya (Tekan Ctrl+C untuk berhenti)...")

if __name__ == "__main__":
    print("--- ROBOT AKTIF (Mode: H4 Monitoring) ---")
    print("Robot akan mengecek pasar setiap 1 Jam.")
    print("Suara 'BEEP' akan muncul jika ada ACTION.")
    
    try:
        while True:
            # 1. Jalankan Analisis
            # Kita perlu memodifikasi run_bot_cycle sedikit agar mengembalikan status
            # apakah ada action atau tidak.
            # (Lihat instruksi modifikasi run_bot_cycle di bawah)
            run_bot_cycle()
            
            # 2. Tidur Panjang (1 Jam = 3600 detik)
            # Kita pakai 1 jam agar tidak ketinggalan momen jika candle baru tutup
            # tapi tidak terlalu spam.
            print("\n... Robot istirahat 60 menit ...")
            time.sleep(3600) 
            
    except KeyboardInterrupt:
        print("\nRobot dimatikan.")
