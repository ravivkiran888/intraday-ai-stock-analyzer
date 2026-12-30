
import math
from typing import Any, Optional


def to_valid_float(value: Any) -> Optional[float]:
    """Convert a valid numeric value to float."""

    if isinstance(value, bool):
        return None

    if isinstance(value, (int, float)):
        number = float(value)

        if math.isfinite(number):
            return number

    return None


def generate_indicator_summary(
    indicators: dict[str, Any],
    latest_price: Any
) -> dict[str, str]:

    ema = indicators.get("ema") or {}
    macd = indicators.get("macd") or {}
    volume_sma = indicators.get("volume_sma_20") or {}
    relative_volume = indicators.get("relative_volume") or {}

    # --------------------------------------------------
    # 1. EMA TREND
    # --------------------------------------------------

    ema_9 = to_valid_float(ema.get("ema_9"))
    ema_21 = to_valid_float(ema.get("ema_21"))
    ema_50 = to_valid_float(ema.get("ema_50"))

    if (
        ema_9 is not None
        and ema_21 is not None
        and ema_50 is not None
    ):
        if ema_9 > ema_21 > ema_50:
            trend = "BULLISH"

        elif ema_9 < ema_21 < ema_50:
            trend = "BEARISH"

        else:
            trend = "SIDEWAYS"

    else:
        trend = "UNAVAILABLE"

    # --------------------------------------------------
    # 2. VWAP POSITION
    # --------------------------------------------------

    price = to_valid_float(latest_price)
    vwap = to_valid_float(indicators.get("vwap"))

    if price is not None and vwap is not None:

        if price > vwap:
            vwap_position = "ABOVE"

        elif price < vwap:
            vwap_position = "BELOW"

        else:
            vwap_position = "AT"

    else:
        vwap_position = "UNAVAILABLE"

    # --------------------------------------------------
    # 3. MACD SIGNAL
    # --------------------------------------------------

    macd_line = to_valid_float(macd.get("macd_line"))
    signal_line = to_valid_float(macd.get("signal_line"))
    histogram = to_valid_float(macd.get("histogram"))

    if (
        macd_line is not None
        and signal_line is not None
        and histogram is not None
    ):

        if macd_line > signal_line and histogram > 0:
            macd_signal = "BULLISH"

        elif macd_line < signal_line and histogram < 0:
            macd_signal = "BEARISH"

        else:
            macd_signal = "NEUTRAL"

    else:
        macd_signal = "UNAVAILABLE"

    # --------------------------------------------------
    # 4. RSI SIGNAL
    # --------------------------------------------------

    rsi = to_valid_float(indicators.get("rsi"))

    if rsi is None:
        rsi_signal = "UNAVAILABLE"

    elif rsi >= 70:
        rsi_signal = "OVERBOUGHT"

    elif rsi >= 55:
        rsi_signal = "BULLISH"

    elif rsi >= 45:
        rsi_signal = "NEUTRAL"

    elif rsi >= 30:
        rsi_signal = "BEARISH"

    else:
        rsi_signal = "OVERSOLD"

    # --------------------------------------------------
    # 5. OVERALL MOMENTUM
    # --------------------------------------------------

    if (
        macd_signal == "BULLISH"
        and rsi_signal in ["BULLISH", "OVERBOUGHT"]
    ):
        momentum = "STRONG_BULLISH"

    elif (
        macd_signal == "BEARISH"
        and rsi_signal in ["BEARISH", "OVERSOLD"]
    ):
        momentum = "STRONG_BEARISH"

    elif (
        macd_signal == "BULLISH"
        or rsi_signal == "BULLISH"
    ):
        momentum = "BULLISH"

    elif (
        macd_signal == "BEARISH"
        or rsi_signal == "BEARISH"
    ):
        momentum = "BEARISH"

    elif (
        macd_signal == "UNAVAILABLE"
        or rsi_signal == "UNAVAILABLE"
    ):
        momentum = "UNAVAILABLE"

    else:
        momentum = "NEUTRAL"

    # --------------------------------------------------
    # 6. VOLUME CLASSIFICATION
    # --------------------------------------------------

    volume_category = volume_sma.get("volume_category")

    relative_volume_value = to_valid_float(
        relative_volume.get("relative_volume")
    )

    if isinstance(volume_category, str) and volume_category:
        volume = volume_category.upper()

    elif relative_volume_value is not None:

        if relative_volume_value >= 1.5:
            volume = "HIGH"

        elif relative_volume_value >= 0.8:
            volume = "MEDIUM"

        else:
            volume = "LOW"

    else:
        volume = "UNAVAILABLE"

    # --------------------------------------------------
    # 7. OVERALL SIGNAL
    # --------------------------------------------------

    bullish_count = sum([
        trend == "BULLISH",
        macd_signal == "BULLISH",
        rsi_signal == "BULLISH",
        vwap_position == "ABOVE"
    ])

    bearish_count = sum([
        trend == "BEARISH",
        macd_signal == "BEARISH",
        rsi_signal == "BEARISH",
        vwap_position == "BELOW"
    ])

    if bullish_count >= 3:
        overall_signal = "BULLISH"

    elif bearish_count >= 3:
        overall_signal = "BEARISH"

    elif bullish_count > bearish_count:
        overall_signal = "MILD_BULLISH"

    elif bearish_count > bullish_count:
        overall_signal = "MILD_BEARISH"

    else:
        overall_signal = "NEUTRAL"

    # --------------------------------------------------
    # 8. RETURN SUMMARY
    # --------------------------------------------------

    return {
        "trend": trend,
        "momentum": momentum,
        "macd": macd_signal,
        "rsi": rsi_signal,
        "vwap": vwap_position,
        "volume": volume,
        "overall_signal": overall_signal
    }
