import pandas as pd

class Backtester:
    def __init__(self, initial_capital=1000000, commission=0.001):
        """
        :param initial_capital: Modal dalam Rupiah
        :param commission: Biaya admin (0.1%)
        """
        self.initial_capital = initial_capital
        self.commission = commission
        
        # SETTING MANAJEMEN RISIKO
        self.stop_loss_pct = 0.05      # Cut Loss jika rugi 2% (Hard SL)
        self.trailing_stop_pct = 0.03 # Amankan profit jika harga turun 1.5% dari puncak (Trailing)

    def run_backtest(self, df: pd.DataFrame):
        if df.empty or 'Signal' not in df.columns:
            return {"error": "Data tidak valid atau kolom Signal hilang"}

        balance = self.initial_capital
        position_size = 0  # Jumlah koin
        entry_price = 0
        
        # Variabel untuk Trailing Stop
        highest_price_since_entry = 0 
        
        trades = []
        equity_curve = []

        # Loop Baris per Baris
        for index, row in df.iterrows():
            current_price = row['Close']
            signal = row['Signal'] # 1 (Buy), -1 (Sell), 0 (Hold)
            
            # LOGIKA POSISI TERBUKA (KITA SEDANG PEGANG BARANG)
            if position_size > 0:
                # 1. Update Harga Tertinggi (untuk Trailing Stop)
                if current_price > highest_price_since_entry:
                    highest_price_since_entry = current_price
                
                # Hitung Drawdown dari Puncak
                drawdown_from_peak = (highest_price_since_entry - current_price) / highest_price_since_entry
                
                # Hitung Kerugian dari Entry
                loss_from_entry = (entry_price - current_price) / entry_price
                
                # --- CEK SINYAL KELUAR (EXIT) ---
                should_sell = False
                sell_reason = ""

                # A. Cek Stop Loss (Bahaya! Rugi terlalu dalam)
                if loss_from_entry >= self.stop_loss_pct:
                    should_sell = True
                    sell_reason = f"STOP LOSS (-{loss_from_entry*100:.1f}%)"

                # B. Cek Trailing Stop (Sayang! Harga mulai jatuh dari puncak)
                # Syarat: Harga harus sudah profit dulu sedikit (misal > 0.5%) baru aktifkan trailing
                elif (current_price > entry_price * 1.005) and (drawdown_from_peak >= self.trailing_stop_pct):
                    should_sell = True
                    sell_reason = f"TRAILING STOP (Amankan Profit)"

                # C. Cek Sinyal Indikator (Adaptive Bot menyuruh jual)
                elif signal == -1:
                    should_sell = True
                    sell_reason = f"SIGNAL ({row.get('Strategy_Used', 'Unknown')})"

                # EKSEKUSI JUAL
                if should_sell:
                    gross_sales = position_size * current_price
                    fee = gross_sales * self.commission
                    net_sales = gross_sales - fee
                    
                    pnl = net_sales - (position_size * entry_price)
                    
                    trades.append({
                        'type': 'SELL',
                        'date': index,
                        'price': current_price,
                        'pnl': pnl,
                        'reason': sell_reason
                    })
                    
                    balance = net_sales
                    position_size = 0 # Posisi ditutup
                    highest_price_since_entry = 0

            # --- LOGIKA POSISI TERTUTUP (KITA PEGANG UANG TUNAI) ---
            elif position_size == 0:
                # Jika ada sinyal BELI (1)
                if signal == 1:
                    buy_cost = balance * self.commission
                    net_balance = balance - buy_cost
                    position_size = net_balance / current_price
                    entry_price = current_price
                    highest_price_since_entry = current_price # Reset puncak
                    balance = 0 # Uang habis dibelikan koin
                    
                    trades.append({
                        'type': 'BUY',
                        'date': index,
                        'price': current_price,
                        'reason': f"SIGNAL ({row.get('Strategy_Used', 'Unknown')})"
                    })

            # Rekap Equity Harian (Uang + Aset)
            current_equity = balance + (position_size * current_price)
            equity_curve.append(current_equity)

        # Hasil Akhir
        final_equity = equity_curve[-1]
        roi = ((final_equity - self.initial_capital) / self.initial_capital) * 100
        
        wins = len([t for t in trades if t['type'] == 'SELL' and t['pnl'] > 0])
        total_sells = len([t for t in trades if t['type'] == 'SELL'])
        win_rate = (wins / total_sells * 100) if total_sells > 0 else 0

        return {
            "initial_capital": self.initial_capital,
            "final_equity": final_equity,
            "roi": roi,
            "total_trades": total_sells,
            "win_rate": win_rate,
            "trades": trades
        }