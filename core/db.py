import os

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

MONGO_URI = os.environ.get("MONGO_URI")
DB_NAME = os.environ.get("MONGO_DB", "seminar_conference")

if not MONGO_URI:
    raise RuntimeError(
        "MONGO_URI belum diatur. Isi dengan connection string MongoDB Atlas "
        "(contoh: mongodb+srv://user:password@cluster.xxxxx.mongodb.net)."
    )

_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
database = _client[DB_NAME]


def col(name):
    """Ambil koleksi MongoDB berdasarkan nama."""
    return database[name]
