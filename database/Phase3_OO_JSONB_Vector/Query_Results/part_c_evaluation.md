# Part C — Vector search: evaluation

_Owner: Altesse._ Every number here comes from
[`05_vector_queries_output.txt`](05_vector_queries_output.txt), produced by
[`../SQL_Scripts/05_vector_queries.sql`](../SQL_Scripts/05_vector_queries.sql). Rerun everything with
[`../Embeddings/rerun_part_c.sh`](../Embeddings/rerun_part_c.sh). Timings vary slightly between runs.

## Environment

| Item | Value |
|---|---|
| Database | PostgreSQL 18.7 + pgvector 0.8.7 (Docker `pgvector/pgvector:0.8.7-pg18`, local) |
| Embedding model | `sentence-transformers/all-MiniLM-L6-v2` via sentence-transformers 3.3.1, run locally on CPU (free, open) |
| Dimensions / distance | 384, L2-normalized; cosine distance (`<=>`) |
| Index | HNSW, `vector_cosine_ops`, defaults m = 16, ef_construction = 64; query-time `hnsw.ef_search` = 40 |
| Client | psql 18 |

## Text data review (ticket.body)

| Check | Result |
|---|---|
| Rows | 2,500 tickets, all embedded (avg vector norm 1.0000) |
| Empty or very short | 0 empty; shortest body 57 characters |
| Length | 57 to 229 characters, mean 126 |
| Model input limit | all-MiniLM-L6-v2 reads at most 256 tokens. Longest body is 58 tokens (mean 30), so **0 rows are truncated** |
| Duplicates | 2,012 distinct bodies; 488 rows repeat another ticket's text (at most 9 copies). Kept: short, common complaints are worded identically in real support queues too |

The first version of the generator produced only 113 distinct bodies from 31 sentences, so every top-5
was five copies of one sentence and precision@5 could not fail. The generator now builds each body
from an optional opener, one of several phrasings of the issue, an optional detail sentence and an
optional closing line. The billing invoice number in the text now matches `invoice_ref`, and an
outage's `outage_cause` and a meter ticket's `reading_issue` now follow what the text says.

## A. Five natural-language searches, precision@5

The searches are worded the way a support agent would type them. None reuses the generator's
sentences, so a match means the model matched meaning, not shared words. The query phrases are
pre-embedded with the same model in the `search_phrase` table.

**Relevance criterion** (decided before reading the results):

| Search | A result is relevant if the ticket… |
|---|---|
| c1 | complains that the bill amount is too high |
| c2 | reports power lost because a storm or weather damaged the lines |
| c3 | says bills are estimated because the meter is not being read |
| c4 | reports a late fee or penalty after an automatic payment failed |
| c5 | asks which rate or plan they are on, or how the price is worked out |

| Search | # | Ticket | Type | Distance | Ticket text | Relevant? |
|---|---|---|---|---|---|---|
| **c1** “customer disputing an unusually expensive winter electricity bill” | 1 | 1959 | BILLING | 0.322 | I have been a customer for 10 years. Why has my power bill spiked over the winter when nothing changed in how we use electricity? Our usage history online looks flat, only the bill went up. | Yes |
|  | 2 | 2351 | BILLING | 0.327 | Why has my power bill spiked over the winter when nothing changed in how we use electricity? | Yes |
|  | 3 | 2159 | BILLING | 0.327 | Why has my power bill spiked over the winter when nothing changed in how we use electricity? | Yes |
|  | 4 | 2004 | BILLING | 0.327 | Why has my power bill spiked over the winter when nothing changed in how we use electricity? | Yes |
|  | 5 | 1635 | BILLING | 0.327 | Why has my power bill spiked over the winter when nothing changed in how we use electricity? | Yes |
| **c2** “no electricity since the storm brought the lines down” | 1 | 642 | OUTAGE | 0.226 | Quick question. After last night's storm a line is down near our property and we have no power. | Yes |
|  | 2 | 1575 | OUTAGE | 0.233 | After last night's storm a line is down near our property and we have no power. Regards. | Yes |
|  | 3 | 2229 | OUTAGE | 0.245 | After last night's storm a line is down near our property and we have no power. | Yes |
|  | 4 | 2153 | OUTAGE | 0.245 | After last night's storm a line is down near our property and we have no power. | Yes |
|  | 5 | 2008 | OUTAGE | 0.245 | After last night's storm a line is down near our property and we have no power. | Yes |
| **c3** “we keep getting estimated bills because nobody comes to read the meter” | 1 | 127 | METER | 0.131 | It has been 8 months of estimated bills, when will someone actually read the meter? The estimates are much higher than our real usage. | Yes |
|  | 2 | 88 | METER | 0.131 | It has been 8 months of estimated bills, when will someone actually read the meter? The estimates are much higher than our real usage. | Yes |
|  | 3 | 1214 | METER | 0.135 | It has been 2 months of estimated bills, when will someone actually read the meter? The estimates are much higher than our real usage. | Yes |
|  | 4 | 2189 | METER | 0.135 | It has been 6 months of estimated bills, when will someone actually read the meter? The estimates are much higher than our real usage. | Yes |
|  | 5 | 321 | METER | 0.136 | Quick question. The bill keeps saying estimated reading, nobody has come to check the meter since November. | Yes |
| **c4** “penalty charged after the automatic bank payment did not go through” | 1 | 1386 | BILLING | 0.272 | Quick question. The automatic withdrawal bounced even though there was money in my account, and now there is a penalty. My bank confirmed the payment left my account. Thank you for your help. | Yes |
|  | 2 | 1105 | BILLING | 0.284 | Quick question. The automatic withdrawal bounced even though there was money in my account, and now there is a penalty. My bank confirmed the payment left my account. | Yes |
|  | 3 | 2314 | BILLING | 0.288 | The automatic withdrawal bounced even though there was money in my account, and now there is a penalty. My bank confirmed the payment left my account. Thank you for your help. | Yes |
|  | 4 | 1569 | BILLING | 0.291 | The automatic withdrawal bounced even though there was money in my account, and now there is a penalty. My bank confirmed the payment left my account. | Yes |
|  | 5 | 1306 | BILLING | 0.291 | The automatic withdrawal bounced even though there was money in my account, and now there is a penalty. My bank confirmed the payment left my account. | Yes |
| **c5** “how do I find out whether I am paying a fixed or a floating price” | 1 | 1009 | BILLING | 0.394 | To whom it may concern, I am on a floating rate and want to understand how the monthly price is calculated. I want to make sure I am on the cheapest plan. | Yes |
|  | 2 | 2010 | BILLING | 0.407 | I am on a floating rate and want to understand how the monthly price is calculated. Email is the best way to reach me. | Yes |
|  | 3 | 1176 | BILLING | 0.407 | I am on a floating rate and want to understand how the monthly price is calculated. Email is the best way to reach me. | Yes |
|  | 4 | 1015 | BILLING | 0.407 | I am on a floating rate and want to understand how the monthly price is calculated. Email is the best way to reach me. | Yes |
|  | 5 | 987 | BILLING | 0.413 | Hello, I am on a floating rate and want to understand how the monthly price is calculated. I want to make sure I am on the cheapest plan. | Yes |

| Search | Relevant in top 5 | Precision@5 |
|---|---|---|
| c1 expensive winter bill | 5 | 1.00 |
| c2 storm, lines down | 5 | 1.00 |
| c3 estimated bills, meter not read | 5 | 1.00 |
| c4 autopay failed, penalty | 5 | 1.00 |
| c5 fixed vs floating price | 5 | 1.00 |
| **Average** | | **1.00** |

**Reading the result.**
- All 25 results are relevant.
- The precision query in the script checks relevance by each ticket's generated theme. Reading all
  25 tickets gave the same answer in every case.
- Going deeper, the top 50 for every search is still 100% on-topic: the 13 ticket topics are
  well separated, so this synthetic corpus is easier than a real support queue.
- The weakness the results do show is **low variety**. Duplicate and near-duplicate tickets fill
  most top-5 lists (c1 ranks 2–5 are the same sentence), so a user sees one complaint five times.
- Exact ties between identical texts come back in arbitrary order. Precision is unaffected.

## B. Vector similarity + relational and JSONB filters

Request: *open meter tickets from repeat callers that read like "we keep getting estimated bills
because nobody comes to read the meter"*. Filters: `ticket_type = 'METER'` (hierarchy),
`status <> 'RESOLVED'` (relational), `details @> '{"tags":["repeat"]}'` (JSONB). 61 of 2,500 tickets
(2.4%) pass them.

| Run | Plan | Rows returned (LIMIT 10) | Execution time |
|---|---|---|---|
| B1. Planner's choice | Seq Scan + filter (61 rows) → top-N sort on distance (exact) | **10** | 0.96 ms |
| B2. HNSW index forced | HNSW index scan; filter applied afterwards, **39 rows removed** | **5** | 0.12 ms |
| B3. Forced + `hnsw.iterative_scan = relaxed_order` | HNSW keeps scanning until LIMIT is met | **10** | — |

**What the plan tells us.**
- An HNSW scan returns about `ef_search` (40) nearest candidates, and the WHERE clause is applied
  *afterwards*. With a selective filter most candidates are thrown away, so the query silently
  returns **fewer rows than asked for** (5 instead of 10).
- The planner avoided this on its own. It estimated the filters would leave few rows, so it
  filtered first and sorted those 61 rows exactly. That's the right plan for a selective filter.
- pgvector 0.8's iterative scan fixes the forced-index case.
- Depending on table statistics, the planner may use the JSONB GIN index (bitmap scan) for the
  filter instead of a sequential scan. Either way it filters before ranking.
- **Writing the query vector as a scalar subquery matters.** `ORDER BY embedding <=> (SELECT …)`
  lets the planner use the HNSW index. `CROSS JOIN search_phrase` makes the vector a per-row value,
  which forces an exact scan.

## C. Hybrid full-text + vector vs vector-only

Request: *"what is going on with invoice INV-57537"*. Exactly one ticket (41) cites that invoice, so
the exact words matter.

| | Top 5 citing INV-57537 | Rank of ticket 41 |
|---|---|---|
| Vector-only | **0 of 5** (five other invoice disputes, INV-67805, INV-74445, …) | **49** |
| Hybrid (IDF-weighted full-text + vector) | **1 of 5**: ticket 41 is **#1** (hybrid 0.855 vs 0.576 for #2) | **1** |

**Why vector-only fails here.** The embedding captures the topic (an invoice dispute), not the
identifier, so every invoice dispute looks about the same.

**How the hybrid works.**
- **Score:** hybrid = 0.5 × cosine similarity + 0.5 × full-text score (normalized to 0–1).
- **Full-text score:** the sum of the IDF weights, ln(N / tickets containing the term), of the
  query terms each ticket contains. The weights come from `ts_stat`.
- **Why IDF:** PostgreSQL's `ts_rank` has no inverse-document-frequency, so on its own it would
  count the invoice number no more than the word "invoice". Weighted, the invoice token `-57537`
  (1 ticket) gets 7.82, against 2.29 for `invoic` (252 tickets).
- **Why not RRF:** a first attempt with Reciprocal Rank Fusion failed. RRF ignores score size, so a
  single exact match could not outrank many partial matches.
- Ranks 2–5 of the hybrid are still on-topic invoice disputes.

## D. With and without the HNSW index (search c1, top 10)

| Run | Plan | Execution time | Top-10 matching the exact result |
|---|---|---|---|
| Without index (`enable_indexscan = off`) | Seq Scan of 2,500 rows + top-N sort (exact) | 2.23 ms | 10 / 10 (reference) |
| With index, `ef_search = 40` (default) | HNSW index scan | 0.18 ms | **10 / 10** |
| With index, `ef_search = 10` | HNSW index scan | — | **10 / 10** |

The approximate index returned exactly the same top 10 as the exact search, about 12× faster. At
2,500 rows even a low `ef_search` keeps full recall. On millions of rows, `ef_search` becomes the
real recall/speed dial.

## Performance figures

| Measure | Value |
|---|---|
| HNSW build (REINDEX, 2,500 × 384-dim) | ~0.28–0.33 s |
| HNSW index size | 4,040 kB, bigger than the ticket table itself (4,592 kB heap) |
| Other indexes | JSONB GIN 2,208 kB · full-text GIN 152 kB · primary key 136 kB |
| Embedding 2,500 bodies (CPU) | a few seconds (whole rerun script: ~13 s) |

## When vector search is the wrong choice

- **Exact identifiers:** invoice, meter or ticket numbers (section C). Use full-text or a B-tree
  lookup, or a hybrid.
- **Strict filters over a small subset:** filter first; post-filtered HNSW can return too few rows
  (section B).
- **Tiny tables:** an exact scan of 2,500 vectors takes 2 ms, so the index mostly buys headroom.
- **Explainability:** a distance score can't say *why* two tickets matched; keyword hits can.
