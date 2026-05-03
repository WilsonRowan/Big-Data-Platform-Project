import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    mongo_uri: str = os.getenv(
        "MONGO_URI",
        "mongodb://localhost:27017/?replicaSet=rs0&directConnection=true",
    )
    db_name: str = os.getenv("DB_NAME", "big_data_project")
    csv_path: Path = Path(os.getenv("CSV_PATH", "data/dataco_expanded.csv"))

    raw_collection: str = os.getenv("RAW_COLLECTION", "raw_dataco")
    clean_collection: str = os.getenv("CLEAN_COLLECTION", "clean_dataco")
    bad_records_collection: str = os.getenv("BAD_RECORDS_COLLECTION", "bad_records")
    checkpoint_collection: str = os.getenv("CHECKPOINT_COLLECTION", "pipeline_checkpoints")

    agg_category_collection: str = os.getenv("AGG_CATEGORY_COLLECTION", "agg_category_sales")
    agg_region_collection: str = os.getenv("AGG_REGION_COLLECTION", "agg_region_sales")
    agg_delivery_collection: str = os.getenv("AGG_DELIVERY_COLLECTION", "agg_delivery_risk")
    agg_category_monthly_collection: str = os.getenv(
        "AGG_CATEGORY_MONTHLY_COLLECTION",
        "agg_category_monthly",
    )
    agg_delivery_monthly_collection: str = os.getenv(
        "AGG_DELIVERY_MONTHLY_COLLECTION",
        "agg_delivery_monthly",
    )

    ingest_chunk_size: int = int(os.getenv("INGEST_CHUNK_SIZE", "50000"))


settings = Settings()
