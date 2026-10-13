# Object-oriented / JSONB mapping: `contract`

The rubric asks us to take one business entity, show it as an object-oriented class, and map the
same entity to PostgreSQL JSONB, then query inside the JSON.

We use **`contract`** because it naturally contains other things: its rate plan (a fixed or
floating object) and the list of sites it covers. That gives the JSON a nested object and an
array, exactly what the rubric wants, and it sets up a clean "when would you keep it relational"
argument (referential integrity, the one-active-contract-per-site constraint, and the joins to
`meter_reading` for margin).

## Pieces

| File | What | Owner |
|---|---|---|
| `contract_class.md` | The `contract` entity as a class (UML or Python), with attributes, relationships, inheritance (rate-plan subtype) and composition (sites) | Noah |
| `populate_contract_document.sql` | Build one JSONB document per contract from the relational tables into `contract_document` | Noah |
| `read_inside_json.sql` | A query that reads inside the JSON (e.g. floating-plan contracts with a cap) | Noah |

## The JSONB table

The target table `contract_document(contract_id, doc jsonb, built_at)` is created by the dbmate
migration `db/migrations/<ts>_create_contract_document.sql` (schema changes go through dbmate, per
the repo rule). It has a GIN index on `doc` so the read query can look inside the JSON efficiently.

## Shape of one document

```json
{
  "contract_number": "C0000123",
  "status": "ACTIVE",
  "start_date": "2025-01-01",
  "rate_plan": { "type": "FLOATING", "adder_per_mwh": 12, "floor_per_mwh": 0, "cap_per_mwh": 200 },
  "sites": [
    { "site_id": 1, "city": "Calgary", "segment": "RES" },
    { "site_id": 2, "city": "Calgary", "segment": "SML_COMM" }
  ]
}
```

A nested object (`rate_plan`) and an array (`sites`) in one document. The relational tables stay
the authoritative copy; `contract_document` is a derived projection you rebuild from them.
