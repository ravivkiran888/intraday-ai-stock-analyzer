from datetime import datetime
from zoneinfo import ZoneInfo

from app.services.rate_limiter import RateLimiter


class GrowwService:
    """Centralizes Groww API calls and applies one shared rate limiter."""

    def __init__(self, groww_client, max_calls_per_second: int = 10):
        self.groww = groww_client
        self.rate_limiter = RateLimiter(max_calls_per_second)

    def fetch_live_quote(self, symbol: str) -> dict:
        self.rate_limiter.wait()

        return self.groww.get_quote(
            exchange=self.groww.EXCHANGE_NSE,
            segment=self.groww.SEGMENT_CASH,
            trading_symbol=symbol
        )

    def fetch_historical_candles(
        self,
        symbol: str,
        start_time: datetime,
        end_time: datetime
    ) -> dict:
        self.rate_limiter.wait()

        return self.groww.get_historical_candles(
            exchange=self.groww.EXCHANGE_NSE,
            segment=self.groww.SEGMENT_CASH,
            groww_symbol=f"NSE-{symbol}",
            start_time=start_time.strftime("%Y-%m-%d %H:%M:%S"),
            end_time=end_time.strftime("%Y-%m-%d %H:%M:%S"),
            candle_interval=self.groww.CANDLE_INTERVAL_MIN_5
        )

    @staticmethod
    def build_quote_data(quote: dict) -> dict:
        """Extract quote fields without confusing last-trade time with fetch time."""
        last_trade_time = quote.get("last_trade_time")
        last_trade_timestamp = None

        if last_trade_time is not None:
            last_trade_timestamp = datetime.fromtimestamp(
                last_trade_time / 1000,
                tz=ZoneInfo("Asia/Kolkata")
            ).isoformat()

        return {
            "quote_fetched_at": datetime.now(
                ZoneInfo("Asia/Kolkata")
            ).isoformat(),
            "last_trade_time": last_trade_timestamp,
            "daily_ohlc": quote.get("ohlc"),
            "last_price": quote.get("last_price"),
            "volume": quote.get("volume"),
            "day_change": quote.get("day_change"),
            "day_change_perc": quote.get("day_change_perc")
        }
