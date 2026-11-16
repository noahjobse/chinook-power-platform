-- ============================================================================
-- Phase 3 · Part D — bring it together (owner: Noah)
-- ONE query that answers a realistic user request by combining ALL THREE:
--   (1) vector similarity (semantic match on ticket.embedding, <=> a query vector)
--   (2) a condition on the class hierarchy (a ticket_type / subtype column)
--   (3) a JSONB condition (on ticket.details)
--
-- State the request in plain English above the query, then show the result in Query_Results/.
--
-- Example request to adapt:
--   "Show the OUTAGE tickets (hierarchy) that read most like 'storm knocked out our power'
--    (vector) and were phoned in (details->>'channel' = 'phone', JSONB), newest first."
--
-- Hand-write this. It is the capstone that proves the three structures work as one.
-- ============================================================================

-- Plain-English request:
-- <write it here>

-- Query:
