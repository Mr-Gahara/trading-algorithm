import yfinance as yf
import pandas as pd

class StockService:
    def __init__(self):
        pass

    def get_realtime_price(self, symbol: str):
        """
        Mengambil harga realtime (bid/ask/last) menggunakan yfinance.
        """
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.fast_info


            return {
            "symbol": symbol,
            "last_price": info.last_price,
            "open": info.open,
            "day_high": info.day_high,
            "day_low": info.day_low,
            "previous_close": info.previous_close,
            "exchange": info.exchange,
            }
        except Exception as e:
            return {"error": str(e)}

    def get_daily_history(self, symbol: str, period="5y"):
        """
        Mengambil data OHLC harian dari yfinance.
        period: 1mo, 3mo, 6mo, 1y, 5y, max
        """
        try:
            df = yf.download(symbol, period=period, auto_adjust=True)
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            return df
        except Exception as e:
            return {"error": str(e)}