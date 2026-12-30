
import pandas as pd


# --------------------------------------------------
# 1. EMA 9, 21, 50
# --------------------------------------------------
def calculate_ema(df):

    close = df["close"]

    ema_9 = close.ewm(span=9, adjust=False).mean()
    ema_21 = close.ewm(span=21, adjust=False).mean()
    ema_50 = close.ewm(span=50, adjust=False).mean()

    return {
        "ema_9": round(float(ema_9.iloc[-1]), 2),
        "ema_21": round(float(ema_21.iloc[-1]), 2),
        "ema_50": round(float(ema_50.iloc[-1]), 2)
    }


# --------------------------------------------------
# 2. VWAP - Latest Trading Session
# --------------------------------------------------
def calculate_vwap(df):

    latest_date = df["timestamp"].iloc[-1].date()

    session_df = df[
        (df["timestamp"].dt.date == latest_date)
        & (df["timestamp"].dt.time >= pd.Timestamp("09:15").time())
        & (df["timestamp"].dt.time <= pd.Timestamp("15:30").time())
    ].copy()

    if session_df.empty:
        raise ValueError("No regular-session candles available")

    typical_price = (
        session_df["high"]
        + session_df["low"]
        + session_df["close"]
    ) / 3

    total_volume = session_df["volume"].sum()

    if total_volume <= 0:
        raise ValueError("Cannot calculate VWAP: zero session volume")

    vwap = (
        (typical_price * session_df["volume"]).sum()
        / total_volume
    )

    return round(float(vwap), 2)


# --------------------------------------------------
# 3. RSI 14
# --------------------------------------------------
def calculate_rsi(df, period=14):

    delta = df["close"].diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(
        alpha=1 / period,
        adjust=False,
        min_periods=period
    ).mean()

    avg_loss = loss.ewm(
        alpha=1 / period,
        adjust=False,
        min_periods=period
    ).mean()

    rs = avg_gain / avg_loss

    rsi = 100 - (100 / (1 + rs))

    latest_rsi = rsi.iloc[-1]

    if pd.isna(latest_rsi):
        return None

    if avg_loss.iloc[-1] == 0:
        return 100.0

    return round(float(latest_rsi), 2)


# --------------------------------------------------
# 4. MACD 12, 26, 9
# --------------------------------------------------
def calculate_macd(df):

    close = df["close"]

    ema_12 = close.ewm(span=12, adjust=False).mean()
    ema_26 = close.ewm(span=26, adjust=False).mean()

    macd_line = ema_12 - ema_26

    signal_line = macd_line.ewm(
        span=9,
        adjust=False
    ).mean()

    histogram = macd_line - signal_line

    return {
        "macd_line": round(float(macd_line.iloc[-1]), 2),
        "signal_line": round(float(signal_line.iloc[-1]), 2),
        "histogram": round(float(histogram.iloc[-1]), 2)
    }


# --------------------------------------------------
# 5. ADX 14
# --------------------------------------------------
def calculate_adx(df, period=14):

    high = df["high"]
    low = df["low"]
    close = df["close"]

    previous_high = high.shift(1)
    previous_low = low.shift(1)
    previous_close = close.shift(1)

    # True Range
    tr = pd.concat(
        [
            high - low,
            (high - previous_close).abs(),
            (low - previous_close).abs()
        ],
        axis=1
    ).max(axis=1)

    # Directional Movement
    plus_dm = high - previous_high
    minus_dm = previous_low - low

    plus_dm = plus_dm.where(
        (plus_dm > minus_dm) & (plus_dm > 0), 0.0
    )

    minus_dm = minus_dm.where(
        (minus_dm > plus_dm) & (minus_dm > 0), 0.0
    )

    # Wilder smoothing
    atr = tr.ewm(
        alpha=1 / period,
        adjust=False,
        min_periods=period
    ).mean()

    smoothed_plus_dm = plus_dm.ewm(
        alpha=1 / period,
        adjust=False,
        min_periods=period
    ).mean()

    smoothed_minus_dm = minus_dm.ewm(
        alpha=1 / period,
        adjust=False,
        min_periods=period
    ).mean()

    plus_di = 100 * smoothed_plus_dm / atr
    minus_di = 100 * smoothed_minus_dm / atr

    denominator = plus_di + minus_di

    dx = (
        100 * (plus_di - minus_di).abs() / denominator
    )

    dx = dx.where(denominator != 0, 0)

    adx = dx.ewm(
        alpha=1 / period,
        adjust=False,
        min_periods=period
    ).mean()

    latest_adx = adx.iloc[-1]

    if pd.isna(latest_adx):
        return None

    return round(float(latest_adx), 2)


# --------------------------------------------------
# 6. ATR 14
# --------------------------------------------------
def calculate_atr(df, period=14):

    high = df["high"]
    low = df["low"]
    close = df["close"]

    previous_close = close.shift(1)

    tr = pd.concat(
        [
            high - low,
            (high - previous_close).abs(),
            (low - previous_close).abs()
        ],
        axis=1
    ).max(axis=1)

    atr = tr.ewm(
        alpha=1 / period,
        adjust=False,
        min_periods=period
    ).mean()

    latest_atr = atr.iloc[-1]

    if pd.isna(latest_atr):
        return None

    return round(float(latest_atr), 2)


# --------------------------------------------------
# 7. Bollinger Bands 20, 2
# --------------------------------------------------
def calculate_bollinger_bands(df, period=20, std_dev=2):

    close = df["close"]

    middle_band = close.rolling(
        window=period
    ).mean()

    standard_deviation = close.rolling(
        window=period
    ).std(ddof=0)

    upper_band = middle_band + (standard_deviation * std_dev)

    lower_band = middle_band - (standard_deviation * std_dev)

    if pd.isna(middle_band.iloc[-1]):
        return None

    return {
        "upper_band": round(float(upper_band.iloc[-1]), 2),
        "middle_band": round(float(middle_band.iloc[-1]), 2),
        "lower_band": round(float(lower_band.iloc[-1]), 2)
    }


# --------------------------------------------------
# 8. Relative Volume - Time Adjusted
# --------------------------------------------------


def calculate_relative_volume(df, lookback_sessions=10):

    if df.empty:
        return None

    # Filter regular NSE trading session
    session_df = df[
        (df["timestamp"].dt.time >= pd.Timestamp("09:15").time())
        & (df["timestamp"].dt.time <= pd.Timestamp("15:30").time())
    ].copy()

    if session_df.empty:
        return None

    # Latest regular-session candle
    latest = session_df.iloc[-1]

    latest_date = latest["timestamp"].date()
    latest_time = latest["timestamp"].strftime("%H:%M")

    latest_volume = float(latest["volume"])

    # Find same time slot from previous trading sessions
    historical_df = session_df[
        (session_df["timestamp"].dt.date < latest_date)
        & (
            session_df["timestamp"].dt.strftime("%H:%M")
            == latest_time
        )
    ].copy()

    # Keep latest 10 historical sessions
    historical_df = (
        historical_df
        .sort_values("timestamp")
        .groupby(historical_df["timestamp"].dt.date)
        .tail(1)
        .tail(lookback_sessions)
    )

    if historical_df.empty:
        return None

    # Calculate historical average volume
    average_volume = float(historical_df["volume"].mean())

    if average_volume <= 0:
        return None

    # Calculate RVOL
    relative_volume = latest_volume / average_volume

    return {
        "latest_volume": round(latest_volume, 2),
        "average_volume": round(average_volume, 2),
        "relative_volume": round(relative_volume, 2)
    }


# --------------------------------------------------
# 9. Volume SMA 20
# --------------------------------------------------

def calculate_volume_sma(df, period=20):

    if df.empty:
        return None

    # Current candle volume
    latest_volume = float(df["volume"].iloc[-1])

    # Calculate Volume SMA 20
    volume_sma = df["volume"].rolling(
        window=period
    ).mean()

    latest_sma = volume_sma.iloc[-1]

    if pd.isna(latest_sma) or latest_sma <= 0:
        return None

    # Compare current volume with average volume
    volume_ratio = latest_volume / latest_sma

    # Volume classification
    if volume_ratio >= 1.5:
        category = "HIGH"
    elif volume_ratio >= 0.8:
        category = "MEDIUM"
    else:
        category = "LOW"

    return {
        "current_volume": round(latest_volume, 2),
        "volume_sma_20": round(float(latest_sma), 2),
        "volume_ratio": round(float(volume_ratio), 2),
        "volume_category": category
    }



# --------------------------------------------------
# 11. Calculate All Indicators
# --------------------------------------------------
def calculate_all_indicators(df):

    if df.empty:
        raise ValueError("No valid candle data available")

    return {
        "ema": calculate_ema(df),
        "vwap": calculate_vwap(df),
        "rsi": calculate_rsi(df),
        "macd": calculate_macd(df),
        "adx": calculate_adx(df),
        "atr": calculate_atr(df),
        "bollinger_bands": calculate_bollinger_bands(df),
        "relative_volume": calculate_relative_volume(df),
        "volume_sma_20": calculate_volume_sma(df)
    }

