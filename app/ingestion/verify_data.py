from pprint import pprint

from app.config import settings
from app.db.mongo_client import get_db
from app.utils.logger import logger


def verify_raw_data() -> None:
    db = get_db()
    collection = db[settings.raw_collection]

    count = collection.count_documents({})
    sample = collection.find_one({}, {"_id": 0})
    schema_fields = sorted(sample.keys()) if sample else []

    logger.info("Raw document count: %s", count)
    logger.info("Raw document fields: %s", schema_fields)
    logger.info("Sample raw document: %s", sample)

    print(f"Raw document count: {count}")
    print(f"Raw document field count: {len(schema_fields)}")
    print("Raw document fields:")
    pprint(schema_fields)
    print("Sample raw document:")
    pprint(sample)
