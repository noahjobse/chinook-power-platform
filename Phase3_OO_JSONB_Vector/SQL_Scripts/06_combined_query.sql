-- ============================================================================
-- Phase 3 · Part D — bring it together.
-- ONE query that answers a realistic user request by combining ALL THREE:
--   (1) vector similarity  (ticket.embedding <=> a query vector)
--   (2) a class-hierarchy condition  (ticket_type / a subtype column)
--   (3) a JSONB condition  (ticket.details)
-- Run after 01-03 and after the search_phrase row is loaded (see 05_vector_queries.sql).
-- ============================================================================

-- Plain-English request:
--   "A storm just rolled through. Pull the OUTAGE tickets that were phoned in and read most
--    like 'storm knocked out our power', so the desk can call those customers back first."
--     - hierarchy : ticket_type = 'OUTAGE'  (and we show the outage cause + priority)
--     - JSONB     : details->>'channel' = 'phone'
--     - vector    : nearest to the pre-embedded phrase 'storm_outage'

SELECT
    t.ticket_id,
    t.subject,
    t.outage_cause,
    ticket_priority(t)                                   AS priority,
    t.details->>'channel'                                AS channel,
    round((t.embedding <=> p.embedding)::numeric, 3)     AS distance
FROM ticket t
CROSS JOIN (SELECT embedding FROM search_phrase WHERE label = 'storm_outage') p
WHERE t.ticket_type = 'OUTAGE'                 -- (1) hierarchy
  AND t.details @> '{"channel":"phone"}'       -- (2) JSONB (GIN-indexed containment)
  AND t.embedding IS NOT NULL
ORDER BY t.embedding <=> p.embedding           -- (3) vector similarity
LIMIT 10;
