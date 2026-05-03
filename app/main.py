from app.ingestion.load_data import load_raw_data
from app.ingestion.verify_data import verify_raw_data
from app.cleaning.clean_data import clean_data
from app.aggregations.aggregations import run_aggregations

def main() -> None:
    load_raw_data()
    verify_raw_data()
    clean_data()
    run_aggregations()

if __name__ == "__main__":
    main()