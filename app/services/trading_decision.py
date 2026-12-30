
import math
from typing import Any


def to_valid_float(value: Any) -> float | None:
    """Convert a valid numeric value to float."""

    if isinstance(value, bool):
        return None

    if isinstance(value, (int, float)):
        number = float(value)

        if math.isfinite(number):
            return number

    return None


def generate_trading_decision(
    indicators: dict[str, Any],
    indicator_summary: dict[str, Any],
    score: dict[str, Any],
    latest_price: Any
) -> dict[str, Any]:
    """
    Generate BUY, WAIT or AVOID decision.

    BUY means the technical screening conditions are satisfied.
    It does not automatically execute or guarantee a profitable trade.
    """

    reasons: list[str] = []

    ema = indicators.get("ema") or {}
    macd = indicators.get("macd") or {}
    relative_volume = indicators.get("relative_volume") or {}

    # --------------------------------------------------
    # 1. READ INDICATOR VALUES
    # --------------------------------------------------

    ema_9 = to_valid_float(ema.get("ema_9"))
    ema_21 = to_valid_float(ema.get("ema_21"))
    ema_50 = to_valid_float(ema.get("ema_50"))

    price = to_valid_float(latest_price)
    vwap = to_valid_float(indicators.get("vwap"))

    macd_line = to_valid_float(macd.get("macd_line"))
    signal_line = to_valid_float(macd.get("signal_line"))
    histogram = to_valid_float(macd.get("histogram"))

    rsi = to_valid_float(indicators.get("rsi"))
    adx = to_valid_float(indicators.get("adx"))

    rvol = to_valid_float(
        relative_volume.get("relative_volume")
    )

    score_value = to_valid_float(score.get("value"))

    # --------------------------------------------------
    # 2. EMA CONDITION
    # --------------------------------------------------

    ema_bullish = (
        ema_9 is not None
        and ema_21 is not None
        and ema_50 is not None
        and ema_9 > ema_21 > ema_50
    )

    ema_bearish = (
        ema_9 is not None
        and ema_21 is not None
        and ema_50 is not None
        and ema_9 < ema_21 < ema_50
    )

    if ema_bullish:
        reasons.append("EMA alignment is bullish")
    elif ema_bearish:
        reasons.append("EMA alignment is bearish")
    else:
        reasons.append("EMA alignment is mixed or unavailable")

    # --------------------------------------------------
    # 3. VWAP CONDITION
    # --------------------------------------------------

    price_above_vwap = (
        price is not None
        and vwap is not None
        and price > vwap
    )

    price_below_vwap = (
        price is not None
        and vwap is not None
        and price < vwap
    )

    if price_above_vwap:
        reasons.append("Price is above VWAP")
    elif price_below_vwap:
        reasons.append("Price is below VWAP")
    else:
        reasons.append("VWAP position is unavailable or neutral")

    # --------------------------------------------------
    # 4. MACD CONDITION
    # --------------------------------------------------

    macd_bullish = (
        macd_line is not None
        and signal_line is not None
        and histogram is not None
        and macd_line > signal_line
        and histogram > 0
    )

    macd_bearish = (
        macd_line is not None
        and signal_line is not None
        and histogram is not None
        and macd_line < signal_line
        and histogram < 0
    )

    if macd_bullish:
        reasons.append("MACD momentum is bullish")
    elif macd_bearish:
        reasons.append("MACD momentum is bearish")
    else:
        reasons.append("MACD momentum is neutral or unavailable")

    # --------------------------------------------------
    # 5. RSI CONDITION
    # --------------------------------------------------

    rsi_bullish = (
        rsi is not None
        and 55 <= rsi < 70
    )

    rsi_overbought = (
        rsi is not None
        and rsi >= 70
    )

    if rsi_bullish:
        reasons.append("RSI indicates positive momentum")
    elif rsi_overbought:
        reasons.append("RSI is overbought; avoid chasing")
    elif rsi is not None and rsi < 45:
        reasons.append("RSI indicates weak momentum")
    else:
        reasons.append("RSI is neutral or unavailable")

    # --------------------------------------------------
    # 6. RELATIVE VOLUME CONDITION
    # --------------------------------------------------

    high_volume = (
        rvol is not None
        and rvol >= 1.5
    )

    if high_volume:
        reasons.append("Relative volume confirms high activity")
    elif rvol is not None:
        reasons.append("Relative volume is below the BUY threshold")
    else:
        reasons.append("Relative volume is unavailable")

    # --------------------------------------------------
    # 7. ADX CONDITION
    # --------------------------------------------------

    trend_strength_confirmed = (
        adx is not None
        and adx >= 20
    )

    if adx is not None and adx >= 25:
        reasons.append("ADX confirms a strong trend")
    elif trend_strength_confirmed:
        reasons.append("ADX indicates a developing trend")
    elif adx is not None:
        reasons.append("ADX indicates a weak trend")
    else:
        reasons.append("ADX is unavailable")

    # --------------------------------------------------
    # 8. COUNT BULLISH CONDITIONS
    # --------------------------------------------------

    bullish_conditions = [
        ema_bullish,
        price_above_vwap,
        macd_bullish,
        rsi_bullish,
        high_volume,
        trend_strength_confirmed
    ]

    bullish_count = sum(bullish_conditions)

    # --------------------------------------------------
    # 9. TRADING DECISION
    # --------------------------------------------------

    buy_conditions_met = (
        score_value is not None
        and score_value >= 7
        and ema_bullish
        and price_above_vwap
        and macd_bullish
        and rsi_bullish
        and high_volume
        and trend_strength_confirmed
    )

    strong_bearish_conditions = (
        ema_bearish
        and price_below_vwap
        and macd_bearish
    )

    if buy_conditions_met:
        decision = "BUY"
        confidence = "HIGH"
        entry_allowed = True

        reasons.append(
            "All technical BUY screening conditions are satisfied"
        )

    elif strong_bearish_conditions:
        decision = "AVOID"
        confidence = "HIGH"
        entry_allowed = False

        reasons.append(
            "Multiple indicators confirm bearish conditions"
        )

    elif bullish_count >= 3:
        decision = "WAIT"
        confidence = "MODERATE"
        entry_allowed = False

        reasons.append(
            "Some bullish conditions exist, but BUY confirmation is incomplete"
        )

    else:
        decision = "WAIT"
        confidence = "LOW"
        entry_allowed = False

        reasons.append(
            "Insufficient bullish confirmation for a BUY setup"
        )

    # --------------------------------------------------
    # 10. RETURN TRADING DECISION
    # --------------------------------------------------

    return {
        "signal": decision,
        "confidence": confidence,
        "entry_allowed": entry_allowed,
        "entry_confirmation_required": True,
        "bullish_conditions_met": bullish_count,
        "total_conditions": len(bullish_conditions),
        "reasons": reasons
    }
