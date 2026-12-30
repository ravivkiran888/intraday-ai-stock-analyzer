import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from pymongo import MongoClient, UpdateOne


class StockRepository:
    """MongoDB repository: one latest document per stock symbol."""

    def __init__(self):
        load_dotenv()

        mongo_uri = os.getenv("MONGO_URI")
        database_name = os.getenv(
            "MONGO_DATABASE",
            "intraday_analyzer"
        )
        collection_name = os.getenv(
            "MONGO_COLLECTION",
            "stock_indicators"
        )

        if not mongo_uri:
            raise ValueError(
                "MONGO_URI is missing. Add it to your project .env file."
            )

        self.client = MongoClient(
            mongo_uri,
            serverSelectionTimeoutMS=5000
        )

        # Verify connectivity early so configuration errors are clear.
        self.client.admin.command("ping")

        self.collection = self.client[database_name][collection_name]

        # The user's intended model is one latest document per symbol.
        self.collection.create_index("symbol", unique=True)

    def bulk_upsert(self, documents):
        if not documents:
            print("No documents to save to MongoDB.")
            return None

        operations = []

        for document in documents:
            if not document.get("symbol"):
                continue

            doc = dict(document)
            doc["updated_at"] = datetime.now(ZoneInfo("Asia/Kolkata"))

            operations.append(
                UpdateOne(
                    {"symbol": doc["symbol"]},
                    {"$set": doc},
                    upsert=True
                )
            )

        if not operations:
            print("No valid stock documents to save.")
            return None

        result = self.collection.bulk_write(
            operations,
            ordered=False
        )

        print(
            "MongoDB bulk upsert completed: "
            f"matched={result.matched_count}, "
            f"modified={result.modified_count}, "
            f"inserted={len(result.upserted_ids)}"
        )

        return result

    def close(self):
        self.client.close()
