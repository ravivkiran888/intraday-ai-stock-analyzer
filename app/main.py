
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.integrations.groww_client import create_groww_client
from app.services.groww_service import GrowwService
from app.services.stock_processor import process_stock
from app.repositories.stock_repository import StockRepository


# --------------------------------------------------
# Configuration
# --------------------------------------------------

BATCH_SIZE = 50
MAX_API_CALLS_PER_SECOND = 10
HISTORICAL_LOOKBACK_DAYS = 15

REFRESH_INTERVAL_SECONDS = 60


# --------------------------------------------------
# NSE Indices
# --------------------------------------------------

NSE_INDICES = sorted([
    "NIFTYAUTO",
    "FINNIFTY",
    "NIFTYMEDIA",
    "NIFTYPSUBANK",
    "NIFTYFMCG",
    "NIFTYREALTY",
    "NIFTYMETAL",
    "NIFTYPHARMA",
    "NIFTYCDTY",
    "BANKNIFTY",
    "NIFTY",
    "NIFTYIT",
    "NIFTYPVTBANK"
])


# --------------------------------------------------
# Initialize FastAPI
# --------------------------------------------------

app = FastAPI(
    title="Intraday AI Stock Analyzer",
    description="Intraday stock analysis and NSE indices using Groww API",
    version="1.0.0"
)


# --------------------------------------------------
# CORS Configuration
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# Initialize Groww Client and Service
# --------------------------------------------------

groww_client = create_groww_client()

groww_service = GrowwService(
    groww_client=groww_client,
    max_calls_per_second=MAX_API_CALLS_PER_SECOND
)


# --------------------------------------------------
# Initialize MongoDB Repository
# --------------------------------------------------

repository = StockRepository()


# --------------------------------------------------
# Health Check
# --------------------------------------------------

@app.get("/health")
def health_check():

    return {
        "success": True,
        "message": "Intraday AI Stock Analyzer API is running"
    }


# --------------------------------------------------
# NSE Indices API
# --------------------------------------------------

@app.get("/api/v1/indices")
def get_nse_indices():

    results = []
    errors = []

    for symbol in NSE_INDICES:

        try:

            quote = groww_service.fetch_live_quote(symbol)

            results.append({
                "symbol": symbol,
                "data": quote
            })

        except Exception as exc:

            errors.append({
                "symbol": symbol,
                "error": str(exc)
            })

    return {
        "success": len(errors) == 0,
        "exchange": "NSE",
        "segment": "CASH",
        "total_indices": len(NSE_INDICES),
        "successful": len(results),
        "failed": len(errors),
        "indices": results,
        "errors": errors
    }


# --------------------------------------------------
# BUY Stocks API
# --------------------------------------------------

@app.get("/api/v1/stocks/bullish")
def get_bullish_stocks():

    try:

        stocks = repository.get_bullish_stocks()

        return {
            "success": True,
            "strategy": "INTRADAY_BULLISH",
            "filter": "trading_decision.signal == BUY",
            "count": len(stocks),
            "stocks": stocks
        }

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=str(exc)
        )


# --------------------------------------------------
# Process Stock Symbols in Batches
# --------------------------------------------------

def process_symbols_in_batches(
    symbols,
    groww_service,
    stock_repository
):

    if not symbols:

        print("No symbols configured. Nothing to process.")

        return []

    end_time = datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).replace(tzinfo=None)

    start_time = end_time - timedelta(
        days=HISTORICAL_LOOKBACK_DAYS
    )

    all_results = []

    total_batches = (
        len(symbols) + BATCH_SIZE - 1
    ) // BATCH_SIZE

    for batch_start in range(
        0,
        len(symbols),
        BATCH_SIZE
    ):

        batch_number = (
            batch_start // BATCH_SIZE
        ) + 1

        batch = symbols[
            batch_start:batch_start + BATCH_SIZE
        ]

        print(
            f"Starting batch {batch_number}/{total_batches} "
            f"({len(batch)} symbols)"
        )

        batch_results = []

        for symbol in batch:

            try:

                result = process_stock(
                    groww_service=groww_service,
                    symbol=symbol,
                    start_time=start_time,
                    end_time=end_time
                )

                batch_results.append(result)

                print(f"Completed {symbol}")

            except Exception as exc:

                print(f"Failed {symbol}: {exc}")

        # Save each completed batch to MongoDB

        if batch_results:

            stock_repository.bulk_upsert(
                batch_results
            )

        all_results.extend(batch_results)

        print(
            f"Finished batch {batch_number}/{total_batches}: "
            f"{len(batch_results)} successful"
        )

    return all_results


# --------------------------------------------------
# Main Execution - Stock Insertion
# --------------------------------------------------

def main():

    try:

        symbols = repository.get_symbols()

        if not symbols:

            raise ValueError(
                "No stock symbols found in MongoDB all_symbols"
            )

        print(f"Loaded {len(symbols)} stock symbols")

        results = process_symbols_in_batches(
            symbols=symbols,
            groww_service=groww_service,
            stock_repository=repository
        )

        print(
            f"Processing complete. "
            f"Successful symbols: {len(results)}"
        )

    finally:

        repository.close()


# --------------------------------------------------
# Application Entry Point
# --------------------------------------------------

if __name__ == "__main__":

    main()
