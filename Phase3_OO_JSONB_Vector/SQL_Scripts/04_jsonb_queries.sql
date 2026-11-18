-- ============================================================================
-- Phase 3 · Part B — JSONB (owner: Melody)
-- Run after 01 (schema) and 02 (tickets). Output: Query_Results/04_jsonb_queries_output.txt
--
-- ticket.details holds the attributes that vary from ticket to ticket:
--   { "channel": "phone" | "email" | "web" | "app",      -- how the ticket came in
--     "theme":   "storm" | "high_bill" | ...,             -- generator sub-theme
--     "tags":    ["urgent", "callback", ...],             -- open set, 0-2 per ticket
--     "interactions": [                                    -- nested array of objects
--        {"seq": 1, "by": "customer" | "agent", "channel": "...", "at": "2026-03-04T10:00"}, ...] }
-- The GIN index idx_ticket_details_gin (default jsonb_ops) is created in 01.
--
-- Every statement here is read-only except 5, which runs inside a transaction that is
-- rolled back, so this script can be rerun and does not change the data Parts C and D use.
-- ============================================================================


-- ----------------------------------------------------------------------------
-- 1. CHECK constraint that validates the JSON.
--    The rules: details is an object; "channel" is present and one of the four
--    channels; "tags" is an array; "interactions" is a non-empty array; and every
--    interaction has a numeric "seq" and a "by" of customer or agent.
--    jsonb_path_exists is IMMUTABLE, so it is allowed inside a CHECK.
-- ----------------------------------------------------------------------------
ALTER TABLE ticket DROP CONSTRAINT IF EXISTS ticket_details_valid;

ALTER TABLE ticket ADD CONSTRAINT ticket_details_valid CHECK (
        jsonb_typeof(details) = 'object'
    AND details->>'channel' IN ('phone', 'email', 'web', 'app')
    AND jsonb_typeof(details->'tags') = 'array'
    AND jsonb_typeof(details->'interactions') = 'array'
    AND jsonb_array_length(details->'interactions') >= 1
    -- no interaction may be missing "by", have another value, or lack a numeric "seq"
    AND NOT jsonb_path_exists(details,
          '$.interactions[*] ? (!exists(@.by) || !(@.by == "customer" || @.by == "agent")
                                || !exists(@.seq) || @.seq.type() != "number")')
);

-- Proof the constraint bites: an interaction with by = "robot" is rejected.
DO $$
BEGIN
    UPDATE ticket
       SET details = jsonb_set(details, '{interactions,0,by}', '"robot"')
     WHERE ticket_id = (SELECT min(ticket_id) FROM ticket);
    RAISE NOTICE 'UNEXPECTED: invalid details were accepted';
EXCEPTION WHEN check_violation THEN
    RAISE NOTICE 'rejected as expected: %', SQLERRM;
END $$;


-- ----------------------------------------------------------------------------
-- 2. Containment (@>).
--    Request: "Show me the urgent tickets that were phoned in, highest priority first."
--    Joins the ticket_triage view so the polymorphic priority (Part A) comes back too.
-- ----------------------------------------------------------------------------
SELECT count(*) AS urgent_phone_tickets
FROM ticket
WHERE details @> '{"channel": "phone", "tags": ["urgent"]}';

SELECT tr.ticket_id, tr.ticket_type, tr.priority, tr.status,
       t.details->>'channel' AS channel,
       t.details->'tags'     AS tags
FROM ticket t
JOIN ticket_triage tr USING (ticket_id)
WHERE t.details @> '{"channel": "phone", "tags": ["urgent"]}'
ORDER BY CASE tr.priority WHEN 'URGENT' THEN 1 WHEN 'HIGH' THEN 2
                          WHEN 'MEDIUM' THEN 3 ELSE 4 END,
         tr.ticket_id
LIMIT 10;


-- ----------------------------------------------------------------------------
-- 3. JSON path (@? to filter, jsonb_path_query to extract).
--    Request: "Which escalated tickets has an agent already phoned, and when?"
--    @? keeps tickets with at least one agent interaction by phone;
--    jsonb_path_query returns each of those interactions as its own row.
-- ----------------------------------------------------------------------------
SELECT t.ticket_id, t.ticket_type, t.status,
       call->>'seq' AS seq,
       call->>'at'  AS called_at
FROM ticket t,
     jsonb_path_query(t.details,
         '$.interactions[*] ? (@.by == "agent" && @.channel == "phone")') AS call
WHERE t.details @> '{"tags": ["escalated"]}'
  AND t.details @? '$.interactions[*] ? (@.by == "agent" && @.channel == "phone")'
ORDER BY t.ticket_id, (call->>'seq')::int
LIMIT 10;


-- ----------------------------------------------------------------------------
-- 4. JSON array -> rows, joined to a relational table.
--    Request: "Which customers chase us the most? Count the times each customer
--    contacted us (customer-side interactions) across all their tickets."
--    jsonb_array_elements turns each interaction into a row; customer is relational.
-- ----------------------------------------------------------------------------
SELECT c.customer_id,
       c.legal_name,
       count(DISTINCT t.ticket_id)  AS tickets,
       count(*)                     AS customer_contacts
FROM ticket t
CROSS JOIN LATERAL jsonb_array_elements(t.details->'interactions') AS i(interaction)
JOIN customer c ON c.customer_id = t.customer_id
WHERE i.interaction->>'by' = 'customer'
GROUP BY c.customer_id, c.legal_name
ORDER BY customer_contacts DESC, c.customer_id
LIMIT 10;


-- ----------------------------------------------------------------------------
-- 5. Update one nested value (jsonb_set).
--    Request: "The agent has answered the most recent contact on the oldest open
--    urgent ticket. Mark that interaction answered."
--    Path {interactions,-1,answered}: -1 is the last element of the array;
--    create_missing = true adds the "answered" key to that one nested object.
--    Rolled back at the end so reruns (and Parts C/D) see the original data.
-- ----------------------------------------------------------------------------
BEGIN;

SELECT ticket_id, details->'interactions'->-1 AS last_interaction_before
FROM ticket
WHERE ticket_id = (SELECT min(ticket_id) FROM ticket
                   WHERE status = 'OPEN' AND details @> '{"tags": ["urgent"]}');

UPDATE ticket
   SET details = jsonb_set(details, '{interactions,-1,answered}', 'true', true)
 WHERE ticket_id = (SELECT min(ticket_id) FROM ticket
                    WHERE status = 'OPEN' AND details @> '{"tags": ["urgent"]}')
RETURNING ticket_id, details->'interactions'->-1 AS last_interaction_after;

ROLLBACK;


-- ----------------------------------------------------------------------------
-- 6. EXPLAIN for the containment query (2). Did the planner use the GIN index?
--    6a: the plan the planner picks on its own.
--    6b: the same query with index scans turned off, so the plan shows what a
--        sequential scan would cost; comparing the two costs explains 6a's choice.
--    6c: the same query against a jsonb_path_ops GIN index instead of the default
--        jsonb_ops one (swapped inside a transaction, then rolled back), to show why
--        6a has to recheck and discard rows.
-- ----------------------------------------------------------------------------
EXPLAIN (ANALYZE, BUFFERS, COSTS)
SELECT ticket_id
FROM ticket
WHERE details @> '{"channel": "phone", "tags": ["urgent"]}';

SET enable_bitmapscan = off;
SET enable_indexscan = off;

EXPLAIN (ANALYZE, BUFFERS, COSTS)
SELECT ticket_id
FROM ticket
WHERE details @> '{"channel": "phone", "tags": ["urgent"]}';

RESET enable_bitmapscan;
RESET enable_indexscan;

BEGIN;

DROP INDEX idx_ticket_details_gin;
CREATE INDEX idx_ticket_details_pathops ON ticket USING gin (details jsonb_path_ops);

EXPLAIN (ANALYZE, BUFFERS, COSTS)
SELECT ticket_id
FROM ticket
WHERE details @> '{"channel": "phone", "tags": ["urgent"]}';

SELECT pg_size_pretty(pg_relation_size('idx_ticket_details_pathops')) AS path_ops_index_size;

ROLLBACK;

-- Size of the table vs the GIN index, for the discussion.
SELECT pg_size_pretty(pg_relation_size('ticket'))                AS table_size,
       pg_size_pretty(pg_relation_size('idx_ticket_details_gin')) AS gin_index_size;
