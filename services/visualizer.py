import matplotlib.pyplot as plt
import pandas as pd
import os

class StrategyVisualizer:
    def __init__(self):
        plt.style.use('bmh')
        self.output_dir = "output_plots"
        os.makedirs(self.output_dir, exist_ok=True)

    def plot_adaptive_strategy(self, df: pd.DataFrame, title: str):
        """Visualisasi Lengkap: Harga, EMA 200, dan Sinyal"""
        if df.empty: return

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), sharex=True, gridspec_kw={'height_ratios': [3, 1]})
        
        # --- SUBPLOT 1: HARGA & EMA ---
        # Plot Harga
        ax1.plot(df.index, df['Close'], label='Harga Close', color='gray', alpha=0.5, lw=1)
        
        # Plot EMA 200 (Garis Tren Utama)
        if 'EMA_200' in df.columns:
            ax1.plot(df.index, df['EMA_200'], label='EMA 200 (Tren Utama)', color='purple', lw=2, linestyle='-')

        # Plot Sinyal Beli/Jual
        if 'Position' in df.columns:
            buy_signals = df[df['Position'] == 1]
            sell_signals = df[df['Position'] == -1]
            
            ax1.scatter(buy_signals.index, buy_signals['Close'], marker='^', color='green', s=100, label='BELI', zorder=5)
            ax1.scatter(sell_signals.index, sell_signals['Close'], marker='v', color='red', s=100, label='JUAL', zorder=5)

        ax1.set_title(title, fontsize=14, fontweight='bold')
        ax1.set_ylabel('Harga (IDR)')
        ax1.legend(loc='upper left')
        ax1.grid(True, alpha=0.3)

        # --- SUBPLOT 2: ADX (Indikator Kondisi) ---
        if 'ADX' in df.columns:
            ax2.plot(df.index, df['ADX'], label='ADX (Kekuatan Tren)', color='blue', lw=1.5)
            ax2.axhline(y=25, color='red', linestyle='--', label='Batas Tren (25)')
            ax2.fill_between(df.index, df['ADX'], 25, where=(df['ADX'] > 25), color='green', alpha=0.1, label='Trending Zone')
            ax2.fill_between(df.index, df['ADX'], 25, where=(df['ADX'] <= 25), color='yellow', alpha=0.1, label='Sideways Zone')
            
            ax2.set_ylabel('Nilai ADX')
            ax2.legend(loc='upper left')
            ax2.grid(True, alpha=0.3)

        plt.tight_layout()
        
        # Simpan
        safe_title = title.replace(" ", "_").replace(":", "").replace("/", "-")
        filename = f"{self.output_dir}/{safe_title}.png"
        plt.savefig(filename)
        print(f"[Visualizer] Grafik Adaptif disimpan: {filename}")
        plt.close()