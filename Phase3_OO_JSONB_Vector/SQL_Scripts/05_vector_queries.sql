-- ============================================================================
-- Phase 3 · Part C — vector search (owner: Altesse)
-- Prereqs: 01 schema, 02 tickets, 03 embeddings + search_phrase loaded.
-- Run with psql (uses \echo and \timing), from any directory:
--   psql "$DATABASE_URL" -f SQL_Scripts/05_vector_queries.sql > Query_Results/05_vector_queries_output.txt
--
-- Model: all-MiniLM-L6-v2 (384 dims, L2-normalized), cosine distance <=>, HNSW
-- (vector_cosine_ops). Query phrases are pre-embedded with the same model into
-- search_phrase (Embeddings/make_embeddings.py).
--
-- How the query vector is passed matters: written as a scalar subquery
-- (ORDER BY embedding <=> (SELECT ...)) it becomes a query parameter, so the planner can
-- use the HNSW index. Joined in as a table (CROSS JOIN search_phrase) it is a per-row
-- value, and the planner falls back to an exact scan + sort. Every search below uses the
-- subquery form.
-- ============================================================================

\pset pager off

\echo '=== Setup: versions, rows, indexes ==='
SELECT version();
SELECT extversion AS pgvector_version FROM pg_extension WHERE extname = 'vector';
SELECT count(*) AS tickets, count(embedding) AS embedded,
       round(avg(vector_norm(embedding))::numeric, 4) AS avg_norm   -- 1.0 = normalized
FROM ticket;

-- Full-text index for the hybrid search (C). The HNSW index is created in 01.
CREATE INDEX IF NOT EXISTS idx_ticket_body_fts ON ticket USING gin (to_tsvector('english', body));

SELECT indexrelid::regclass AS index_name, pg_size_pretty(pg_relation_size(indexrelid)) AS size
FROM pg_index WHERE indrelid = 'ticket'::regclass ORDER BY 1;
SELECT pg_size_pretty(pg_relation_size('ticket')) AS ticket_heap_size;

\echo '--- HNSW build time (rebuild of idx_ticket_embedding_hnsw, m=16, ef_construction=64) ---'
\timing on
REINDEX INDEX idx_ticket_embedding_hnsw;
\timing off

-- ============================================================================
-- A. Five natural-language searches, top 5 each, then precision@5.
--    The searches are phrased the way a support agent would type them and do not reuse the
--    ticket generator's wording. Relevance criterion (judged by reading each result):
--      c1  the ticket complains that the bill amount is too high      (theme high_bill)
--      c2  power lost because storm/weather damaged the lines         (theme storm)
--      c3  bills are estimated because the meter is not being read    (theme not_read)
--      c4  a late fee/penalty after an automatic payment failed       (theme autopay)
--      c5  asks which rate/plan they are on or how pricing works      (theme rate_confusion)
--    Every one of the 25 results was read; the reading agreed with the ticket's generated
--    theme in all 25 cases, so the precision query below encodes the criterion via theme.
-- ============================================================================
\echo '=== A. Five natural-language searches (top 5) ==='

\echo '--- c1: "customer disputing an unusually expensive winter electricity bill" ---'
SELECT ticket_id, ticket_type, details->>'theme' AS theme,
       round((embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c1_expensive_winter_bill'))::numeric, 3) AS distance,
       body
FROM ticket
ORDER BY embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c1_expensive_winter_bill')
LIMIT 5;

\echo '--- c2: "no electricity since the storm brought the lines down" ---'
SELECT ticket_id, ticket_type, details->>'theme' AS theme,
       round((embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c2_storm_lines_down'))::numeric, 3) AS distance,
       body
FROM ticket
ORDER BY embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c2_storm_lines_down')
LIMIT 5;

\echo '--- c3: "we keep getting estimated bills because nobody comes to read the meter" ---'
SELECT ticket_id, ticket_type, details->>'theme' AS theme,
       round((embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c3_estimated_no_reading'))::numeric, 3) AS distance,
       body
FROM ticket
ORDER BY embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c3_estimated_no_reading')
LIMIT 5;

\echo '--- c4: "penalty charged after the automatic bank payment did not go through" ---'
SELECT ticket_id, ticket_type, details->>'theme' AS theme,
       round((embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c4_autopay_penalty'))::numeric, 3) AS distance,
       body
FROM ticket
ORDER BY embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c4_autopay_penalty')
LIMIT 5;

\echo '--- c5: "how do I find out whether I am paying a fixed or a floating price" ---'
SELECT ticket_id, ticket_type, details->>'theme' AS theme,
       round((embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c5_fixed_vs_floating'))::numeric, 3) AS distance,
       body
FROM ticket
ORDER BY embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c5_fixed_vs_floating')
LIMIT 5;

\echo '--- precision@5 per search, and the average ---'
WITH criterion(label, relevant_theme) AS (
    VALUES ('c1_expensive_winter_bill', 'high_bill'),
           ('c2_storm_lines_down',      'storm'),
           ('c3_estimated_no_reading',  'not_read'),
           ('c4_autopay_penalty',       'autopay'),
           ('c5_fixed_vs_floating',     'rate_confusion')
),
top5 AS (
    SELECT c.label, r.theme = c.relevant_theme AS relevant
    FROM criterion c
    JOIN search_phrase p USING (label)
    CROSS JOIN LATERAL (
        SELECT t.details->>'theme' AS theme
        FROM ticket t
        ORDER BY t.embedding <=> p.embedding
        LIMIT 5
    ) r
),
per_search AS (
    SELECT label, count(*) FILTER (WHERE relevant) AS relevant_in_top5,
           round(avg(relevant::int), 2) AS precision_at_5
    FROM top5 GROUP BY label
)
SELECT label, relevant_in_top5, precision_at_5 FROM per_search
UNION ALL
SELECT 'AVERAGE', NULL, round(avg(precision_at_5), 2) FROM per_search
ORDER BY 1;

-- ============================================================================
-- B. Vector similarity + relational and JSONB filters.
--    Request: "open meter tickets from repeat callers that read like 'we keep getting
--    estimated bills because nobody comes to read the meter'".
--    61 of 2,500 tickets pass the filters (2.4%), so the planner's choice is instructive.
-- ============================================================================
\echo '=== B. Vector + filter (METER, not resolved, details @> {"tags":["repeat"]}) ==='

\echo '--- B1. As the planner chooses ---'
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT ticket_id
FROM ticket
WHERE ticket_type = 'METER'
  AND status <> 'RESOLVED'
  AND details @> '{"tags":["repeat"]}'
ORDER BY embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c3_estimated_no_reading')
LIMIT 10;

SELECT ticket_id, status, details->'tags' AS tags,
       round((embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c3_estimated_no_reading'))::numeric, 3) AS distance,
       left(body, 90) AS body
FROM ticket
WHERE ticket_type = 'METER'
  AND status <> 'RESOLVED'
  AND details @> '{"tags":["repeat"]}'
ORDER BY embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c3_estimated_no_reading')
LIMIT 10;

\echo '--- B2. Same query with the HNSW index forced (no seq scan, no bitmap scan via the GIN index) ---'
BEGIN;
SET LOCAL enable_seqscan = off;
SET LOCAL enable_bitmapscan = off;
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT ticket_id
FROM ticket
WHERE ticket_type = 'METER'
  AND status <> 'RESOLVED'
  AND details @> '{"tags":["repeat"]}'
ORDER BY embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c3_estimated_no_reading')
LIMIT 10;
SELECT count(*) AS rows_returned_forced_index
FROM (
    SELECT ticket_id FROM ticket
    WHERE ticket_type = 'METER' AND status <> 'RESOLVED' AND details @> '{"tags":["repeat"]}'
    ORDER BY embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c3_estimated_no_reading')
    LIMIT 10
) x;

\echo '--- B3. Forced index + pgvector 0.8 iterative scan (keeps searching until LIMIT is met) ---'
SET LOCAL hnsw.iterative_scan = relaxed_order;
SELECT count(*) AS rows_returned_iterative_scan
FROM (
    SELECT ticket_id FROM ticket
    WHERE ticket_type = 'METER' AND status <> 'RESOLVED' AND details @> '{"tags":["repeat"]}'
    ORDER BY embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c3_estimated_no_reading')
    LIMIT 10
) x;
ROLLBACK;

-- ============================================================================
-- C. Hybrid full-text + vector vs vector-only, where exact words matter.
--    Request: "what is going on with invoice INV-57537" (exactly one ticket cites it).
--    Vector-only: embeddings capture the topic (invoice disputes), not identifiers.
--    Hybrid score = 0.5 * vector similarity + 0.5 * full-text score (normalized to 0..1).
--    Full-text score: the sum of IDF weights (ln(N / docs containing the term), from
--    ts_stat) of the query's lexemes that the ticket contains. PostgreSQL's ts_rank has no
--    IDF, so it would weigh the rare token '-29313' the same as 'invoic', which appears in
--    hundreds of tickets. A weighted sum is used instead of Reciprocal Rank Fusion because
--    RRF ignores score size: one exact match could not outrank many moderate matches.
-- ============================================================================
\echo '=== C. Hybrid full-text + vector vs vector-only: "what is going on with invoice INV-57537" ==='

\echo '--- C0. The query as full-text lexemes, with their IDF weights ---'
SELECT s.word AS lexeme, s.ndoc AS tickets_containing,
       round(ln((SELECT count(*) FROM ticket)::numeric / s.ndoc), 2) AS idf
FROM ts_stat('SELECT to_tsvector(''english'', body) FROM ticket') s
WHERE s.word = ANY (tsvector_to_array(to_tsvector('english', 'what is going on with invoice INV-57537')))
ORDER BY idf DESC;

\echo '--- C1. Vector-only, top 5 (does any result cite INV-57537?) ---'
SELECT ticket_id, details->>'theme' AS theme, invoice_ref, position('INV-57537' IN body) > 0 AS cites_invoice,
       round((embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c_invoice'))::numeric, 3) AS distance,
       left(body, 90) AS body
FROM ticket
ORDER BY embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c_invoice')
LIMIT 5;

\echo '--- C1b. Where vector-only ranks the one ticket that cites INV-57537 ---'
SELECT ticket_id, vector_only_rank FROM (
    SELECT ticket_id, invoice_ref,
           row_number() OVER (ORDER BY embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c_invoice')) AS vector_only_rank
    FROM ticket
) r WHERE invoice_ref = 'INV-57537';

\echo '--- C2. Hybrid (IDF-weighted full-text + vector), top 5 ---'
WITH q AS (
    SELECT 'what is going on with invoice INV-57537'::text AS txt,
           (SELECT embedding FROM search_phrase WHERE label = 'c_invoice') AS vec
),
idf AS (   -- weight of each query lexeme
    SELECT s.word AS lexeme, ln((SELECT count(*) FROM ticket)::numeric / s.ndoc) AS idf
    FROM ts_stat('SELECT to_tsvector(''english'', body) FROM ticket') s
    WHERE s.word = ANY (tsvector_to_array(to_tsvector('english', (SELECT txt FROM q))))
),
fts AS (   -- per ticket: sum of the weights of the query lexemes it contains (uses the GIN index)
    SELECT t.ticket_id, sum(i.idf) AS score
    FROM ticket t
    JOIN idf i ON to_tsvector('english', t.body) @@ quote_literal(i.lexeme)::tsquery
    GROUP BY t.ticket_id
),
scored AS (
    SELECT t.ticket_id,
           1 - (t.embedding <=> q.vec)                          AS vector_similarity,
           coalesce(f.score, 0) / (SELECT max(score) FROM fts)  AS fulltext_score
    FROM ticket t CROSS JOIN q
    LEFT JOIN fts f USING (ticket_id)
)
SELECT s.ticket_id, round(s.vector_similarity::numeric, 3) AS vector_similarity,
       round(s.fulltext_score, 3) AS fulltext_score,
       round((0.5 * s.vector_similarity + 0.5 * s.fulltext_score)::numeric, 3) AS hybrid_score,
       position('INV-57537' IN t.body) > 0 AS cites_invoice, left(t.body, 90) AS body
FROM scored s JOIN ticket t USING (ticket_id)
ORDER BY hybrid_score DESC, s.ticket_id
LIMIT 5;

-- ============================================================================
-- D. One search with and without the HNSW index: overlap of the top 10.
--    Search c1. "Without" = exact nearest neighbours (sequential scan + sort).
--    Also shown: a deliberately low hnsw.ef_search to show the recall/speed trade-off.
-- ============================================================================
\echo '=== D. With vs without the HNSW index (search c1, top 10) ==='

\echo '--- D1. With index (hnsw.ef_search = 40, the default) ---'
EXPLAIN (ANALYZE, COSTS OFF)
SELECT ticket_id FROM ticket
ORDER BY embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c1_expensive_winter_bill')
LIMIT 10;

\echo '--- D2. Without index (enable_indexscan = off -> exact scan) ---'
BEGIN;
SET LOCAL enable_indexscan = off;
EXPLAIN (ANALYZE, COSTS OFF)
SELECT ticket_id FROM ticket
ORDER BY embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c1_expensive_winter_bill')
LIMIT 10;
ROLLBACK;

\echo '--- D3. Top-10 overlap: with index (default and ef_search = 10) vs exact ---'
CREATE TEMP TABLE d_with_index AS
SELECT ticket_id FROM ticket
ORDER BY embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c1_expensive_winter_bill')
LIMIT 10;

BEGIN;
SET LOCAL hnsw.ef_search = 10;
CREATE TEMP TABLE d_low_ef AS
SELECT ticket_id FROM ticket
ORDER BY embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c1_expensive_winter_bill')
LIMIT 10;
COMMIT;

BEGIN;
SET LOCAL enable_indexscan = off;
CREATE TEMP TABLE d_exact AS
SELECT ticket_id FROM ticket
ORDER BY embedding <=> (SELECT embedding FROM search_phrase WHERE label = 'c1_expensive_winter_bill')
LIMIT 10;
COMMIT;

SELECT 'with index, ef_search = 40' AS run,
       (SELECT count(*) FROM d_with_index JOIN d_exact USING (ticket_id)) AS top10_matching_exact
UNION ALL
SELECT 'with index, ef_search = 10',
       (SELECT count(*) FROM d_low_ef JOIN d_exact USING (ticket_id));

SELECT e.ticket_id AS exact_top10, w.ticket_id IS NOT NULL AS in_index_top10_ef40,
       l.ticket_id IS NOT NULL AS in_index_top10_ef10
FROM d_exact e
LEFT JOIN d_with_index w USING (ticket_id)
LEFT JOIN d_low_ef l USING (ticket_id)
ORDER BY e.ticket_id;
