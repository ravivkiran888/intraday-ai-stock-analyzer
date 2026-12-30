
from app.services.candle_service import prepare_candles
from app.services.indicator_service import calculate_all_indicators

from app.services.indicator_summary import (
    generate_indicator_summary
)

from app.services.scoring_service import (
    calculate_stock_score
)

from app.services.trading_decision import (
    generate_trading_decision
)


def process_stock(
    groww_service,
    symbol,
    start_time,
    end_time
):
    """
    Process one stock.

    1. Fetch live quote.
    2. Fetch historical candles.
    3. Calculate technical indicators.
    4. Generate indicator summary.
    5. Calculate stock score.
    6. Generate trading decision.
    7. Prepare MongoDB document.
    """

    print(f"Processing {symbol}...")

    # --------------------------------------------------
    # 1. FETCH LIVE QUOTE
    # --------------------------------------------------

    quote_response = groww_service.fetch_live_quote(symbol)

    if not quote_response:
        raise ValueError(
            f"Live quote not available for {symbol}"
        )

    # --------------------------------------------------
    # 2. FETCH HISTORICAL CANDLES
    # --------------------------------------------------

    historical_response = groww_service.fetch_historical_candles(
        symbol=symbol,
        start_time=start_time,
        end_time=end_time
    )

    if historical_response is None:
        raise ValueError(
            f"Historical candles not available for {symbol}"
        )

    # --------------------------------------------------
    # 3. PREPARE CANDLE DATAFRAME
    # --------------------------------------------------

    df = prepare_candles(historical_response)

    if df is None or df.empty:
        raise ValueError(
            f"No valid historical candles for {symbol}"
        )

    # --------------------------------------------------
    # 4. CALCULATE TECHNICAL INDICATORS
    # --------------------------------------------------

    indicators = calculate_all_indicators(df)

    if not indicators:
        raise ValueError(
            f"Indicator calculation failed for {symbol}"
        )

    # --------------------------------------------------
    # 5. PREPARE LIVE QUOTE DATA
    # --------------------------------------------------

    quote = groww_service.build_quote_data(quote_response)

    if not quote:
        raise ValueError(
            f"Unable to prepare quote data for {symbol}"
        )

    latest_price = quote.get("last_price")

    if latest_price is None:
        raise ValueError(
            f"Latest price is missing for {symbol}"
        )

    # --------------------------------------------------
    # 6. GENERATE INDICATOR SUMMARY
    # --------------------------------------------------

    indicator_summary = generate_indicator_summary(
        indicators=indicators,
        latest_price=latest_price
    )

    # --------------------------------------------------
    # 7. CALCULATE STOCK SCORE
    # --------------------------------------------------

    score = calculate_stock_score(
        indicators=indicators,
        latest_price=latest_price
    )

    # --------------------------------------------------
    # 8. GENERATE TRADING DECISION
    # --------------------------------------------------

    trading_decision = generate_trading_decision(
        indicators=indicators,
        indicator_summary=indicator_summary,
        score=score,
        latest_price=latest_price
    )

    # --------------------------------------------------
    # 9. PREPARE MONGODB DOCUMENT
    # --------------------------------------------------

    document = {
        "symbol": symbol,
        "exchange": "NSE",
        "timeframe": "5m",

        # Live quote details
        "latest_price": latest_price,
        "daily_ohlc": quote.get("daily_ohlc"),
        "volume": quote.get("volume"),
        "day_change": quote.get("day_change"),
        "day_change_perc": quote.get("day_change_perc"),
        "quote_fetched_at": quote.get("quote_fetched_at"),

        # Historical candle details
        "candle_timestamp": df["timestamp"].iloc[-1].isoformat(),
        "historical_candle_count": int(len(df)),

        # Technical indicator values
        "indicators": indicators,

        # Indicator interpretation
        "indicator_summary": indicator_summary,

        # Numerical stock score (1–10)
        "score": score,

        # Final trading decision
        "trading_decision": trading_decision
    }

    # --------------------------------------------------
    # 10. PRINT PROCESSING RESULT
    # --------------------------------------------------

    print(
        f"Completed {symbol} | "
        f"Price: {latest_price} | "
        f"Score: {score.get('value')}/10 | "
        f"Signal: {score.get('signal')} | "
        f"Trading Decision: {trading_decision.get('signal')} | "
        f"Entry Allowed: {trading_decision.get('entry_allowed')}"
    )

    return document
