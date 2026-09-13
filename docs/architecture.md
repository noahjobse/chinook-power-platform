# Architecture

End-to-end data flow for the Chinook Power Data Platform. Storage is split **by data
temperature**: ClickHouse answers "what's happening now", BigQuery answers "what happened over
time", Postgres holds the operational truth. Green = built today; dashed grey = planned/stub.

```mermaid
flowchart LR
  subgraph SRC["External sources"]
    AESO["AESO Public API<br/>pool price, SMP, AIL"]
    ECCC["ECCC<br/>temperature"]
  end

  GEN["Synthetic generator<br/>db/synthetic"]

  subgraph ING["Ingestion (ingestion/)"]
    SPARK["Spark batch<br/>5yr backfill"]
    KAFKA["Kafka / Aiven<br/>streaming"]
  end

  subgraph OPS["Operational DB (db/)"]
    PG[("Postgres 16<br/>3NF master +<br/>meter_reading fact")]
  end

  CH[("ClickHouse<br/>30d, minute grain")]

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
  AESO --> KAFKA --> CH
  CH -->|hourly rollup| BQ
  GEN --> PG
  PG -->|source dimensions| DBT --> BQ
  DAG -.orchestrates.-> SPARK
  DAG -.-> KAFKA
  DAG -.-> DBT
  CH --> GRAF
  BQ --> GRAF
  PG --> API
  BQ --> API
  GRAF -->|embedded panels| FE
  API --> FE

  classDef built fill:#1f7a3d,stroke:#0d3b1e,color:#ffffff;
  classDef planned fill:#8a8f98,stroke:#3a3f47,color:#ffffff,stroke-dasharray:4 3;
  class PG,GEN built;
  class AESO,ECCC,SPARK,KAFKA,CH,DBT,BQ,DAG,GRAF,API,FE planned;
```

**Read it:** real market data flows in from AESO (batch backfill via Spark, live via Kafka).
Streaming lands in ClickHouse at minute grain; an hourly rollup is the seam into BigQuery.
Synthetic customers + interval data load into Postgres, whose master entities also feed the
warehouse as source dimensions (Type-2 SCDs there, not in the operational store). Dagster
schedules the whole graph. Grafana serves live-exposure + historical-margin dashboards; the
accessible frontend embeds those panels and reads native pieces from the FastAPI layer.

**Deployment:** local stack via `docker-compose`; target is an Azure VM (Canada Central), with
BigQuery (GCP) and Kafka (Aiven) as managed services. See [`../infra/`](../infra/).

**Built today:** operational Postgres (`db/`) + synthetic generator. Everything else is scaffolded
(see the layer READMEs). Decisions behind this shape are in [`decisions.md`](decisions.md); the
data model is in [`erd.md`](erd.md).
