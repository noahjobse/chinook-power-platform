# Architecture

End-to-end data flow for the Chinook Power Data Platform. Storage splits **by data temperature**:
PostgreSQL holds operational master data, the **live** layer, and the interval fact; BigQuery holds
**five years of history** for the dimensional model and the performance benchmark. (ClickHouse and
Kafka were dropped in the stack revision, see [`decisions.md`](decisions.md) D13.) Green = built
today; dashed grey = planned/stub.

```mermaid
flowchart LR
  subgraph SRC["External sources"]
    AESO["AESO Public API<br/>pool price, SMP, AIL"]
    ECCC["ECCC<br/>temperature"]
  end

  GEN["Synthetic generator<br/>db/synthetic"]

  subgraph ING["Ingestion (ingestion/)"]
    SPARK["PySpark batch<br/>5yr backfill"]
    POLL["Scheduled micro-batch<br/>AESO poll"]
  end

  subgraph OPS["Operational + live (db/)"]
    PG[("PostgreSQL<br/>3NF master + live +<br/>meter_reading fact")]
  end

  subgraph WH["Warehouse (transform/)"]
    DBT["dbt star schema<br/>Type-2 SCDs"]
    BQ[("BigQuery<br/>5yr, hourly")]
  end

  DAG["Dagster<br/>orchestration"]

  subgraph SERVE["Serving"]
    GRAF["Grafana<br/>dashboards"]
    API["FastAPI<br/>api/"]
    FE["Accessible frontend<br/>frontend/"]
  end

  AESO --> SPARK --> BQ
  ECCC --> SPARK
  AESO --> POLL --> PG
  GEN --> PG
  PG -->|hourly rollup + source dims| DBT --> BQ
  DAG -.orchestrates.-> SPARK
  DAG -.-> POLL
  DAG -.-> DBT
  PG --> GRAF
  BQ --> GRAF
  PG --> API
  BQ --> API
  GRAF -->|embedded panels| FE
  API --> FE

  classDef built fill:#1f7a3d,stroke:#0d3b1e,color:#ffffff;
  classDef planned fill:#8a8f98,stroke:#3a3f47,color:#ffffff,stroke-dasharray:4 3;
  class PG,GEN built;
  class AESO,ECCC,SPARK,POLL,DBT,BQ,DAG,GRAF,API,FE planned;
```

**Read it:** a PySpark batch backfills five years of AESO market + weather data into BigQuery; a
scheduled PySpark micro-batch polls recent AESO data into the Postgres live layer. Synthetic
customers + interval data load into Postgres, whose live data + master entities roll up hourly into
the BigQuery warehouse (Type-2 SCDs there, not in the operational store). Dagster schedules the
graph. Grafana serves live-exposure + historical-margin dashboards; the accessible frontend embeds
those panels and reads native pieces from the FastAPI layer.

**Deployment:** PostgreSQL runs locally via `docker-compose`, kept deliberately (not a managed
tier) for the full-scale benchmark and a reproducible team environment (see [`decisions.md`](decisions.md)
D13). BigQuery (GCP) and Databricks Free Edition / Colab (PySpark) are the managed cloud components.

**Built today:** operational Postgres (`db/`) + synthetic generator. Everything else is scaffolded
(see the layer READMEs). Decisions behind this shape are in [`decisions.md`](decisions.md); the
data model is in [`erd.md`](erd.md).
