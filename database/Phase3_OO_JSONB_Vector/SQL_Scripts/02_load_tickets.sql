-- ============================================================================
-- Phase 3 · load the generated tickets (run after 01, before 03_load_embeddings).
-- Expects tickets.csv from Embeddings/generate_tickets.py in the current directory.
-- Empty fields become NULL; the embedding column loads empty (NULL) and is filled
-- later by 03_load_embeddings.sql.
-- ============================================================================

\copy ticket (ticket_type, customer_id, status, subject, body, details, opened_at, resolved_at, disputed_amount, invoice_ref, affected_site_id, outage_cause, meter_id, reading_issue, embedding) FROM 'tickets.csv' WITH (FORMAT csv, HEADER true, NULL '')

-- sanity: counts by type, and every row has the body we will embed
SELECT ticket_type, count(*) FROM ticket GROUP BY ticket_type ORDER BY ticket_type;
SELECT count(*) AS total, count(*) FILTER (WHERE body <> '') AS with_body FROM ticket;
