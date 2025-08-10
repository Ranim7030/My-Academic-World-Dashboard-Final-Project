import os
from typing import Any, Dict, List, Optional

from pymongo import MongoClient
from pymongo.collection import Collection


def get_mongo_client() -> MongoClient:
    """Create and return a new MongoDB client using environment variables.

    Required environment variables:
    - MONGO_URI (e.g., mongodb://localhost:27017)
    - MONGO_DB (default database name)

    To connect your database, set these variables in your environment or a .env file.
    """
    mongo_uri = os.getenv("MONGO_URI")
    if not mongo_uri:
        raise ValueError("Missing MongoDB environment variable MONGO_URI.")
    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=3000)
    return client


def get_database(db_name: Optional[str] = None):
    client = get_mongo_client()
    database_name = db_name or os.getenv("MONGO_DB")
    if not database_name:
        raise ValueError("Missing MongoDB environment variable MONGO_DB.")
    return client[database_name]


def ping_mongo() -> bool:
    try:
        client = get_mongo_client()
        try:
            client.admin.command("ping")
            return True
        finally:
            client.close()
    except Exception:
        return False


def count_documents(collection_name: str, filter_query: Optional[Dict[str, Any]] = None) -> int:
    db = get_database()
    collection: Collection = db[collection_name]
    return int(collection.count_documents(filter_query or {}))


def aggregate_collection(
    collection_name: str, pipeline: List[Dict[str, Any]], allow_disk_use: bool = False
) -> List[Dict[str, Any]]:
    db = get_database()
    collection: Collection = db[collection_name]
    cursor = collection.aggregate(pipeline, allowDiskUse=allow_disk_use)
    return list(cursor)


def top_status_breakdown(collection_name: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Example aggregation from a hypothetical 'orders' collection with a 'status' field."""
    pipeline: List[Dict[str, Any]] = [
        {"$group": {"_id": "$status", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": limit},
    ]
    return aggregate_collection(collection_name, pipeline)