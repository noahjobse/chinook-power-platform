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

## 4. Normalization: functional dependencies + 1NF to 2NF to 3NF

The target for the operational store is **third normal form (3NF)**. Every table in the merged
schema reaches it, and every table also meets **Boyce-Codd normal form (BCNF)** for the dependencies
listed in 4.2. Two qualifications are explained in 4.6: the constant subtype tag columns, and the
postal-code dependency on `site`, which we chose not to assert.

### 4.1 Notation

- `X -> Y` means X functionally determines Y: two rows that agree on X must agree on Y.
- A **candidate key** is a minimal set of columns that determines every column. The primary key (PK)
  is the candidate key the schema declares. A **superkey** is any column set that contains a
  candidate key.
- A table is in **3NF** when no non-key column depends on part of a candidate key (2NF) or on another
  non-key column (no transitive dependency). It is in **BCNF** when the left-hand side of every
  non-trivial dependency is a superkey.
- Audit columns (`created_at`) depend only on the row's key and are included for completeness.

### 4.2 Functional dependencies per table

| Table | Candidate key(s) | Functional dependencies | Normal form |
|---|---|---|---|
| `customer` | {customer_id} | customer_id -> legal_name, billing_email, customer_type, created_at | BCNF |
| `residential_customer` | {customer_id} | customer_id -> date_of_birth, contact_phone, customer_type | BCNF (tag column, see 4.6) |
| `commercial_customer` | {customer_id}, {business_number} | customer_id -> business_number, industry_code, customer_type; business_number -> customer_id | BCNF (tag column, see 4.6) |
| `segment` | {segment_code} | segment_code -> description | BCNF |
| `site` | {site_id} | site_id -> customer_id, segment_code, street, city, province, postal_code, site_status, created_at | BCNF (postal code, see 4.6) |
| `meter` | {meter_id}, {meter_serial} | meter_id -> site_id, meter_serial, install_date, meter_status, created_at; meter_serial -> meter_id | BCNF |
| `rate_plan` | {rate_plan_id} | rate_plan_id -> plan_type, plan_name, effective_from, effective_to, created_at | BCNF |
| `fixed_rate_plan` | {rate_plan_id} | rate_plan_id -> price_per_mwh, plan_type | BCNF (tag column, see 4.6) |
| `floating_rate_plan` | {rate_plan_id} | rate_plan_id -> adder_per_mwh, floor_per_mwh, cap_per_mwh, plan_type | BCNF (tag column, see 4.6) |
| `contract` | {contract_id}, {contract_number} | contract_id -> contract_number, rate_plan_id, start_date, end_date, contract_status, created_at; contract_number -> contract_id | BCNF |
| `contract_site` | {site_id, start_date} | site_id, start_date -> contract_id, end_date, created_at (and so contract_id, site_id, start_date -> end_date, created_at) | BCNF |
| `meter_reading` | {meter_id, reading_ts} | meter_id, reading_ts -> consumption_mwh | BCNF |

Notes on the table:
- **Dependencies we checked and rejected.** `plan_name`, `legal_name` and `billing_email` are not
  unique, so they determine nothing. `contract_status` is not determined by `end_date`: a contract
  with an end date can be `EXPIRED` or `CANCELLED`. A `segment` is chosen per site, not per customer,
  so `customer_id -/-> segment_code`.
- **Second candidate keys.** `business_number`, `meter_serial` and `contract_number` are each
  declared `UNIQUE NOT NULL`, so each one is a candidate key. Because they are keys, the dependencies
  they start do not break BCNF.
- **`contract_site` has a smaller key than its primary key.** Business rule 1 (one active contract per
  site, enforced by the `contract_site_no_overlap` EXCLUDE constraint) means two coverage periods for
  the same site cannot start on the same day: both would contain that day, so they would overlap.
  Therefore `(site_id, start_date)` alone identifies a row and is the minimal candidate key. The
  declared PK `(contract_id, site_id, start_date)` is a superkey that contains it. This does not affect
  the normal form: every determinant is still a superkey, so the table is in BCNF.
- **`meter_reading`** has one non-key column that depends on the whole composite key, so it is in
  BCNF. Monthly partitioning is a physical-design choice and does not change the logical normal form.
- **No 4NF issues.** No table stores two independent multi-valued facts about the same key, so there
  are no multi-valued dependencies to remove.

### 4.3 Worked example: 1NF to 2NF to 3NF

To show the technique, we start from the "everything in one sheet" view that an operations team
might keep in a spreadsheet: one record per contract, listing every site the contract covers. The
sample values follow the data dictionary (section 5): commercial customer 1042 has two sites under
portfolio contract 1203, and site 1500 was previously under contract 1187. Pricing columns are left
out here; how they are split by plan type is covered in 4.5.

**Unnormalized (UNF).** Each contract record holds a repeating group of covered sites:

```
CONTRACT_SHEET( contract_id, contract_number, contract_status, rate_plan_id, plan_name, plan_type,
                { site_id, start_date, end_date, street, postal_code, segment_code,
                  segment_description, customer_id, legal_name, customer_type } )
```

**First normal form (1NF).** Remove the repeating group by giving each covered site its own row, so
every cell holds a single value. Address columns are shortened to `street` and `postal_code` to keep
the table readable.

| contract_id | contract_number | contract_status | rate_plan_id | plan_name | plan_type | site_id | start_date | end_date | street | postal_code | segment_code | segment_description | customer_id | legal_name | customer_type |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1203 | C0001203 | ACTIVE | 5 | Float +12 collared | FLOATING | 1500 | 2025-01-01 | NULL | 4821 Example St | T2E 4K7 | SML_COMM | Small commercial | 1042 | Customer 001042 | COMMERCIAL |
| 1203 | C0001203 | ACTIVE | 5 | Float +12 collared | FLOATING | 1501 | 2025-03-01 | NULL | 4825 Example St | T2E 4K7 | SML_COMM | Small commercial | 1042 | Customer 001042 | COMMERCIAL |
| 1187 | C0001187 | EXPIRED | 2 | Fixed 24-month | FIXED | 1500 | 2023-01-01 | 2025-01-01 | 4821 Example St | T2E 4K7 | SML_COMM | Small commercial | 1042 | Customer 001042 | COMMERCIAL |

A row now means "one site covered by one contract for one period". The key is
**(site_id, start_date)**: under business rule 1, a site has at most one coverage period starting on
any given day. Site 1500's two periods, `[2023-01-01, 2025-01-01)` and `[2025-01-01, open)`, touch but
do not overlap because the end date is exclusive.

Dependencies in the 1NF relation:

| # | Dependency | Kind (relative to the key) |
|---|---|---|
| FD1 | site_id, start_date -> contract_id, end_date | full dependency on the key |
| FD2 | site_id -> street, postal_code, segment_code, customer_id | **partial**: only part of the key |
| FD3 | contract_id -> contract_number, contract_status, rate_plan_id | **transitive**: through contract_id |
| FD4 | rate_plan_id -> plan_name, plan_type | **transitive**: through contract_id, then rate_plan_id |
| FD5 | segment_code -> segment_description | **transitive**: through site_id, then segment_code |
| FD6 | customer_id -> legal_name, customer_type | **transitive**: through site_id, then customer_id |

The anomalies this causes, using the sample rows:
- **Update:** renaming rate plan 5 means changing every row of every site on every contract priced by
  it. If one row is missed, the data contradicts itself.
- **Insert:** a new rate plan, segment, or customer cannot be recorded until some site is covered by a
  contract that uses it, because the key `(site_id, start_date)` would be missing.
- **Delete:** if row 3 is the only coverage period priced by rate plan 2, deleting it also deletes
  everything we know about that plan.

**Second normal form (2NF).** Remove the partial dependency FD2. The site columns move to their own
relation, together with everything that depends on them through FD5 and FD6:

```
SITE_2NF(     site_id, street, postal_code, segment_code, segment_description,
              customer_id, legal_name, customer_type )
COVERAGE_2NF( site_id, start_date, end_date, contract_id, contract_number, contract_status,
              rate_plan_id, plan_name, plan_type )
```

In both relations every non-key column now depends on the whole key, so both are in 2NF. They are
not yet in 3NF because the transitive dependencies remain.

**Third normal form (3NF).** Remove each transitive dependency by moving its dependent columns into
a relation keyed by the determining column:

| From | Dependency removed | New relation | Left behind |
|---|---|---|---|
| SITE_2NF | FD5 segment_code -> segment_description | SEGMENT(**segment_code**, description) | SITE keeps segment_code as an FK |
| SITE_2NF | FD6 customer_id -> legal_name, customer_type | CUSTOMER(**customer_id**, legal_name, customer_type) | SITE keeps customer_id as an FK |
| COVERAGE_2NF | FD3 contract_id -> contract_number, contract_status, rate_plan_id | CONTRACT(**contract_id**, contract_number, contract_status, rate_plan_id) | coverage keeps contract_id as an FK |
| CONTRACT | FD4 rate_plan_id -> plan_name, plan_type | RATE_PLAN(**rate_plan_id**, plan_name, plan_type) | CONTRACT keeps rate_plan_id as an FK |

The result, and the schema table each relation became:

| 3NF relation | Schema table |
|---|---|
| CUSTOMER(**customer_id**, legal_name, customer_type) | `customer` |
| SEGMENT(**segment_code**, description) | `segment` |
| SITE(**site_id**, street, postal_code, segment_code -> SEGMENT, customer_id -> CUSTOMER) | `site` |
| RATE_PLAN(**rate_plan_id**, plan_name, plan_type) | `rate_plan` |
| CONTRACT(**contract_id**, contract_number, contract_status, rate_plan_id -> RATE_PLAN) | `contract` |
| CONTRACT_SITE(**site_id, start_date**, end_date, contract_id -> CONTRACT) | `contract_site` |

Properties of the decomposition:
- **Every relation is in BCNF.** In each one, the only determinants are candidate keys (each of FD1
  to FD6 became the key dependency of its own relation).
- **Lossless.** Each split was made on a dependency whose left-hand side becomes the key of the new
  relation, so joining the pieces back on that column reproduces the original rows exactly, with no
  spurious rows (Heath's theorem).
- **Dependency-preserving.** Each of FD1 to FD6 sits entirely inside one relation, so each can be
  enforced by that relation's primary key alone.
- **Anomalies fixed.** A plan name is stored once, in `rate_plan`. A plan, segment or customer can
  exist before any contract uses it. Deleting a coverage period removes only that period.

If the schema's wider primary key `(contract_id, site_id, start_date)` is used as the 1NF key
instead, FD3 counts as a partial dependency, so the contract columns are removed at the 2NF step
rather than the 3NF step. The final relations are the same.

### 4.4 Mapping the contract-to-site many-to-many relationship

In the EER model, CONTRACT *covers* SITE is many-to-many: a portfolio contract covers many sites (the
master-contract assumption in section 6), and over time a site is covered by many contracts. The
relationship has attributes of its own: the coverage period.

A many-to-many relationship cannot be stored as a foreign key on either side:
- `contract.site_id` holds one site per contract, so portfolio contracts cannot be stored. This was
  the original 1:M design, which D14 replaced.
- `site.contract_id` holds one contract per site, so coverage history is lost, and the period would
  have nowhere to go.

The standard mapping, which the schema follows, is an **associative relation** `contract_site`:
1. It has an FK to each participant: `contract_id -> contract` (ON DELETE CASCADE, because a coverage
   period has no meaning without its contract) and `site_id -> site` (ON DELETE RESTRICT, so a site
   with coverage history cannot be deleted).
2. The relationship's attributes, `start_date` and `end_date`, live on the associative relation. They
   describe the pairing, not the contract or the site alone. A contract has a different period for
   each site it covers, so neither side could hold the period as a single value.
3. The primary key is both FKs plus `start_date`. The pair `(contract_id, site_id)` on its own is not
   unique, because a site can leave a contract and rejoin it in a later period.
4. Business rule 1 is a constraint *across rows*, which no key or FD can express. It is enforced by
   `EXCLUDE USING gist (site_id WITH =, daterange(start_date, COALESCE(end_date, 'infinity'), '[)') WITH &&)`:
   no two rows for the same site may have overlapping half-open periods. As 4.2 notes, this rule also
   makes `(site_id, start_date)` a candidate key.

### 4.5 Mapping the supertype/subtype hierarchies

The model has two specialization hierarchies, both **total and disjoint**:

| Supertype (discriminator) | Subtype | Subtype-only attributes |
|---|---|---|
| `customer` (customer_type) | `residential_customer` | date_of_birth, contact_phone |
| | `commercial_customer` | business_number (UNIQUE), industry_code |
| `rate_plan` (plan_type) | `fixed_rate_plan` | price_per_mwh |
| | `floating_rate_plan` | adder_per_mwh, floor_per_mwh, cap_per_mwh |

There are three standard ways to map a hierarchy to relations. We compared them as follows:

| Option | Result | Verdict |
|---|---|---|
| One table for the whole hierarchy, with a type column | Every subtype-only column is NULL for the other type (for example `price_per_mwh` is NULL for every floating plan), and "required for this type" rules need conditional CHECKs | Rejected (D3, D15) |
| One table per subtype, no supertype table | There is no single table for `contract.rate_plan_id` or `site.customer_id` to reference, and ids could repeat across the two subtype tables | Rejected |
| **Supertype table plus one table per subtype** (class-table inheritance) | Shared attributes are stored once in the supertype; each subtype table holds only its own attributes, all meaningful for every row | **Chosen** |

How the chosen mapping works:
1. **Shared primary key.** Each subtype row has the same key as its supertype row (`customer_id`,
   `rate_plan_id`), which is both its PK and its FK to the supertype. This makes the supertype-subtype
   relationship one-to-one.
2. **Disjointness is structural.** The supertype declares `UNIQUE (id, type)`. Each subtype table
   repeats the type column, pins it with a CHECK (for example `plan_type = 'FIXED'`), and references
   the supertype on the composite `(id, type)`. A fixed-plan row therefore cannot attach to a floating
   parent, and no trigger is needed.
3. **Totality is not enforced declaratively.** Nothing in the database stops a supertype row from
   having no subtype row. The loader always inserts one; the production fix is a deferred constraint
   trigger. This is an accepted gap (D11).
4. **Normal form.** Each subtype table's columns depend only on its key, so each is in BCNF (apart
   from the tag column, see 4.6).

### 4.6 Qualifications and rules outside the dependencies

- **Subtype tag columns.** In each subtype table the type column (`customer_type` or `plan_type`)
  has the same value in every row, so strictly the dependency `{} -> plan_type` holds, and the empty
  set is not a superkey. We accept this deliberately. The column stores no new fact, and its CHECK
  constraint fixes its value, so it cannot cause an update anomaly. It exists only so that the
  composite FK in 4.5 can enforce disjointness.
- **Postal code on `site`.** In the real world a Canadian postal code determines its province (and
  usually its city). If we asserted `postal_code -> city, province`, `site` would have a transitive
  dependency, and 3NF would split out `POSTAL_AREA(postal_code, city, province)`. We do not assert
  it. The service address is stored exactly as supplied for that service point, Chinook Power does
  not maintain postal reference data, and every site is in Alberta (`province` defaults to `AB`), so
  the redundancy is negligible. With the dependencies we do assert, `site` is in BCNF.
- **The customer behind a contract.** The schema does not store `contract -> customer`; the customer
  is found through `contract -> contract_site -> site -> customer` (D7). The model assumes one
  customer per master contract, but no key or constraint checks that all sites under one contract
  belong to the same customer. Like the rules in 5.13, this has to be enforced by the loader and the
  application.
- **Rules that are not dependencies.** Date consistency across tables (for example, a coverage period
  falling inside its contract's dates) and the link between `contract_status` and `end_date` are not
  functional dependencies, so normalization does not address them. They are listed in 5.13.

## 5. Data dictionary

This dictionary covers the 12 tables of the Phase 1 operational schema, as generated in
[`../db/schema.sql`](../db/schema.sql). Tables are listed parent-first, so every foreign key points
to a table that appears earlier. Two other kinds of table are left out: `schema_migrations`, which
the dbmate migration tool uses for its own bookkeeping, and the 72 monthly partitions of
`meter_reading`, which share their parent table's columns.

How to read the columns:
- **Key:** PK is the primary key; FK is a foreign key, followed by the column it references.
- **Validation:** only rules the database enforces (NOT NULL, UNIQUE, CHECK, FK, EXCLUDE). Rules
  that are a convention only are listed in 5.13.
- **Sample / default:** an illustrative value in the format the synthetic generator produces. The
  samples link up across tables and follow one commercial customer (1042) from account to meter
  reading. When a column has a database default, the default is given as well.
- **Identity columns** are `GENERATED BY DEFAULT AS IDENTITY`: the database assigns the next number
  when no value is given, and a loader can still supply its own id.

### 5.1 `segment`

One row is one customer segment, the load-profile class a site belongs to. The table is seeded
with two rows: `RES` (Residential) and `SML_COMM` (Small commercial).

| Attribute | Description | Type / format | Key | Validation | Sample / default |
|---|---|---|---|---|---|
| segment_code | Short code for the segment | text, uppercase | PK | NOT NULL, UNIQUE; CHECK: must equal `upper(segment_code)` | SML_COMM |
| description | Readable name of the segment | text | none | NOT NULL | Small commercial |

### 5.2 `customer` (supertype)

One row is one customer account, either residential or commercial. Every customer also has exactly
one row in `residential_customer` or `commercial_customer`, matching its `customer_type`.

| Attribute | Description | Type / format | Key | Validation | Sample / default |
|---|---|---|---|---|---|
| customer_id | Unique id for the customer | bigint, identity | PK | NOT NULL, UNIQUE | 1042 |
| legal_name | Legal name: the person's full name for a residential customer, the registered business name for a commercial one | text | none | NOT NULL | Customer 001042 |
| billing_email | Email address that bills are sent to | text | none | optional (NULL allowed) | billing+1042@example.test |
| created_at | When the row was inserted | timestamptz | none | NOT NULL | Default: `now()` |
| customer_type | Subtype discriminator: which subtype table holds the rest of this customer's details | text | part of UNIQUE (customer_id, customer_type) | NOT NULL; CHECK: `RESIDENTIAL` or `COMMERCIAL` | COMMERCIAL; Default: RESIDENTIAL |

Table-level rule: UNIQUE (customer_id, customer_type) is the target of the subtype tables' composite
foreign keys. That composite key is what keeps the subtypes disjoint.

### 5.3 `residential_customer` (subtype of `customer`)

One row holds the extra details of one residential (individual) customer.

| Attribute | Description | Type / format | Key | Validation | Sample / default |
|---|---|---|---|---|---|
| customer_id | The customer this row extends | bigint | PK; FK (with customer_type) to `customer` (customer_id, customer_type), ON DELETE CASCADE | NOT NULL, UNIQUE | 7 |
| customer_type | Fixed subtype tag; it lets the composite FK match only residential parents | text | part of FK | NOT NULL; CHECK: must be `RESIDENTIAL` | Default: RESIDENTIAL |
| date_of_birth | The customer's date of birth | date (YYYY-MM-DD) | none | optional | 1978-04-12 |
| contact_phone | Contact phone number, 10 digits with no separators | text | none | optional | 4035551234 |

### 5.4 `commercial_customer` (subtype of `customer`)

One row holds the extra details of one commercial (business) customer.

| Attribute | Description | Type / format | Key | Validation | Sample / default |
|---|---|---|---|---|---|
| customer_id | The customer this row extends | bigint | PK; FK (with customer_type) to `customer` (customer_id, customer_type), ON DELETE CASCADE | NOT NULL, UNIQUE | 1042 |
| customer_type | Fixed subtype tag; it lets the composite FK match only commercial parents | text | part of FK | NOT NULL; CHECK: must be `COMMERCIAL` | Default: COMMERCIAL |
| business_number | Canada Revenue Agency business number with its GST/HST program account: 9 digits, then `RT`, then 4 digits | text | candidate key (UNIQUE) | NOT NULL, UNIQUE | 123456789RT0001 |
| industry_code | NAICS industry code of the business (6 digits) | text | none | optional | 445110 (supermarkets and grocery stores) |

### 5.5 `site`

One row is one physical premise (service point) that receives electricity.

| Attribute | Description | Type / format | Key | Validation | Sample / default |
|---|---|---|---|---|---|
| site_id | Unique id for the site | bigint, identity | PK | NOT NULL, UNIQUE | 1500 |
| customer_id | The customer who owns or occupies the site | bigint | FK to `customer` (customer_id) | NOT NULL; must exist in `customer` | 1042 |
| segment_code | Load-profile segment of the site | text | FK to `segment` (segment_code) | NOT NULL; must exist in `segment` | SML_COMM |
| street | Street address | text | none | NOT NULL | 4821 Example St |
| city | City | text | none | NOT NULL | Calgary |
| province | Province, as a two-letter code | text | none | NOT NULL | Default: AB |
| postal_code | Canadian postal code, in the form A9A 9A9 | text | none | NOT NULL | T2E 4K7 |
| site_status | Whether the site is currently served | text | none | NOT NULL; CHECK: `ACTIVE` or `INACTIVE` | Default: ACTIVE |
| created_at | When the row was inserted | timestamptz | none | NOT NULL | Default: `now()` |

### 5.6 `meter`

One row is one metering device installed at a site.

| Attribute | Description | Type / format | Key | Validation | Sample / default |
|---|---|---|---|---|---|
| meter_id | Unique id for the meter | bigint, identity | PK | NOT NULL, UNIQUE | 1500 |
| site_id | The site where the meter is installed | bigint | FK to `site` (site_id) | NOT NULL; must exist in `site` | 1500 |
| meter_serial | Manufacturer's serial number, in the form `MTR-` followed by 8 digits | text | candidate key (UNIQUE) | NOT NULL, UNIQUE | MTR-00001500 |
| install_date | Date the meter was installed | date | none | NOT NULL | 2025-01-01 |
| meter_status | Whether the meter is still in service | text | none | NOT NULL; CHECK: `ACTIVE` or `REMOVED` | Default: ACTIVE |
| created_at | When the row was inserted | timestamptz | none | NOT NULL | Default: `now()` |

### 5.7 `rate_plan` (supertype)

One row is one retail pricing plan that contracts can be signed under, either fixed or floating.
Every plan also has exactly one row in `fixed_rate_plan` or `floating_rate_plan`, matching its
`plan_type`.

| Attribute | Description | Type / format | Key | Validation | Sample / default |
|---|---|---|---|---|---|
| rate_plan_id | Unique id for the rate plan | bigint, identity | PK | NOT NULL, UNIQUE | 5 |
| plan_type | Subtype discriminator: which subtype table holds the pricing terms | text | part of UNIQUE (rate_plan_id, plan_type) | NOT NULL; CHECK: `FIXED` or `FLOATING` | FLOATING |
| plan_name | Marketing name of the plan | text | none | NOT NULL | Float +12 collared |
| effective_from | First day the plan can be sold | date | none | NOT NULL | 2025-01-01 |
| effective_to | Last day the plan can be sold; NULL means it is still offered | date | none | optional; CHECK: NULL, or on or after `effective_from` | NULL |
| created_at | When the row was inserted | timestamptz | none | NOT NULL | Default: `now()` |

Table-level rule: UNIQUE (rate_plan_id, plan_type) is the target of the subtype tables' composite
foreign keys, the same pattern as `customer`.

### 5.8 `fixed_rate_plan` (subtype of `rate_plan`)

One row holds the locked price of one fixed-rate plan.

| Attribute | Description | Type / format | Key | Validation | Sample / default |
|---|---|---|---|---|---|
| rate_plan_id | The rate plan this row extends | bigint | PK; FK (with plan_type) to `rate_plan` (rate_plan_id, plan_type), ON DELETE CASCADE | NOT NULL, UNIQUE | 2 |
| plan_type | Fixed subtype tag; it lets the composite FK match only fixed plans | text | part of FK | NOT NULL; CHECK: must be `FIXED` | Default: FIXED |
| price_per_mwh | Locked energy price, in CAD per MWh | numeric(10,2) | none | NOT NULL; CHECK: >= 0 | 52.00 |

### 5.9 `floating_rate_plan` (subtype of `rate_plan`)

One row holds the pricing terms of one floating-rate plan. The customer pays the AESO hourly pool
price plus an adder, optionally clamped between a floor and a cap (a "collar").

| Attribute | Description | Type / format | Key | Validation | Sample / default |
|---|---|---|---|---|---|
| rate_plan_id | The rate plan this row extends | bigint | PK; FK (with plan_type) to `rate_plan` (rate_plan_id, plan_type), ON DELETE CASCADE | NOT NULL, UNIQUE | 5 |
| plan_type | Floating subtype tag; it lets the composite FK match only floating plans | text | part of FK | NOT NULL; CHECK: must be `FLOATING` | Default: FLOATING |
| adder_per_mwh | Margin added to the pool price, in CAD per MWh | numeric(10,2) | none | NOT NULL; CHECK: >= 0 | 12.00 |
| floor_per_mwh | Lowest price the customer pays, in CAD per MWh; NULL means no floor | numeric(10,2) | none | optional; CHECK: >= 0 | 0.00 |
| cap_per_mwh | Highest price the customer pays, in CAD per MWh; NULL means no cap | numeric(10,2) | none | optional; CHECK: >= 0, and >= `floor_per_mwh` when both are set | 200.00 |

### 5.10 `contract`

One row is one supply agreement, signed under one rate plan. It can cover one site or many (see
`contract_site`). It stores no `customer_id`: the customer is reached through `contract_site`, then
`site`.

| Attribute | Description | Type / format | Key | Validation | Sample / default |
|---|---|---|---|---|---|
| contract_id | Unique id for the contract | bigint, identity | PK | NOT NULL, UNIQUE | 1203 |
| contract_number | Business-facing contract number: `C` followed by 7 digits | text | candidate key (UNIQUE) | NOT NULL, UNIQUE | C0001203 |
| rate_plan_id | The rate plan the contract is priced under | bigint | FK to `rate_plan` (rate_plan_id) | NOT NULL; must exist in `rate_plan` | 5 |
| start_date | Date the agreement takes effect | date | none | NOT NULL | 2025-01-01 |
| end_date | Date the agreement ends; NULL means open-ended (evergreen) | date | none | optional; CHECK: NULL, or on or after `start_date` | NULL |
| contract_status | Lifecycle state of the agreement | text | none | NOT NULL; CHECK: `ACTIVE`, `EXPIRED` or `CANCELLED` | Default: ACTIVE |
| created_at | When the row was inserted | timestamptz | none | NOT NULL | Default: `now()` |

### 5.11 `contract_site` (associative entity)

One row is one period during which one site is supplied under one contract. This table resolves
the many-to-many relationship between `contract` and `site`.

| Attribute | Description | Type / format | Key | Validation | Sample / default |
|---|---|---|---|---|---|
| contract_id | The contract covering the site | bigint | PK (part 1 of 3); FK to `contract` (contract_id), ON DELETE CASCADE | NOT NULL; must exist in `contract` | 1203 |
| site_id | The site being supplied | bigint | PK (part 2 of 3); FK to `site` (site_id), ON DELETE RESTRICT | NOT NULL; must exist in `site` | 1500 |
| start_date | First day the site is covered (inclusive) | date | PK (part 3 of 3) | NOT NULL | 2025-01-01 |
| end_date | First day the site is no longer covered (exclusive); NULL means open-ended | date | none | optional; CHECK: NULL, or strictly after `start_date` | NULL |
| created_at | When the row was inserted | timestamptz | none | NOT NULL | Default: `now()` |

Table-level rules:
- PRIMARY KEY (contract_id, site_id, start_date): `start_date` is part of the key so that a site
  can leave a contract and rejoin it in a later period.
- EXCLUDE constraint `contract_site_no_overlap` (business rule 1): two rows for the same `site_id`
  cannot have overlapping `[start_date, end_date)` periods, with an open end treated as infinity.
  This means a site is under at most one contract on any given day.
- Deleting a contract deletes its site links (CASCADE). A site that still has contract history
  cannot be deleted (RESTRICT).

### 5.12 `meter_reading` (interval fact, partitioned)

One row is one meter's metered consumption for one hour.

| Attribute | Description | Type / format | Key | Validation | Sample / default |
|---|---|---|---|---|---|
| meter_id | The meter that recorded the usage | bigint | PK (part 1 of 2); FK to `meter` (meter_id) | NOT NULL; must exist in `meter` | 1500 |
| reading_ts | Start of the hourly interval, stored in UTC | timestamptz, on the hour | PK (part 2 of 2); partition key | NOT NULL; must fall from 2021-01-01 (inclusive) to 2027-01-01 (exclusive), because no partition exists outside that window | 2026-01-15 18:00:00+00 |
| consumption_mwh | Energy used during the hour, in MWh | numeric(12,6) | none | NOT NULL; CHECK: >= 0 | 0.024317 |

Table-level rules:
- PRIMARY KEY (meter_id, reading_ts) (business rule 2): at most one reading per meter per hour.
- Partitioned by month on `reading_ts`, as 72 child tables named `meter_reading_YYYY_MM`. A BRIN
  index on `reading_ts` serves time-range scans.

### 5.13 Rules the database does not enforce

The rules below are conventions that the synthetic generator follows. The database does not check
them, so loaders and the application must enforce them. They are listed here so nobody assumes
otherwise.

- **Subtype completeness:** nothing stops a `customer` or `rate_plan` row from having no subtype
  row. This is an accepted gap, recorded as decision D11.
- **Formats:** the database does not check the format of `postal_code`, `province`, `billing_email`,
  `contact_phone`, `business_number`, `industry_code`, `meter_serial` or `contract_number`.
- **Hour alignment:** nothing requires `reading_ts` to fall exactly on the hour.
- **Date consistency across tables:** nothing requires a `contract_site` period to fall inside its
  contract's `start_date` to `end_date` range, or a contract's dates to fall inside its rate plan's
  `effective_from` to `effective_to` range.
- **Status versus dates:** nothing ties `contract_status` to `end_date` (for example, an `EXPIRED`
  contract can still have an open end date).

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

AI (Claude Code) was used throughout this phase as a collaborator. I made every design decision and reviewed every line before it was committed. The core work, the two schema migrations, we wrote together: I directed the design and wrote parts of the SQL, and Claude Code completed and refined it. Claude Code alone produced the derivative and supporting work: the synthetic-data generator, the test suite, the documentation and its formatting, and the Git, PR and CI administration.

Report Sections 4 and 5 were written by Altesse and Melody; each adds their own AI-use line below.

- Altesse: did not provide an AI-use note for Section 4 by submission.
- Melody: I wrote the data dictionary (Section 5) myself. Claude Code helped with formatting and
  wording, and checked the entries against `db/schema.sql`. Claude Code also drafted my row in
  Section 9 from my Section 5 work, and I reviewed it.

## 9. Team contributions

| Member | Role | Responsibilities | Specific contributions this phase |
|---|---|---|---|
| Noah Jobse | Modelling + schema lead | Operational model, migrations, repo + CI | Designed the operational EER model including the contract-to-site M:N (`contract_site`) and the customer + rate-plan subtype hierarchies; wrote and ran the dbmate migrations; set up the repo, CI, and test suite; authored the ERD, decision log, and normalization rationale. |
| Melody Shih | Data dictionary lead | Data dictionary | Defined every attribute of the 12 operational tables (description, type and format, key, database-enforced validation, and a sample or default value), listed parent-first so each foreign key points to a table already defined; documented the table-level rules, including the subtype composite foreign keys, the `contract_site` no-overlap `EXCLUDE` constraint (business rule 1), the `meter_reading` one-reading-per-hour key (business rule 2), and on-delete behaviour; chose sample values that link across tables (customer 1042 to site 1500 to meter 1500 to contract 1203) and match the synthetic generator's formats; listed the rules the database does not enforce (formats, subtype completeness per D11, hour alignment, cross-table date consistency, status versus dates). |
| Altesse Imena | Normalization lead | Normalization write-up | Stated the functional dependencies and candidate keys for all 12 tables, including the `(site_id, start_date)` key implied by business rule 1; wrote the UNF to 1NF to 2NF to 3NF walk on a flattened contract sheet and checked it is lossless and dependency-preserving; documented how the contract/site M:N and the two subtype hierarchies map to tables; recorded the accepted exceptions (subtype tag columns, postal code, contract-to-customer rule). |
