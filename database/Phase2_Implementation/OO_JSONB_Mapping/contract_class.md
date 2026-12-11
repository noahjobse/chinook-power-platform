# `contract` as an object-oriented class

The `contract` entity modelled as classes. `RatePlan` is a base class with `FixedRatePlan` and
`FloatingRatePlan` subclasses (mirrors the fixed/floating supertype-subtype in the schema), and a
`Contract` is composed of one `RatePlan` plus a list of the `Site` objects it covers.

```mermaid
classDiagram
    class Contract {
        +int contract_id
        +string contract_number
        +string status
        +date start_date
        +date end_date
        +int totalCoveredSites()
    }
    class RatePlan {
        +int rate_plan_id
        +string plan_name
        +date effective_from
        +date effective_to
        +decimal priceFor(mwh)
    }
    class FixedRatePlan {
        +decimal price_per_mwh
    }
    class FloatingRatePlan {
        +decimal adder_per_mwh
        +decimal floor_per_mwh
        +decimal cap_per_mwh
    }
    class Site {
        +int site_id
        +string segment_code
        +string city
    }
    RatePlan <|-- FixedRatePlan
    RatePlan <|-- FloatingRatePlan
    Contract "1" *-- "1" RatePlan : on
    Contract "1" *-- "many" Site : covers
```

**Inheritance:** `FixedRatePlan` and `FloatingRatePlan` extend `RatePlan`. Fixed carries a single
`price_per_mwh`; floating carries an `adder_per_mwh` with an optional `floor`/`cap`. `priceFor(mwh)`
is overridden per subclass.

**Composition:** a `Contract` holds exactly one `RatePlan` and a list of covered `Site` objects
(the `contract_site` coverage periods). This is the shape the JSONB projection serialises:
the rate plan as a nested object, the sites as an array (see `populate_contract_document.sql`).

**Advantages of this representation:** the whole contract is one self-describing document, so it
is read and shipped in a single fetch (no joins), it is API/JSON-ready, and new optional fields can
be added without a schema migration.

**When to keep `contract` fully relational:** when referential integrity and business rules must be
enforced (the foreign keys, and the one-active-contract-per-site `EXCLUDE` constraint), and for the
analytical joins to `meter_reading` (aggregates over millions of rows). The relational tables stay
authoritative here; the document is a derived, read-optimised projection.
