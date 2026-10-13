-- migrate:up

-- Phase 2 OO/JSONB mapping: a document representation of CONTRACT.
-- Each row stores one contract as a single JSONB document that embeds its rate_plan (a nested
-- object) and the sites it covers (an array) -- the object-oriented / API-shaped view of the
-- same entity the relational tables hold normally. The relational tables remain the AUTHORITATIVE
-- copy; this table is a derived, denormalized projection, rebuilt from them.
-- Rationale: docs/decisions.md (D16).
--
-- The table + its GIN index are infrastructure (scaffolded). The populate statement (building the
-- JSON) and the read-inside-JSON query are the consequential SQL and live in
-- Phase2_Implementation/OO_JSONB_Mapping/, hand-written.
CREATE TABLE contract_document (
    contract_id BIGINT PRIMARY KEY REFERENCES contract(contract_id) ON DELETE CASCADE,
    doc         JSONB NOT NULL,
    built_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- GIN index so a read can look inside the document efficiently
-- (e.g. containment: doc @> '{"rate_plan":{"type":"FLOATING"}}').
CREATE INDEX idx_contract_document_doc ON contract_document USING gin (doc);

-- migrate:down
DROP TABLE contract_document;
