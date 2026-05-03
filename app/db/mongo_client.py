from typing import Any

from pymongo import MongoClient
from pymongo.database import Database

from app.config import settings


def get_db() -> Database:
    client: MongoClient[Any] = MongoClient(settings.mongo_uri)
    return client[settings.db_name]
