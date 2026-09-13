# ERD — Operational schema

Source of truth is `db/migrations/` (and the generated `db/schema.sql`); this is the human view.
GitHub renders the Mermaid diagram inline.

```mermaid
erDiagram
    customer ||--o{ site : owns
    segment  ||--o{ site : classifies
    site     ||--o{ meter : "has"
    site     ||--o{ contract : "billed by"
    rate_plan ||--o{ contract : "priced by"
    rate_plan ||--o| fixed_rate_plan : "FIXED is-a"
    rate_plan ||--o| floating_rate_plan : "FLOATING is-a"
    meter    ||--o{ meter_reading : records

    customer {
      bigint customer_id PK
      text   legal_name
      text   billing_email
    }
    segment {
      text segment_code PK
      text description
    }
    site {
      bigint site_id PK
      bigint customer_id FK
      text   segment_code FK
      text   street
      text   city
      text   province
      text   postal_code
      text   site_status
    }
    meter {
      bigint meter_id PK
      bigint site_id FK
      text   meter_serial UK
      date   install_date
      text   meter_status
    }
    rate_plan {
      bigint rate_plan_id PK
      text   plan_type
      text   plan_name
      date   effective_from
      date   effective_to
    }
    fixed_rate_plan {
      bigint  rate_plan_id PK "FK to rate_plan"
      numeric price_per_mwh
    }
    floating_rate_plan {
      bigint  rate_plan_id PK "FK to rate_plan"
      numeric adder_per_mwh
      numeric floor_per_mwh
      numeric cap_per_mwh
    }
    contract {
      bigint contract_id PK
      text   contract_number UK
      bigint site_id FK
      bigint rate_plan_id FK
      date   start_date
      date   end_date
      text   contract_status
    }
    meter_reading {
      bigint      meter_id PK "FK to meter"
      timestamptz reading_ts PK
      numeric     consumption_mwh
    }
```

**Reading it:**
- `rate_plan` is a **supertype**; exactly one of `fixed_rate_plan` / `floating_rate_plan` specializes it.
- A `contract` points at a `site` (the customer is reached via the site, not stored twice).
- `meter_reading` is the large **fact** table, partitioned monthly by `reading_ts`.
