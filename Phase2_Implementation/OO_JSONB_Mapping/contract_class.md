# `contract` as an object-oriented class

TODO (Noah): show the `contract` entity as a class. Either a UML class diagram (Mermaid
`classDiagram` works and keeps it in-repo) or a class in a language of your choice (e.g. a Python
dataclass / Pydantic model).

Must include, per the rubric:

- **Attributes:** contract_number, status, start_date, end_date (+ whatever you keep).
- **Relationships:** the rate plan it is on, and the sites it covers.
- **Inheritance:** `RatePlan` as a base with `FixedRatePlan` / `FloatingRatePlan` subclasses
  (mirrors the fixed/floating supertype-subtype in the schema).
- **Composition:** a `Contract` holds one `RatePlan` and a list of `Site` (or `ContractSite`
  period) objects.

Then, in the report, say briefly:

- The advantages of this representation (flexibility, reusability, API/JSON compatibility).
- When you would keep `contract` fully relational instead (referential integrity, the
  one-active-contract-per-site EXCLUDE constraint, and the aggregate joins to `meter_reading`).
