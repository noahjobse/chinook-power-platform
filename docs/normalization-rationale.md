# Normalization rationale — operational schema

Why the operational store is shaped the way it is. Companion to [`erd.md`](erd.md); the DDL lives
in `db/migrations/`.

## Normal form

Every table is in **3NF (BCNF in practice)**: each non-key column depends on the whole key and
nothing but the key. There are no repeating groups, no partial dependencies, and no transitive
dependencies between non-key columns.

## Deliberate modeling decisions

| Decision | Why |
|---|---|
| **Service address inlined on `site`** (street/city/province/postal) | The address is 1:1 with the site. A 1:1 relationship is not a 3NF violation; splitting it to its own table adds a join with no functional-dependency benefit. |
| **`rate_plan` supertype + `fixed_rate_plan` / `floating_rate_plan` subtypes** (class-table inheritance) | Fixed and floating plans have genuinely different attributes. Subtypes keep every column **NOT NULL and meaningful** instead of a single table full of type-conditional nullable columns. |
| **Disjointness via a composite `(rate_plan_id, plan_type)` FK** | A subtype row carries its own `plan_type` (CHECK-pinned) and FKs to `rate_plan` on the pair, so it is *structurally* unable to attach to a parent of the wrong type. No trigger needed. |
| **`customer` supertype + `residential_customer` / `commercial_customer` subtypes** (class-table inheritance) | The two kinds carry genuinely different attributes (commercial: `business_number`, `industry_code`; residential: `date_of_birth`, `contact_phone`), so specialization keeps those columns meaningful instead of type-conditional nullables. Same composite `(customer_id, customer_type)` FK for disjointness as `rate_plan`. |
| **`contract_site` associative table (contract ↔ site many-to-many)** | A portfolio contract can cover many sites and a site is served by many contracts over time, so the relationship is M:N. The junction carries the coverage period `[start_date, end_date)`; its composite PK `(contract_id, site_id, start_date)` lets a site re-join the same contract in a later period. An `EXCLUDE USING gist` constraint forbids overlapping active periods for a site (one active contract per site at a time). |
| **`contract` stores no `customer_id`** | The customer is reachable via `contract → contract_site → site → customer`. Storing it on `contract` too would be a transitive redundancy (update anomaly risk). Join through `site`. |
| **`meter_reading` is intentionally NOT normalized further** | It is a **fact** table: a narrow (meter, time, value) grain, partitioned monthly for the physical-design study. Facts are denormalized by design; normalizing them would defeat the analytical purpose. |
| **`NUMERIC`, never floating point**, for money and volume | Float rounding is unacceptable for prices and settlement. `consumption_mwh` and all `*_per_mwh` are `NUMERIC`. |

## Known limitations (honest gaps)

- **Subtype completeness is not enforced declaratively.** Disjointness is guaranteed, but nothing
  stops a `rate_plan` or `customer` row from having *no* subtype child. The loader always inserts a
  child; the production fix is a `DEFERRABLE INITIALLY DEFERRED` constraint trigger checking for
  exactly one child at commit.
- **One-active-contract-per-site exempts nothing by status.** The `contract_site` `EXCLUDE` works on
  date ranges only; cancelling a contract means closing its `contract_site` periods (set `end_date`)
  rather than relying on a status flag, because an `EXCLUDE` predicate can't read `contract.status`
  without denormalizing it onto the junction.
- **Partition window is fixed at 2021–2027** (monthly). Loads outside it fail loudly (by design);
  extend the range in a new migration when needed.
- **Bulk load runs in one transaction.** Fine at sample scale; for the full ~220M-row load on the
  VM, chunk the COPY into per-month commits to bound WAL growth.
