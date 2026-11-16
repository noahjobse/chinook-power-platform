-- ============================================================================
-- Phase 3 · Part C — vector search (owner: Altesse)
-- Prereqs: 01 schema loaded, 02 tickets loaded, 03 embeddings loaded, HNSW index built.
-- To query by meaning you need the query text embedded too: embed each search phrase with
-- the SAME model (all-MiniLM-L6-v2, 384, normalized) and paste the literal, OR keep a small
-- search_phrases table of pre-embedded queries (like CA3). Distance operator: <=> (cosine).
--
-- Requirements (keep outputs in Query_Results/):
--   A. FIVE natural-language searches a Chinook Power user would make. For each: top-5 results,
--      mark each relevant / not, report precision@5. Then the AVERAGE precision@5.
--        examples: "disputed high winter bill", "power out after a storm",
--                  "meter was never read", "autopay failed late fee", "smart meter install".
--   B. ONE search that combines vector similarity with a relational OR JSONB filter
--      (e.g. nearest tickets WHERE ticket_type='OUTAGE' AND details @> '{"tags":["urgent"]}').
--      Show its EXPLAIN plan + row count; explain what the plan tells you.
--   C. ONE hybrid search: full-text (tsvector/websearch_to_tsquery) + vector similarity,
--      compared with vector-only on a query where exact words matter (e.g. an invoice number).
--   D. ONE search run WITH and WITHOUT the HNSW index (SET enable_indexscan / drop-recreate,
--      or SET hnsw.ef_search); report how many of the top-10 match.
-- ============================================================================

-- A. five NL searches + precision@5:

-- B. vector + filter (with EXPLAIN):

-- C. hybrid full-text + vector vs vector-only:

-- D. with vs without index, top-10 overlap:
