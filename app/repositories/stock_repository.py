
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from pymongo import MongoClient, UpdateOne


class StockRepository:

    def __init__(self):
        load_dotenv()

        mongo_uri = os.getenv("MONGO_URI")

        database_name = os.getenv(
            "MONGO_DATABASE",
            "intraday_analyzer"
        )

        if not mongo_uri:
            raise ValueError("MONGO_URI is missing in .env")

        self.client = MongoClient(
            mongo_uri,
            serverSelectionTimeoutMS=5000
        )

        self.client.admin.command("ping")

        self.database = self.client[database_name]

        # Collection for stock indicator documents
        collection_name = os.getenv(
            "MONGO_COLLECTION",
            "stock_indicators"
        )

        self.collection = self.database[collection_name]

        self.collection.create_index(
            "symbol",
            unique=True
        )

        print("MongoDB connected successfully")

    # --------------------------------------------------
    # GET SYMBOLS FROM MONGODB
    # --------------------------------------------------

    def get_symbols(self):
        """
        Read stock symbols from all_symbols collection.

        Example document:
        {
            "YESBANK": "Banking",
            "SDE": "IT",
            "IDFCFIRSTB": "Banking"
        }
        """

        symbols_database_name = os.getenv(
            "MONGO_SYMBOLS_DATABASE",
            "mine"
        )

        symbols_collection_name = os.getenv(
            "MONGO_SYMBOLS_COLLECTION",
            "all_symbols"
        )

        symbols_database = self.client[
            symbols_database_name
        ]

        symbols_collection = symbols_database[
            symbols_collection_name
        ]

        documents = symbols_collection.find(
            {},
            {"_id": 0}
        )

        symbols = []

        for document in documents:
            for symbol, sector in document.items():

                if (
                    isinstance(sector, str)
                    and sector.strip()
                ):
                    symbols.append(
                        symbol.strip().upper()
                    )

        # Remove duplicates
        symbols = list(dict.fromkeys(symbols))

        print(
            f"Total symbols loaded from MongoDB: {len(symbols)}"
        )

        return symbols

    # --------------------------------------------------
    # BULK UPSERT STOCK DOCUMENTS
    # --------------------------------------------------

    def bulk_upsert(self, documents):

        if not documents:
            print("No documents to save")
            return None

        operations = []

        for document in documents:

            if not document.get("symbol"):
                continue

            doc = dict(document)

            doc["updated_at"] = datetime.now(
                ZoneInfo("Asia/Kolkata")
            ).isoformat()

            doc.pop("updatedAt", None)
            doc.pop("last_trade_time", None)

            operations.append(
                UpdateOne(
                    {"symbol": doc["symbol"]},
                    {"$set": doc},
                    upsert=True
                )
            )

        if not operations:
            print("No valid documents to save")
            return None

        result = self.collection.bulk_write(
            operations,
            ordered=False
        )


        return result

    # --------------------------------------------------
    # CLOSE CONNECTION
    # --------------------------------------------------

    def close(self):
        self.client.close()
        print("MongoDB connection closed")
