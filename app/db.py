from pymongo import MongoClient
from . import config

_client = None
_db = None


def get_db():
    global _client, _db
    if _db is None:
        _client = MongoClient(config.MONGODB_URI, serverSelectionTimeoutMS=3000)
        _db = _client[config.MONGODB_DB]
    return _db


def set_db(db):
    global _db
    _db = db


def ping():
    get_db().command("ping")
