# SQL scripts

The implemented PostgreSQL schema and how the sample data is produced.

| File | What |
|---|---|
| `01_schema.sql` | The full schema DDL (tables, keys, constraints, indexes, the 60 monthly `meter_reading` partitions), exported from the live database with `pg_dump --schema-only` |
| `02_seed.md` | How the sample data is generated and loaded (the reproducible synthetic generator, scale, and row counts) |

The source of truth for the schema is the dbmate migrations in `db/migrations/` plus the
generated `db/schema.sql`. `01_schema.sql` here is a flattened export for the grader to read in one
place; regenerate it with:

```bash
docker compose exec -T postgres pg_dump -U chinook -d chinook --schema-only --no-owner --no-privileges \
  > Phase2_Implementation/SQL_Scripts/01_schema.sql
```
