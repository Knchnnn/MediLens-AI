import os
from pymongo import MongoClient

url = os.getenv("MONGO_URL", "mongodb://localhost:27017")
if url == "mock":  # tests only
    import mongomock
    client = mongomock.MongoClient()
else:
    client = MongoClient(url, serverSelectionTimeoutMS=3000)
db = client[os.getenv("MONGO_DB", "medilens")]

def create_indexes():
    db.users.create_index("username", unique=True)
    db.users.create_index("email", unique=True)
    db.reports.create_index("user_id")
    db.test_results.create_index("report_id")
