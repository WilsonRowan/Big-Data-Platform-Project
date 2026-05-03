import pandas as pd
from pymongo import InsertOne

from app.config import settings
from app.db.mongo_client import get_db
from app.utils.logger import logger
from app.utils.retry import retry


@retry(times=3, delay=2)
def load_raw_data() -> None:
    db = get_db()
    raw = db[settings.raw_collection]
    checkpoints = db[settings.checkpoint_collection]

    logger.info("Starting raw data ingestion from %s", settings.csv_path)
    raw.delete_many({})

    inserted = 0
    chunks = pd.read_csv(settings.csv_path, chunksize=settings.ingest_chunk_size)
    for chunk_number, chunk in enumerate(chunks, start=1):
        records = chunk.where(pd.notna(chunk), None).to_dict(orient="records")
        operations = [InsertOne(record) for record in records]
        if operations:
            raw.bulk_write(operations, ordered=False)
            inserted += len(operations)

        checkpoints.update_one(
            {"stage": "raw_ingestion"},
            {
                "$set": {
                    "stage": "raw_ingestion",
                    "source_file": str(settings.csv_path),
                    "last_completed_chunk": chunk_number,
                    "rows_inserted": inserted,
                    "status": "running",
                }
            },
            upsert=True,
        )
        logger.info("Inserted raw chunk %s; cumulative rows=%s", chunk_number, inserted)

    checkpoints.update_one(
        {"stage": "raw_ingestion"},
        {"$set": {"status": "complete", "rows_inserted": inserted}},
        upsert=True,
    )
    logger.info("Inserted %s records into %s", inserted, settings.raw_collection)
    print(f"Inserted {inserted} raw records into MongoDB")
