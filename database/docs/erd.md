# ERD — Operational schema

Source of truth is `db/migrations/` (and the generated `db/schema.sql`); this is the human view.
GitHub renders the Mermaid diagram inline.

```mermaid
erDiagram
    customer  ||--o{ site : owns
    customer  ||--o| residential_customer : "RESIDENTIAL is-a"
    customer  ||--o| commercial_customer : "COMMERCIAL is-a"
    segment   ||--o{ site : classifies
    site      ||--o{ meter : "has"
    rate_plan ||--o{ contract : "priced by"
    rate_plan ||--o| fixed_rate_plan : "FIXED is-a"
    rate_plan ||--o| floating_rate_plan : "FLOATING is-a"
    contract  ||--o{ contract_site : covers
    site      ||--o{ contract_site : "covered by"
    meter     ||--o{ meter_reading : records

    customer {
      bigint customer_id PK
      text   customer_type
      text   legal_name
      text   billing_email
    }
    residential_customer {
      bigint customer_id PK "FK to customer"
      date   date_of_birth
      text   contact_phone
    }
    commercial_customer {
      bigint  customer_id PK "FK to customer"
      text    business_number UK
      text    industry_code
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
      bigint rate_plan_id FK
      date   start_date
      date   end_date
      text   contract_status
    }
    contract_site {
      bigint contract_id PK "FK to contract"
      bigint site_id PK "FK to site"
      date   start_date PK
      date   end_date
    }
    meter_reading {
      bigint      meter_id PK "FK to meter"
      timestamptz reading_ts PK
      numeric     consumption_mwh
    }
```

**Reading it:**
- `customer` is a **supertype**; exactly one of `residential_customer` / `commercial_customer` specializes it (total + disjoint, disjointness enforced by the composite `(customer_id, customer_type)` FK).
- `rate_plan` is a **supertype**; exactly one of `fixed_rate_plan` / `floating_rate_plan` specializes it.
- A `contract` covers one or more `site`s through the **`contract_site`** associative entity (many-to-many), which carries the coverage period `[start_date, end_date)`. An `EXCLUDE` constraint prevents a site being under two contracts whose periods overlap. The customer is reached via the site (`site -> customer`), not stored on `contract`.
- `meter_reading` is the large **fact** table, partitioned monthly by `reading_ts`.
```