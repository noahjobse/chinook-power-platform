# Project Phase 1: Database Modelling, Technical Report

**Course:** DBAD 4000 Advanced Database (Fall 2026)
**Team:** Group 5, Noah Jobse, Melody Shih, Altesse Imena
**Project:** Chinook Power Data Platform
**Repository:** https://github.com/noahjobse/chinook-power
**Date:** _[submission date]_

> How this doc works: we author in markdown here; Noah exports it to .docx for the Brightspace
> submission. Sections tagged **(fill: Name)** are owned by one person. Everything derives from the
> merged schema (`db/schema.sql`) and the ERD (`docs/erd.md`), so no new schema work is needed to
> write a section. If anything in the model looks off, say so before writing around it.

---

## 1. Overview

Chinook Power Ltd. is a hypothetical mid-sized competitive electricity retailer in Calgary, Alberta
(about 40 staff, roughly 25,000 residential and small-commercial sites). It buys energy from the
AESO pool at the hourly price and resells it under fixed-rate and floating-rate retail contracts.
Phase 1 models the **operational store** (a normalized PostgreSQL schema): the master data and
metered consumption needed to attribute margin to the hour, site, and contract. The AESO market
feeds and the BigQuery warehouse are out of scope for Phase 1 and arrive in later phases.

## 2. EER diagram

The enhanced ER diagram lives in [`erd.md`](erd.md) (Mermaid, crow's-foot notation). It includes
two supertype/subtype hierarchies (`customer` and `rate_plan`), a many-to-many relationship via the
`contract_site` associative entity, and the partitioned `meter_reading` fact table.

_[For the PDF: paste a screenshot or export of the rendered diagram here, large enough to read.]_

## 3. Relational schema

The full schema is generated at [`../db/schema.sql`](../db/schema.sql) (PostgreSQL 18, built from the
dbmate migrations in `db/migrations/`). Entities: `customer` (with `residential_customer` /
`commercial_customer`), `segment`, `site`, `meter`, `rate_plan` (with `fixed_rate_plan` /
`floating_rate_plan`), `contract`, `contract_site`, `meter_reading`.

Referential-integrity choices worth calling out:
- `contract_site.contract_id` references `contract` ON DELETE CASCADE; `contract_site.site_id`
  references `site` ON DELETE RESTRICT.
- Each subtype child table foreign-keys to its parent on the composite `(id, type)` pair
  (ON DELETE CASCADE), which makes disjointness structural (a child cannot attach to a parent of the
  wrong type).
- `contract` stores no `customer_id`; the customer is reached via
  `contract -> contract_site -> site -> customer`, avoiding a transitive dependency.

## 4. Normalization: functional dependencies + 1NF to 2NF to 3NF  (fill: Altesse)

> What this section needs (from the brief):
> - **Functional dependencies for each table** (e.g. `contract_site`: (contract_id, site_id, start_date) -> end_date).
> - **The 1NF -> 2NF -> 3NF steps** for any table where normalization changed the design; a clean way
>   to show the technique is one deliberately-flattened "everything in one table" example decomposed
>   step by step.
> - **Mapping notes for the relationships that are not one-to-one:** how the contract/site M:N became
>   the `contract_site` table, and how each supertype/subtype hierarchy became tables.
> - State that 3NF is the target and note where a table is already BCNF.
>
> Source material: [`normalization-rationale.md`](normalization-rationale.md) has the design
> rationale; [`../db/schema.sql`](../db/schema.sql) has every column and constraint.

_Altesse: write this section here._

## 5. Data dictionary  (fill: Melody)

> What this section needs (from the brief): one sentence per table saying what one row represents,
> then one row per attribute with: **description** (business meaning), **data type / format**
> (PostgreSQL type, e.g. `numeric(10,2)`, `timestamptz`, with any format rule), **key** (PK, FK and
> what it references, or none), **validation rules** (NOT NULL, UNIQUE, CHECK, allowed values), and a
> **sample or default value**. Every type and constraint is already in
> [`../db/schema.sql`](../db/schema.sql).
>
> Format (repeat per table):
>
> **`customer`** — one row is one customer account.
>
> | Attribute | Description | Type / format | Key | Validation | Sample / default |
> |---|---|---|---|---|---|
> | customer_id | Unique id for the customer | bigint, generated identity | PK | NOT NULL, UNIQUE | 1042 |
> | customer_type | Residential or commercial | text | | one of RESIDENTIAL, COMMERCIAL | Default: RESIDENTIAL |
> | legal_name | Customer or business name | text | | NOT NULL | Acme Ltd. |
> | billing_email | Billing contact email | text | | | ap@acme.test |

_Melody: write this section here (the row above is a starter example, keep going for every table)._

## 6. Design decisions, assumptions, and tools

Major decisions (full log in [`decisions.md`](decisions.md)):
- **Two supertype/subtype hierarchies** (`rate_plan` fixed/floating, `customer` residential/commercial),
  class-table inheritance, disjointness via a composite `(id, type)` FK (D3, D15).
- **Contract and site are many-to-many** via `contract_site`, with an `EXCLUDE` constraint enforcing
  one active contract per site over half-open date ranges (D14).
- **`meter_reading` is a partitioned fact table** (monthly), deliberately denormalized (D2).
- **NUMERIC, never floating point**, for all money and volume columns (D6).

Assumptions:
- Multi-site / portfolio customers sign one master contract covering many sites, which is why the
  contract/site relationship is many-to-many.
- Commercial customers carry a business number and a NAICS industry code; residential customers carry
  a date of birth and a contact phone.

Tools: PostgreSQL 18, dbmate (migrations), Mermaid (ERD), Python with psycopg (synthetic data),
pytest (tests), GitHub Actions (CI).

## 7. Addressing the proposal-approval conditions

The proposal was conditionally approved (8/10); the condition was to justify the stack against the
course stack. This was addressed per decision **D13**: ClickHouse and Kafka were dropped (the live
layer moved into PostgreSQL and ingestion became a scheduled PySpark micro-batch), BigQuery was kept
as the managed columnar warehouse, and PostgreSQL is kept local via Docker so the full-scale
performance benchmark can run with real physical control. See [`decisions.md`](decisions.md) D13.

## 8. AI use (SAIT policies AC.3.4.3 and AD.2.15.3)

_Noah: finalize this; current draft:_

AI tools (Claude Code) were used this phase. I made every design decision myself (the entity set,
the relationships and cardinalities, the contract-to-site many-to-many, the residential/commercial
and fixed/floating subtype hierarchies, the key choices, and the one-active-contract-per-site rule).
From those decisions, Claude Code generated the migration SQL, the synthetic-generator changes, the
test suite, and draft documentation (the ERD, the decision-log entries, and the normalization
rationale). I reviewed every line before committing.

_Melody and Altesse: add a sentence here on any AI use in your own sections._

## 9. Team contributions

| Member | Role | Responsibilities | Specific contributions this phase |
|---|---|---|---|
| Noah Jobse | Modelling + schema lead | Operational model, migrations, repo + CI | Designed the operational EER model including the contract-to-site M:N (`contract_site`) and the customer + rate-plan subtype hierarchies; wrote and ran the dbmate migrations; set up the repo, CI, and test suite; authored the ERD, decision log, and normalization rationale. |
| Melody Shih | _[role]_ | Data dictionary | _[Melody: your specific contributions]_ |
| Altesse Imena | _[role]_ | Normalization write-up | _[Altesse: your specific contributions]_ |
