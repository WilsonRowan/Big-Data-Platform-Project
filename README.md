# Big Data Platform Engineering Project

## Project Overview

In this project, we built a MongoDB-based data pipeline using a large DataCo supply chain dataset. The goal was to take raw CSV data, load it into a database, clean and validate it, and then generate useful insights through aggregation and visualizations with streamlit.

The pipeline is split into three stages:

Raw data ingestion
Data cleaning and validation
Aggregation and analysis

We used Python (with Pandas and Pydantic) for processing, MongoDB for storage, and Tableau for visualization.

Our main goal was to understand how product categories, regions, and delivery performance impact sales and risk.

## Platform Chosen and Why

We used MongoDB because the dataset contains a wide range of attributes across orders, customers, products, and shipping details. Since the data is semi-structured and fairly large, MongoDB’s document-based format made it a good fit.

MongoDB is used as the actual platform for every layer:

- Raw layer: `raw_dataco`
- Clean layer: `clean_dataco`
- Aggregate layer: `agg_category_sales`, `agg_region_sales`, `agg_delivery_risk`
- Reliability layer: `bad_records`, `pipeline_checkpoints`

## Database Description

The Docker Compose environment runs MongoDB 6 as a single-node replica set named `rs0`

Dataset: `data/dataco_expanded.csv`

- Rows loaded: 1,048,575
- Columns: 56
- Format: CSV
- Complexity: order events, shipping metrics, customer geography, product/category fields, timestamps, numeric business measures, and missing values.

## Architecture

- `architecture/architecture.mmd`: flow chart
- `architecture/bigdataproject.drawio.png`: diagram screenshot

## Setup Instructions

```powershell
copy .env.example .env
docker compose up -d --force-recreate
docker exec bigdata_mongo mongosh --quiet --eval "try { rs.status().ok } catch (e) { rs.initiate({_id:'rs0',members:[{_id:0,host:'localhost:27017'}]}).ok }"
uv sync
uv run python -m app.main
uv run python -m app.performance.query_performance
uv run python -m app.reliability.demo_failure
uv run pytest
uv run mypy --explicit-package-bases app
uv run streamlit run dashboard/app.py
```

Without UV, install from `requirements.txt` and run the same Python modules with your local Python environment.

## Pipeline Stages

### Raw Layer

Script: `app/ingestion/load_data.py`

- Reads `data/dataco_expanded.csv` in 50,000-row pandas chunks.
- Writes original records into `raw_dataco`.
- Uses retry logic and writes progress to `pipeline_checkpoints`.
- `app/ingestion/verify_data.py` prints row count, field count, field names, and a sample document from MongoDB.

Verified run:

- Raw document count: 1,048,575
- Raw field count: 56

### Clean Layer

Script: `app/cleaning/clean_data.py`

Cleaning steps:

- Standardizes column names.
- Removes duplicate rows.
- Normalizes text with trim/lowercase and missing text handling.
- Standardizes date/time fields.
- Coerces numeric fields and handles missing numeric values.
- Validates records with `DatacoRecord` Pydantic schema.
- Captures validation failures in `bad_records`.

Business transformations:

- `high_value_order`: sales >= 500.
- `sales_band`: low, standard, or high order value.
- `shipping_delay_days`: actual shipping days minus scheduled shipping days.
- `is_delayed`: derived delay flag.

Verified run:

- Clean rows inserted: 1,048,575
- Invalid rows captured during full run: 0

### Aggregated Layer

Script: `app/aggregations/aggregations.py`

- `agg_category_sales`: category revenue, average profit, order count.
- `agg_region_sales`: market/region revenue, average order value, order count.
- `agg_delivery_risk`: late-risk rate and shipping delay gap by delivery status.

Each aggregation maps directly to one dashboard visualization and one business question:

- Which product categories drive the most revenue?
- Which markets and regions generate the most sales?
- Which delivery statuses create the highest late-delivery risk?

## Query Modeling and Performance

Script: `app/performance/query_performance.py`

Test query:

```python
{"market": "pacific asia", "order_region": "southeast asia"}
```

Indexes:

- `idx_market_region`: compound index on `market`, `order_region`
- `idx_category`: category dashboard filtering
- `idx_delivery_status`: delivery-risk dashboard queries
- `idx_order_date`: time-oriented exploration

Verifieded performance script:

- Before index: `COLLSCAN`, 0.040464 seconds
- After index: `IXSCAN` through `idx_market_region`, 0.038888 seconds
- Improvement: 1.04x on the local test query

Shard-key logic: for a larger sharded MongoDB deployment, `{ market: 1, order_region: 1 }` fits the regional dashboard access pattern. The trade-off is that category-only and delivery-status-only queries depend on secondary indexes.

## Reliability

Reliability features:

- Retry logic around raw ingestion in `app/utils/retry.py`.
- Chunk check-pointing in `pipeline_checkpoints`.
- File logging in `logs/pipeline.log`.
- Validation failure capture in `bad_records`.
- Failure demo in `app/reliability/demo_failure.py`.

Verified failure scenario:

- A bad record with `late_delivery_risk=7`, negative sales, and zero quantity is rejected by Pydantic.
- The script reports `Valid records: 0`, `Invalid records captured: 1`.
- The failure is written to `bad_records`.

## Visualizations

Dashboard file: `dashboard/app.py`

- Which selected categories drive the most revenue?
- Which regions generate the most sales?
- How are sales trending over time?
- What delivery statuses run furthest behind or ahead schudule?


Interactive controls include:

- Market filter
- Region filter
- Time Range
- Categories Shown range
- Category drill-down


## Project Structure

```bigdatadashboard
app/
  aggregations/
  cleaning/
  db/
  ingestion/
  models/
  performance/
  reliability/
  tests/
  utils/
architecture/
dashboard/
data/
logs/
docker-compose.yml
pyproject.toml
requirements.txt
```

## Quality Checks

pytest: 5 passed
mypy: Success, no issues found in 23 source files
```
```
## Presentation Video



## Team Members

- Raymond Wilson
- Anthony Panaro
- Victor Villatoro
