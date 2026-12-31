
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from pymongo import MongoClient, UpdateOne


class StockRepository:

    def __init__(self):
        load_dotenv()

        mongo_uri = os.getenv("MONGO_URI")

        if not mongo_uri:
            raise ValueError("MONGO_URI is missing in .env file")

        database_name = os.getenv(
            "MONGO_DATABASE",
            "intraday_analyzer"
        )

        self.client = MongoClient(mongo_uri)

        # Verify MongoDB connection
        self.client.admin.command("ping")

        self.database = self.client[database_name]

        collection_name = os.getenv(
            "MONGO_COLLECTION",
            "stock_indicators"
        )

        self.collection = self.database[collection_name]

        # Unique index for stock symbol
        self.collection.create_index(
            "symbol",
            unique=True
        )

        print("MongoDB connection established")

    # --------------------------------------------------
    # Close MongoDB Connection
    # --------------------------------------------------

    def close(self):
        """Close MongoDB connection."""

        if self.client:
            self.client.close()
            print("MongoDB connection closed")

    # --------------------------------------------------
    # Get Stock Symbols
    # --------------------------------------------------

    def get_symbols(self):
        """
        Fetch stock symbols from mine.all_symbols.
        Document field names represent symbols.
        Field values represent sectors.
        """

        symbols_database_name = os.getenv(
            "MONGO_SYMBOLS_DATABASE",
            "mine"
        )

        symbols_collection_name = os.getenv(
            "MONGO_SYMBOLS_COLLECTION",
            "all_symbols"
        )

        symbols_collection = self.client[
            symbols_database_name
        ][symbols_collection_name]

        documents = symbols_collection.find(
            {},
            {"_id": 0}
        )

        symbols = []

        for document in documents:

            for symbol, sector in document.items():

                if isinstance(sector, str) and sector.strip():
                    symbols.append(symbol.strip().upper())

        return list(dict.fromkeys(symbols))

    # --------------------------------------------------
    # Bulk Upsert Stock Data
    # --------------------------------------------------

    def bulk_upsert(self, documents):
        """
        Insert or update stock documents using symbol.
        """

        if not documents:
            return

        operations = []

        for document in documents:

            document["updated_at"] = datetime.now(
                ZoneInfo("Asia/Kolkata")
            ).isoformat()

            document.pop("updatedAt", None)
            document.pop("last_trade_time", None)

            operations.append(
                UpdateOne(
                    {"symbol": document["symbol"]},
                    {"$set": document},
                    upsert=True
                )
            )

        if operations:

            result = self.collection.bulk_write(
                operations,
                ordered=False
            )

            print(
                f"MongoDB upsert completed | "
                f"Inserted: {result.upserted_count} | "
                f"Modified: {result.modified_count}"
            )

    # --------------------------------------------------
    # Get Bullish Candidate Stocks
    # --------------------------------------------------

    def get_bullish_stocks(self):
        """
        Fetch stocks whose trading decision is not AVOID.
        Add sector information from mine.all_symbols.
        """

        stats_collection_name = os.getenv(
            "MONGO_STATS_COLLECTION",
            "stocks_stats"
        )

        stats_collection = self.database[
            stats_collection_name
        ]

        # Exclude AVOID and documents without a signal
        query = {
            "trading_decision.signal": {
                "$exists": True,
                "$ne": "AVOID"
            }
        }

        # Return only required fields
        projection = {
            "_id": 0,
            "symbol": 1,
            "daily_ohlc": 1,
            "updated_at": 1,
            "day_change": 1,
            "day_change_perc": 1,
            "exchange": 1,
            "indicator_summary": 1,
            "latest_price": 1,
            "trading_decision": 1
        }

        documents = list(
            stats_collection.find(
                query,
                projection
            ).sort("symbol", 1)
        )

        # --------------------------------------------------
        # Fetch Sector Mapping
        # --------------------------------------------------

        symbols_database_name = os.getenv(
            "MONGO_SYMBOLS_DATABASE",
            "mine"
        )

        symbols_collection_name = os.getenv(
            "MONGO_SYMBOLS_COLLECTION",
            "all_symbols"
        )

        symbols_collection = self.client[
            symbols_database_name
        ][symbols_collection_name]

        sector_mapping = {}

        for symbol_document in symbols_collection.find(
            {},
            {"_id": 0}
        ):

            for symbol, sector in symbol_document.items():

                if isinstance(sector, str):

                    sector_mapping[
                        symbol.strip().upper()
                    ] = sector.strip()

        # --------------------------------------------------
        # Add Sector to Each Stock
        # --------------------------------------------------

        for document in documents:

            symbol = document.get(
                "symbol",
                ""
            ).strip().upper()

            document["sector"] = sector_mapping.get(
                symbol,
                "Unknown"
            )

        return [
            self.serialize_mongo_document(document)
            for document in documents
        ]

    # --------------------------------------------------
    # MongoDB Document Serialization
    # --------------------------------------------------

    @staticmethod
    def serialize_mongo_document(document):
        """
        Convert MongoDB special types into JSON-compatible values.
        """

        if isinstance(document, dict):

            return {
                key: StockRepository.serialize_mongo_document(value)
                for key, value in document.items()
            }

        if isinstance(document, list):

            return [
                StockRepository.serialize_mongo_document(item)
                for item in document
            ]

        if isinstance(document, datetime):
            return document.isoformat()

        return document
