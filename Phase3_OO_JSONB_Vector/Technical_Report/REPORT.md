# Chinook Power, Phase 3 Technical Report: Object-Oriented, JSONB and Vector Data

DBAD 4000 · Group 5: Noah Jobse, Altesse Imena, Melody Shih · November 2026

Phase 3 adds **customer support tickets** (billing, outage and meter problems) to the Phase 2
database. Tickets have a natural is-a hierarchy, per-ticket attributes that don't fit fixed columns,
and free text that people search by meaning. The design plan is in `Design_Plan/design_plan.md`.
Every number below comes from a file in `Query_Results/`.

## 1. Environment

| Item | Value |
|---|---|
| Database | PostgreSQL 18.7 + pgvector 0.8.7 (Docker `pgvector/pgvector:0.8.7-pg18`, local). Parts A, B and D were also recorded on a local PostgreSQL 18.4 without pgvector: a same-sized 384-number `real[]` stood in for the embedding, and Part D's cosine distance was computed exactly in SQL (it reproduces Part C's published distances). Each output file's header says how it was produced |
| Client tools | `psql` 18; Python with `psycopg` 3.2 |
| Embedding model | `sentence-transformers/all-MiniLM-L6-v2` (sentence-transformers 3.3.1), **384 dimensions**, L2-normalized, run locally on a laptop CPU. Free and open |
| Distance / index | Cosine (`<=>`), HNSW `vector_cosine_ops` (m = 16, ef_construction = 64) |
| Data | Phase 2 seed (700 sites with their customers and meters) + 2,500 generated tickets (seed 42) |

**What changes in Phase 2.**
- No existing table changes. One new table, `ticket`, links by `BIGINT` keys: `customer_id` →
  `customer` (every ticket), `affected_site_id` → `site` (outages), `meter_id` → `meter` (meter tickets).
- **Text quality (`body`):** 0 empty; 57–229 characters; 2,012 distinct of 2,500. Duplicates were kept
  as realistic. The longest body is 58 tokens, under the model's 256-token limit, so 0 rows are cut off.
- **Where data goes:** keys, type, status, timestamps and subtype fields stay relational. Channel,
  tags and the interaction log go to JSONB. `body` is embedded.

## 2. Design summary and diagrams

- **Single-table inheritance.** One `ticket` table holds the abstract `Ticket` and its subclasses
  `BillingTicket`, `OutageTicket` and `MeterTicket`. A `ticket_type` column records the type, the
  subtype columns can be empty, and six CHECKs make each type own exactly its own fields.
- **Why the other two mappings were rejected.**
  - The subtypes share almost everything (body, embedding, details, status) and differ in two
    fields each.
  - Class-table inheritance would add a join to every vector query.
  - Concrete tables would copy the embedding three times and need a `UNION` to search all tickets.
- **Authoritative copy.** Relational columns own identity, money and links. `details` owns the
  varying metadata. `embedding` is derived from `body` and is rebuilt by `make_embeddings.py`.

**Figure 1. UML class diagram.**
- The abstract `Ticket` has three subclasses, each overriding `priority()`. `resolve()` is the
  second operation.
- **Composition:** `Ticket` contains one `TicketDetails`, which contains one or more `Interaction`s.
- **Associations, all with multiplicities:**
  - `Customer` 1 → 0..* `Ticket`
  - `Customer` 1 → 0..* `Site`
  - `Site` 1 → 0..* `Meter`
  - `OutageTicket` 0..* → 1 `Site`
  - `MeterTicket` 0..* → 1 `Meter`

![UML class diagram: the abstract Ticket class with BillingTicket, OutageTicket and MeterTicket subclasses, composed with TicketDetails and Interaction, and associated with Customer, Site and Meter](../Diagrams/uml_class_diagram.png){width=66%}

**Figure 2. Data pipeline.**
1. The generator reads real ids from Phase 2 and writes `tickets.csv`. The text is reviewed.
2. `02_load_tickets.sql` loads the rows. **This is where JSONB enters:** `details` is stored as
   `jsonb`, checked by `ticket_details_valid`, and indexed by GIN.
3. `make_embeddings.py` runs the model on a laptop CPU, and `03_load_embeddings.sql` fills
   `embedding`.
4. HNSW indexes the vectors. Search phrases are embedded with the same model into `search_phrase`.
5. Scripts 04–06 query the result.

![Data pipeline: generator, tickets.csv, text review, load into PostgreSQL where JSONB enters with its CHECK and GIN index, embedding model on the laptop CPU, vector load, HNSW index, query scripts](../Diagrams/data_pipeline.png){width=50%}

## 3. Part A: object-oriented design (`01`, demo in `01a`)

| Concept | How the database does it | Evidence |
|---|---|---|
| Inheritance | Shared columns are defined once; subtype columns are filled only for their own type | BILLING 1,108, all with `disputed_amount`; OUTAGE 750, all with a site; METER 642, all with a meter; none cross over |
| Polymorphism | `ticket_priority(t)`: outages by cause, billing by disputed amount, meter by issue | OUTAGE 188 URGENT / 180 HIGH / 382 MEDIUM; BILLING 106 HIGH / 1,002 MEDIUM; METER 306 MEDIUM / 336 LOW |
| Encapsulation | Reads go through the `ticket_triage` view; changes go through `resolve_ticket()` | `resolve_ticket(2)` sets RESOLVED and stamps `resolved_at` |
| Business rule | The resolved-status trigger and CHECK, plus the subtype CHECKs | Reopening ticket 1 clears `resolved_at`. An OUTAGE with a `disputed_amount` is rejected (`ticket_billing_fields`) |

## 4. Part B: JSONB (`04`, notes in `part_b_jsonb_notes.md`)

`details` = `{channel, theme, tags[], interactions[{seq, by, channel, at}]}`. Each ticket has 1–4
interactions (6,306 in all) and 0–2 tags.

| Statement | Result |
|---|---|
| CHECK `ticket_details_valid`: an object, a valid `channel`, `tags` an array, a non-empty `interactions` array, and every interaction with a numeric `seq` and `by` = customer/agent (via `jsonb_path_exists`) | All 2,500 rows pass. `by: "robot"` is rejected |
| `@>`: urgent tickets that were phoned in, joined to `ticket_triage` | 125 tickets. The top six are URGENT storm outages |
| `@?` + `jsonb_path_query`: agent phone calls on escalated tickets | One row per call (ticket 31: calls at seq 1 and 4) |
| `jsonb_array_elements` joined to `customer`: customer contacts per customer | Customers 149 and 486 lead with 19 each |
| `jsonb_set(details, '{interactions,-1,answered}', 'true', true)` | Adds `answered` to ticket 45's last interaction only. Rolled back, so the shared data stays unchanged |

**EXPLAIN on the containment query.**

| Plan | Estimated cost | Time |
|---|---|---|
| Planner's choice: Bitmap Index Scan on the GIN index | 289 | 0.53 ms |
| Sequential scan (index scans turned off) | 360 | 1.60 ms |
| `jsonb_path_ops` GIN instead of the default | 267 | 0.27 ms |

- **The planner used the GIN index.** `@>` is supported by the default `jsonb_ops` class, and only
  5% of rows match (estimated 126, actual 125).
- **186 rows were rechecked and dropped.** `jsonb_ops` indexes values without their position, so
  `"phone"` also matched tickets where an *interaction* happened by phone. `jsonb_path_ops` indexes
  each value with its path, so it was exact and smaller (320 kB against 512 kB). We kept the default
  because it also serves the key-existence operator `?`.
- **The choice depends on table size.** With the embedding column empty (half the size), the planner
  chose a sequential scan.

## 5. Part C: vector search (`05`, full evaluation in `part_c_evaluation.md`)

- **Searches:** five, worded as a support agent would type them. Relevance criteria were fixed
  before reading the results.
- **Vector + filter:** open METER tickets from repeat callers (`details @> '{"tags":["repeat"]}'`).
  61 rows pass the filters.
  - The planner filtered first and ranked those rows exactly, returning 10 rows.
  - With HNSW forced, the filter ran *after* the index's ~40 candidates and returned only 5 of 10.
    pgvector's `hnsw.iterative_scan` fixes that.
- **Hybrid vs vector-only**, for "what is going on with invoice INV-57537":
  - Vector-only ranked the one matching ticket **49th**, because the embedding captures "invoice
    dispute", not the number.
  - The hybrid (0.5 × cosine similarity + 0.5 × full-text score) ranked it **1st**. The full-text
    score weights each word by how rare it is (IDF), with weights from `ts_stat`.

| Search | P@5 |
|---|---|
| c1 "customer disputing an unusually expensive winter electricity bill" | 1.00 |
| c2 "no electricity since the storm brought the lines down" | 1.00 |
| c3 "we keep getting estimated bills because nobody comes to read the meter" | 1.00 |
| c4 "penalty charged after the automatic bank payment did not go through" | 1.00 |
| c5 "how do I find out whether I am paying a fixed or a floating price" | 1.00 |
| **Average** | **1.00** |

| Search c1, top 10 | Time | Overlap with the exact top 10 |
|---|---|---|
| Without index (exact sequential scan) | 2.23 ms | 10 / 10 (reference) |
| HNSW, `ef_search` = 40 | 0.18 ms | **10 / 10** |
| HNSW, `ef_search` = 10 | n/a | **10 / 10** |

A perfect 1.00 says more about the corpus than the model. The 13 ticket topics are well separated,
and the top 50 for every search stays on-topic. What the results do show is low **variety**:
near-duplicate tickets fill most top-5 lists.

## 6. Part D: bringing it together (`06`)

**Request:** *"A storm just rolled through. Pull the OUTAGE tickets that were phoned in and read most
like 'storm knocked out our power and the line is down', so the desk can call those customers back
first."*
- **Hierarchy:** `ticket_type = 'OUTAGE'`, plus the cause and the polymorphic priority.
- **JSONB:** `details @> '{"channel":"phone"}'`.
- **Vector:** ordered by cosine distance to the pre-embedded phrase.

200 tickets pass the filters. The top 10:

| Tickets | Cause / priority | Distance | Text |
|---|---|---|---|
| 2229, 1942, 597 | STORM / URGENT | 0.174 | "After last night's storm a line is down near our property and we have no power." |
| 939, 2441, 1223, 2323 | STORM / URGENT | 0.210–0.281 | The same complaint with an opener or follow-up ("Please send a crew…") |
| **174** | STORM / URGENT | 0.283 | "The snowstorm brought down a power line on our road and we have been out since." |
| 1192, 603 | STORM / URGENT | 0.285–0.286 | The same complaint, plus "The wire is sparking on the ground." |

All ten are storm outages, so all are URGENT. Ticket 174 shares almost no words with the phrase, but
the model matched it by meaning.

## 7. Performance

| Measure | Value |
|---|---|
| HNSW build / size | ~0.3 s for 2,500 × 384 dimensions; 4,040 kB, bigger than the table itself |
| JSONB GIN size | 512 kB rebuilt (`jsonb_path_ops`: 320 kB); 2,208 kB on the Part C database |
| Containment query | 0.53 ms with GIN; 1.60 ms by sequential scan |
| Vector top 10 | 0.18 ms with HNSW; 2.23 ms exact |
| Embedding 2,500 bodies on CPU | a few seconds (the whole Part C rerun takes ~13 s) |

- **Everything is fast at 2,500 rows.** Indexes pay off as the table grows, and only `EXPLAIN`
  shows whether one is used.
- **Load order matters.** Filling `embedding` with an `UPDATE` writes a second version of every row,
  which roughly quadruples the GIN index (2,208 kB against 512 kB after `VACUUM FULL`). Our likely
  explanation, not measured: the HNSW index on `embedding` blocks PostgreSQL's in-place update
  shortcut (a "HOT" update), so the GIN index gets an entry for every new row version. Load the
  vectors with the rows, or `REINDEX` afterwards.

## 8. When each structure is the wrong choice

- **JSONB:** for fields we filter, join or total on all the time; anything that must be a foreign
  key; fields every row has in the same shape; and data updated piece by piece (`jsonb_set` rewrites
  the whole row).
- **Object-oriented hierarchy:** when subtypes share no behaviour, or when there are many subtypes
  with many fields each. Single-table inheritance then becomes a wide, mostly empty table, and
  separate tables are clearer. It is also wrong when the "types" are really just values, like tags.
- **Vector search:**
  - Exact identifiers: the invoice number ranked 49th, against 1st with the hybrid.
  - Small filtered subsets: filter first instead.
  - Tiny tables: an exact scan takes 2 ms.
  - Anything that must be explained: a distance can't say *why* two texts matched.

## 9. Challenges and how we solved them

- **A search test that couldn't fail.** The first corpus repeated 36 sentences, so precision@5 was
  trivially 1.00. We made the generator compose varied bodies, and worded the searches independently
  of it.
- **Exact words.** Vector-only search and a Reciprocal Rank Fusion hybrid both missed the invoice
  ticket. An IDF-weighted hybrid found it.
- **Too few rows from HNSW.** A filter applied after the index left 5 of 10 rows. The planner avoids
  this on its own, and iterative scan fixes the forced case.
- **The query vector hidden from the planner.** A `CROSS JOIN` blocked the HNSW index; a scalar
  subquery fixed it.
- **Validating every array element in a CHECK.** A CHECK can't contain a subquery. An immutable
  `jsonb_path_exists` filter checks every interaction in one call.
- **"The index exists, so it's used."** The plan changed with table size, so we measured it at
  realistic size against a forced sequential scan.

## 10. Individual contributions

| Member | Role | Specific contributions |
|---|---|---|
| Noah Jobse | Foundation: schema, hierarchy, design plan | Chose the ticket slice and the single-table mapping; directed `01_ticket_hierarchy.sql` (table, six subtype CHECKs, `ticket_priority()` + `ticket_triage`, `resolve_ticket()`, resolved-status trigger, GIN + HNSW indexes), the `02` loader and the Part D query (`06`); wrote the design plan; set up the scaffold, ticket generator and team briefs; verified the base end to end on pgvector. |
| Altesse Imena | Part C: vector search and evaluation | Reworked the generator for a varied corpus (2,012 distinct bodies) and aligned subtype fields with the text; generated and loaded the embeddings and reviewed the text data; wrote the five searches with precision@5, the vector + filter search with EXPLAIN, the IDF-weighted hybrid comparison and the with/without-index test; wrote `rerun_part_c.sh` (bonus) and the Part C evaluation. |
| Melody Shih | Part B, diagrams, technical report | Delivered `04_jsonb_queries.sql` (validating CHECK, `@>`, jsonpath, array-to-rows join, `jsonb_set`, and the EXPLAIN comparison of default GIN, sequential scan and `jsonb_path_ops`); profiled the `details` column; ran and recorded Parts A, B and D on the 2,500-ticket data; produced the UML class and data pipeline diagrams; technical report. |

## 11. AI-use note

- **Noah:** the team made the design decisions. Claude (Claude Code) wrote the ticket generator, the
  embeddings script and the SQL to those decisions. All of it was reviewed and run by the team.
- **Altesse:** I reworked the ticket generator and wrote the Part C evaluation (the five searches with precision@5, the vector + filter query, the IDF-weighted hybrid comparison and the with/without-index test) and `rerun_part_c.sh`. Claude (Claude Code) helped write and refine the SQL and the script; I reviewed, ran and verified all of it.
- **Melody:** I wrote the Part B SQL, the Part A demo script, the Part B notes, and both diagrams with Claude's help. Claude set up the local PostgreSQL used to record Parts A, B and D. I reviewed the queries, the results and the report.
