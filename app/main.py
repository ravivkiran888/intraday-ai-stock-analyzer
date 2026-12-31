from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.integrations.groww_client import create_groww_client
from app.services.groww_service import GrowwService
from app.services.stock_processor import process_stock
from app.repositories.stock_repository import StockRepository



# Configuration
BATCH_SIZE = 50
MAX_API_CALLS_PER_SECOND = 10
HISTORICAL_LOOKBACK_DAYS = 15
repository = StockRepository()

# Load symbols from MongoDB
SYMBOLS = repository.get_symbols()

if not SYMBOLS:
    raise ValueError("No stock symbols found in MongoDB")

# Replace or populate this list from your existing symbol source.
# The processing code supports any number of symbols.
# Load symbols dynamically from MongoDB
symbols = repository.get_symbols()

if not symbols:
    raise ValueError("No stock symbols found in MongoDB all_symbols")

print(f"Loaded {len(symbols)} stock symbols")

# Process dynamically loaded symbols
for batch_start in range(0, len(symbols), BATCH_SIZE):

    batch = symbols[
        batch_start:batch_start + BATCH_SIZE
    ]

    # Keep your existing batch processing logic here.

def process_symbols_in_batches(symbols, groww_service, stock_repository):
    if not symbols:
        print("No symbols configured. Nothing to process.")
        return []

    end_time = datetime.now(ZoneInfo("Asia/Kolkata")).replace(tzinfo=None)
    start_time = end_time - timedelta(days=HISTORICAL_LOOKBACK_DAYS)

    all_results = []
    total_batches = (len(symbols) + BATCH_SIZE - 1) // BATCH_SIZE

    for batch_start in range(0, len(symbols), BATCH_SIZE):
        batch_number = (batch_start // BATCH_SIZE) + 1
        batch = symbols[batch_start:batch_start + BATCH_SIZE]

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
                # Continue with the remaining symbols; retries are intentionally
                # not implemented yet, as requested.
                print(f"Failed {symbol}: {exc}")

        # Save each completed batch; one document per symbol is upserted.
        if batch_results:
            stock_repository.bulk_upsert(batch_results)

        all_results.extend(batch_results)
        print(
            f"Finished batch {batch_number}/{total_batches}: "
            f"{len(batch_results)} successful"
        )

    return all_results


def main():
    groww_client = create_groww_client()
    groww_service = GrowwService(
        groww_client=groww_client,
        max_calls_per_second=MAX_API_CALLS_PER_SECOND
    )

    stock_repository = StockRepository()
    try:
        results = process_symbols_in_batches(
            SYMBOLS,
            groww_service,
            stock_repository
        )
        print(f"Processing complete. Successful symbols: {len(results)}")
    finally:
        stock_repository.close()


if __name__ == "__main__":
    main()
