import os

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

client = MongoClient(os.getenv("MONGODB_URI", "mongodb://localhost:27017"), tz_aware=True)


def get_db():
    return client[os.getenv("MONGODB_DB", "salesflow")]


def run_transaction(db, operation):
    """Exécute operation(session) dans une transaction MongoDB.

    MONGODB_TRANSACTIONS=false : uniquement pour un serveur local seul
    (les transactions exigent un replica set ou mongos).
    """
    if os.getenv("MONGODB_TRANSACTIONS", "true").lower() == "false":
        return operation(None)
    with db.client.start_session() as session:
        return session.with_transaction(operation)
