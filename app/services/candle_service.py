
import pandas as pd


def prepare_candles(historical_candles_response):

    candles = historical_candles_response["candles"]

    df = pd.DataFrame(
        candles,
        columns=[
            "timestamp",
            "open",
            "high",
            "low",
            "close",
            "volume",
            "open_interest"
        ]
    )

    # Convert ISO timestamp strings to datetime
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    # Convert numeric fields
    numeric_columns = [
        "open", "high", "low", "close", "volume"
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    # Remove candles with missing OHLC values
    df = df.dropna(
        subset=["open", "high", "low", "close"]
    )

    # Missing volume is treated as zero
    df["volume"] = df["volume"].fillna(0)

    # Sort chronologically
    df = df.sort_values("timestamp").reset_index(drop=True)

    return df
