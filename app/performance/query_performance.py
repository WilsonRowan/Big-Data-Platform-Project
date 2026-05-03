import time
from pprint import pprint
from typing import Any

from pymongo.collection import Collection

from app.config import settings
from app.db.mongo_client import get_db


def time_query(collection: Collection, query: dict[str, Any]) -> float:
    start = time.perf_counter()
    list(collection.find(query, {"_id": 0}).limit(1000))
    return time.perf_counter() - start


def explain_winning_plan(collection: Collection, query: dict[str, Any]) -> dict[str, Any]:
    explain = collection.find(query).explain()
    return explain["queryPlanner"]["winningPlan"]


def main() -> None:
    db = get_db()
    collection = db[settings.clean_collection]

    query = {
        "market": "pacific asia",
        "order_region": "southeast asia",
    }

    print("Query being tested:")
    pprint(query)

    print("\nDropping existing non-default indexes...")
    collection.drop_indexes()

    print("\nRunning query BEFORE index...")
    before_time = time_query(collection, query)
    before_plan = explain_winning_plan(collection, query)

    print(f"Before index query time: {before_time:.6f} seconds")
    print("Before index winning plan:")
    pprint(before_plan)

    print("\nCreating indexes used by dashboard and business queries...")
    collection.create_index([("market", 1), ("order_region", 1)], name="idx_market_region")
    collection.create_index("category_name", name="idx_category")
    collection.create_index("delivery_status", name="idx_delivery_status")
    collection.create_index("order_date_dateorders", name="idx_order_date")

    print("\nRunning query AFTER index...")
    after_time = time_query(collection, query)
    after_plan = explain_winning_plan(collection, query)

    print(f"After index query time: {after_time:.6f} seconds")
    print("After index winning plan:")
    pprint(after_plan)

    improvement = before_time / after_time if after_time else float("inf")

    print("\nPerformance summary:")
    print(f"Before index: {before_time:.6f} seconds")
    print(f"After index:  {after_time:.6f} seconds")
    print(f"Improvement:   {improvement:.2f}x faster")
    db[settings.checkpoint_collection].update_one(
        {"stage": "query_performance"},
        {
            "$set": {
                "stage": "query_performance",
                "query": query,
                "before_seconds": before_time,
                "after_seconds": after_time,
                "improvement_factor": improvement,
                "after_index": "idx_market_region",
                "status": "complete",
            }
        },
        upsert=True,
    )
    print("\nShard key discussion:")
    print(
        "For a larger MongoDB sharded deployment, { market: 1, order_region: 1 } "
        "matches the dashboard's regional access pattern and spreads reads across "
        "major business regions. The trade-off is that single-category queries use "
        "secondary indexes instead of the shard key."
    )


if __name__ == "__main__":
    main()
