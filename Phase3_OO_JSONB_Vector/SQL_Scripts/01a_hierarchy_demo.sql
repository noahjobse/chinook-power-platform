-- ============================================================================
-- Phase 3 · Part A — demonstrations of the hierarchy built in 01 (for the report).
-- Run after 01 + 02. Changes are made inside a transaction and rolled back, so the
-- data Parts B-D use is unchanged. Output: Query_Results/01a_hierarchy_demo_output.txt
-- ============================================================================

-- INHERITANCE: every subtype shares the superclass columns; each subtype fills only its own.
SELECT ticket_type,
       count(*)                         AS tickets,
       count(disputed_amount)           AS has_disputed_amount,
       count(affected_site_id)          AS has_affected_site,
       count(meter_id)                  AS has_meter,
       count(body)                      AS has_body
FROM ticket
GROUP BY ticket_type
ORDER BY ticket_type;

-- POLYMORPHISM: one operation, ticket_priority(t), computed differently per subclass.
SELECT ticket_type, priority, count(*) AS tickets
FROM ticket_triage
GROUP BY ticket_type, priority
ORDER BY ticket_type, priority;

-- One example of each type side by side, with the field that drives its priority.
SELECT DISTINCT ON (t.ticket_type)
       t.ticket_id, t.ticket_type,
       coalesce(t.disputed_amount::text, t.outage_cause, t.reading_issue) AS subtype_field,
       ticket_priority(t) AS priority
FROM ticket t
ORDER BY t.ticket_type, t.ticket_id;

-- ENCAPSULATION + business rules enforced inside the database.
BEGIN;

-- A subtype may not carry another subtype's fields: an OUTAGE with a disputed amount fails.
DO $$
BEGIN
    INSERT INTO ticket (ticket_type, customer_id, subject, body, details, opened_at,
                        affected_site_id, disputed_amount)
    SELECT 'OUTAGE', s.customer_id, 'test', 'test', '{"channel":"web","tags":[],"interactions":[{"seq":1,"by":"customer"}]}',
           now(), s.site_id, 10
    FROM site s LIMIT 1;
    RAISE NOTICE 'UNEXPECTED: insert accepted';
EXCEPTION WHEN check_violation THEN
    RAISE NOTICE 'rejected as expected: %', SQLERRM;
END $$;

-- The resolve_ticket operation + trigger: resolving stamps resolved_at; reopening clears it.
SELECT ticket_id, status, resolved_at IS NOT NULL AS has_resolved_at
FROM resolve_ticket((SELECT min(ticket_id) FROM ticket WHERE status = 'OPEN'));

UPDATE ticket SET status = 'OPEN'
WHERE ticket_id = (SELECT min(ticket_id) FROM ticket WHERE status = 'RESOLVED')
RETURNING ticket_id, status, resolved_at IS NOT NULL AS has_resolved_at;

ROLLBACK;
