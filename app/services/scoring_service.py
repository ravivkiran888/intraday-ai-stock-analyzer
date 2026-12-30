WEIGHTS = {
    "ema": 25,
    "macd": 20,
    "rsi": 15,
    "vwap": 15,
    "volume": 15,
    "adx": 10
}


def _valid_number(value):
    return isinstance(value, (int, float)) and value == value


def calculate_stock_score(indicators, latest_price):
    """
    Calculate a directional intraday score from 1 to 10.

    1 = very bearish
    5-6 = neutral / mixed
    10 = very bullish
    """

    scores = {}

    ema = indicators.get("ema") or {}
    ema_9 = ema.get("ema_9")
    ema_21 = ema.get("ema_21")
    ema_50 = ema.get("ema_50")

    # 1. EMA alignment
    if all(_valid_number(v) for v in [ema_9, ema_21, ema_50]):
        if ema_9 > ema_21 > ema_50:
            scores["ema"] = 1.0
        elif ema_9 < ema_21 < ema_50:
            scores["ema"] = 0.0
        else:
            scores["ema"] = 0.5

    # 2. MACD
    macd = indicators.get("macd") or {}
    macd_line = macd.get("macd_line")
    signal_line = macd.get("signal_line")
    histogram = macd.get("histogram")

    if all(_valid_number(v) for v in [
        macd_line, signal_line, histogram
    ]):
        if macd_line > signal_line and histogram > 0:
            scores["macd"] = 1.0
        elif macd_line < signal_line and histogram < 0:
            scores["macd"] = 0.0
        else:
            scores["macd"] = 0.5

    # 3. RSI
    rsi = indicators.get("rsi")

    if _valid_number(rsi):
        if 55 <= rsi < 70:
            scores["rsi"] = 1.0
        elif rsi >= 70:
            scores["rsi"] = 0.65
        elif 45 <= rsi < 55:
            scores["rsi"] = 0.5
        elif 30 <= rsi < 45:
            scores["rsi"] = 0.25
        else:
            scores["rsi"] = 0.0

    # 4. VWAP
    vwap = indicators.get("vwap")

    if _valid_number(latest_price) and _valid_number(vwap):
        if latest_price > vwap:
            scores["vwap"] = 1.0
        elif latest_price < vwap:
            scores["vwap"] = 0.0
        else:
            scores["vwap"] = 0.5

    # Determine preliminary direction for volume and ADX confirmation.
    directional_values = [
        scores[key]
        for key in ["ema", "macd", "rsi", "vwap"]
        if key in scores
    ]

    direction_hint = (
        sum(directional_values) / len(directional_values)
        if directional_values else 0.5
    )

    # 5. Volume confirmation
    volume_sma = indicators.get("volume_sma_20") or {}
    relative_volume = indicators.get("relative_volume") or {}

    volume_ratio = volume_sma.get("volume_ratio")
    if not _valid_number(volume_ratio):
        volume_ratio = relative_volume.get("relative_volume")

    if _valid_number(volume_ratio):
        if volume_ratio >= 1.5:
            scores["volume"] = (
                1.0 if direction_hint > 0.55
                else 0.0 if direction_hint < 0.45
                else 0.5
            )
        elif volume_ratio >= 0.8:
            scores["volume"] = 0.5
        else:
            scores["volume"] = 0.5

    # 6. ADX confirms the preliminary direction, not direction itself.
    adx = indicators.get("adx")

    if _valid_number(adx):
        if adx >= 25:
            scores["adx"] = (
                1.0 if direction_hint > 0.55
                else 0.0 if direction_hint < 0.45
                else 0.5
            )
        else:
            scores["adx"] = 0.5

    # Weighted score, excluding unavailable indicators.
    available_weight = sum(
        WEIGHTS[key] for key in scores
    )

    if available_weight == 0:
        raise ValueError("Not enough indicator data to calculate score")

    weighted_total = sum(
        scores[key] * WEIGHTS[key]
        for key in scores
    )

    normalized_score = weighted_total / available_weight

    # Convert 0-1 into 1-10.
    final_score = round(1 + (normalized_score * 9))

    # Direction
    if final_score >= 7:
        direction = "BULLISH"
        signal = "BUY"
    elif final_score <= 4:
        direction = "BEARISH"
        signal = "SELL"
    else:
        direction = "NEUTRAL"
        signal = "HOLD"

    # Strength
    if final_score <= 2 or final_score >= 9:
        strength = "VERY_STRONG"
    elif final_score <= 4 or final_score >= 7:
        strength = "STRONG"
    else:
        strength = "MODERATE"

    # Weighted contribution of each indicator.
    breakdown = {
        key: round(
            (scores[key] * WEIGHTS[key] / available_weight) * 100,
            2
        )
        for key in scores
    }

    coverage = round(
        available_weight / sum(WEIGHTS.values()) * 100,
        2
    )

    return {
        "value": final_score,
        "direction": direction,
        "signal": signal,
        "strength": strength,
        "coverage": coverage,
        "breakdown": breakdown
    }