# Part B — JSONB: results and findings

_Owner: Melody._ Every number here comes from
[`04_jsonb_queries_output.txt`](04_jsonb_queries_output.txt), produced by
[`../SQL_Scripts/04_jsonb_queries.sql`](../SQL_Scripts/04_jsonb_queries.sql). Timings vary slightly
between runs. Run on PostgreSQL 18.4 with the same 2,500 tickets (seed 42) as Part C. The output
file's header explains how the local run stood in for the pgvector column.

## What is in `ticket.details`

| Check | Result |
|---|---|
| Rows | 2,500; every document has the same four top-level keys: `channel`, `theme`, `tags`, `interactions` |
| `channel` | phone 646 · web 629 · email 614 · app 611 |
| `tags` (open set, 0–2 per ticket) | none 872 · one 827 · two 801. urgent 506 · vip 501 · callback 483 · escalated 479 · repeat 460 |
| `interactions` (nested array of objects) | 1 to 4 per ticket (630 / 595 / 614 / 661), 6,306 in total; each is `{seq, by, channel, at}` |
| Document size | 171–308 bytes, mean 248 |

**Why these are JSONB and not columns.** `interactions` is an unbounded list of sub-objects that we
read with its ticket, and `tags` is an open set that grows without a schema change. As columns they
would need two child tables and two joins on every read. The fields we filter, join or constrain
strictly (type, status, customer, money) stay relational.

## The statements

| # | Requirement | Request it answers | Result |
|---|---|---|---|
| 1 | CHECK that validates the JSON | `ticket_details_valid`: object; `channel` is one of four values; `tags` is an array; `interactions` is a non-empty array; every interaction has a numeric `seq` and `by` = customer or agent | All 2,500 rows pass. Setting an interaction's `by` to `"robot"` is rejected with `violates check constraint "ticket_details_valid"` |
| 2 | Containment `@>` | "Urgent tickets that were phoned in, highest priority first" | 125 tickets. Top of the list: six URGENT storm outages (via the Part A `ticket_triage` view's polymorphic priority) |
| 3 | JSON path `@?` + `jsonb_path_query` | "Which escalated tickets has an agent already phoned, and when?" | `@?` keeps tickets with an agent phone interaction; `jsonb_path_query` returns each such call as a row (ticket 31 has two) |
| 4 | Array → rows, joined to a relational table | "Which customers chase us the most?" | `jsonb_array_elements` over `interactions`, joined to `customer`. Customers 149 and 486 lead with 19 customer-side contacts each |
| 5 | `jsonb_set` on a nested value | "Mark the latest contact on the oldest open urgent ticket answered" | Ticket 45: path `{interactions,-1,answered}` adds `"answered": true` to the last interaction only. Run in a transaction and rolled back so the data Parts C and D use is unchanged |

## EXPLAIN on the containment query: did the planner use the GIN index?

Query: `SELECT ticket_id FROM ticket WHERE details @> '{"channel":"phone","tags":["urgent"]}'`
(125 of 2,500 rows match, 5%).

| Run | Plan | Estimated cost | Rows fetched → kept | Execution time |
|---|---|---|---|---|
| 6a. Planner's choice | **Bitmap Index Scan on `idx_ticket_details_gin`** → Bitmap Heap Scan | 289 | 311 → 125 (186 removed on recheck) | 0.53 ms |
| 6b. Index scans turned off | Seq Scan, filter on every row | 360 | 2,500 → 125 | 1.60 ms |
| 6c. `jsonb_path_ops` GIN instead | Bitmap Index Scan on the path_ops index | 267 | 125 → 125 (0 removed) | 0.27 ms |

**Yes, the planner used the GIN index, because it was cheaper.**
- `@>` is one of the operators the default `jsonb_ops` GIN class supports, so the index could be used.
- The filter is selective (5%), so reading a bitmap of matching pages (estimated cost 289) beats
  reading all 329 pages and testing every row (360).
- The planner's row estimate was accurate: 126 estimated against 125 actual.

**Why 186 rows were rechecked and thrown away.**
- `jsonb_ops` indexes every key and every value separately, not where they sit in the document.
- The value `"phone"` also appears inside the `interactions` array, as an interaction's `channel`.
  So the index returns tickets that were phoned *by an agent later*, not only tickets that *came in*
  by phone, and the heap recheck removes them.
- `jsonb_path_ops` (6c) hashes each value together with its path, so it returned exactly the 125
  matches. It is also smaller (320 kB against 512 kB) and about twice as fast here.
- The trade-off: `jsonb_path_ops` supports only `@>` and the jsonpath operators (`@?`, `@@`), not the
  key-existence operators (`?`, `?|`, `?&`). We kept the default class because it covers every
  operator. For a containment-heavy workload, `jsonb_path_ops` is the better index.

**The choice depends on table size.**
- In an earlier run, the embedding column was empty and the table was about half its real size
  (1.5 MB). The planner chose a **sequential scan** for the same query, because there were fewer
  pages to read.
- So "the index exists" doesn't mean "the index is used". At 2,500 rows the planner is close to the
  tipping point, and the 384-dimension embedding stored in every row is what tips it toward the index.

**Index size depends on how the data was loaded.**
- Part C reports a 2,208 kB JSONB GIN index and a 4,592 kB heap. Here they are 512 kB and 2,632 kB,
  measured after `VACUUM FULL`.
- Our explanation, not measured: filling `embedding` with an `UPDATE` writes a new version of every
  row. Because `embedding` has an index (HNSW), PostgreSQL can't use its in-place update shortcut
  (a "HOT" update), so the GIN index also gets an entry for each new row version.
- Fix: load the vectors in the same step as the rows, or run `VACUUM FULL` / `REINDEX` after
  `03_load_embeddings.sql`.

## When JSONB is the wrong choice

- **Fields you filter, join or total on all the time** (customer, amount, status). Columns get
  accurate statistics, foreign keys, `NUMERIC` types and B-tree indexes. A JSON string has none of
  those, and `details->>'x'` comparisons can't use the GIN index.
- **Values that must stay consistent with other tables.** Nothing in JSONB can be a foreign key, so
  a customer id inside `details` could point at nothing.
- **Fields every row has, with a fixed shape.** They are just columns with extra parsing and a
  per-row copy of every key name.
- **Data that is updated piece by piece and often.** `jsonb_set` rewrites the whole document and
  the whole row, so a busy interaction log would be better as its own table.
