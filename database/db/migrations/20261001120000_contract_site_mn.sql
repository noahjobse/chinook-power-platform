-- migrate:up

-- Phase 1 modelling change: CONTRACT <-> SITE becomes MANY-TO-MANY.
-- A single (portfolio) contract can cover many sites; a site appears in many
-- contracts over time. Replaces the old 1:M contract.site_id link.
-- Rationale: docs/decisions.md (D14) + docs/normalization-rationale.md.
--
-- INFRA (mine): btree_gist lets the EXCLUDE below combine site_id = with a range && test.
CREATE EXTENSION IF NOT EXISTS btree_gist;


-- ---------------------------------------------------------------------------
-- 1 of 3 -- the associative table
-- ---------------------------------------------------------------------------
CREATE TABLE contract_site (
    -- Col. 1: 'contract_id' type=BIGINT (matches contract.contract_id type), not nullable, FK to 'contract' contract_id column, cascade delete if contract is deleted
    contract_id BIGINT NOT NULL REFERENCES contract(contract_id) ON DELETE CASCADE,
    -- Col. 2 : 'site_id' type=BIGINT (matches site.site_id type), not nullable, FK to 'site' site_id column, block delete so site cannot be deleted, silently wiping ? data
    site_id BIGINT NOT NULL REFERENCES site(site_id) ON DELETE RESTRICT,
    -- Col. 3: 'start_date' type=DATE, not nullable, first day this site is covered by this contract
    start_date DATE NOT NULL,
    -- Col. 4: 'end_date' type=DATE, nullable, EXCLUSIVE end (first day no longer covered); NULL = open-ended
    end_date DATE,
    -- Col. 5: 'created_at' type=TIMESTAMPTZ, not nullable, auto-set to now() when the row is inserted
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- Primary key: composite (contract_id, site_id, start_date) -- a site can re-join the same contract in a later period, so start_date is part of the identity
    PRIMARY KEY (contract_id, site_id, start_date),
    -- Check: end_date must be after start_date; strict '>' because end_date is exclusive (no zero-length periods)
    CONSTRAINT contract_site_date_order CHECK (end_date IS NULL OR end_date > start_date)
);


-- ---------------------------------------------------------------------------
-- 2 of 3 -- BR1 overlap guard (INFRA, finalized for you: half-open [) per Decision 2)
-- ---------------------------------------------------------------------------
-- "One active contract per site at a time": no two rows for the same site whose
-- half-open [start, end) periods overlap. Open-ended periods run to 'infinity'.
ALTER TABLE contract_site
    ADD CONSTRAINT contract_site_no_overlap
    EXCLUDE USING gist (
        site_id WITH =,
        daterange(start_date, COALESCE(end_date, 'infinity'::date), '[)') WITH &&
    );
-- No status exemption: cancelling/ending a contract means closing its contract_site
-- periods (set end_date). Closed periods then can't overlap a new one. App-level rule,
-- same spirit as D11. Note it in docs.


-- ---------------------------------------------------------------------------
-- 3 of 3 -- indexes + retire the old single-site link
-- ---------------------------------------------------------------------------
-- Index: look up a site's contracts (join path site -> contract_site)
CREATE INDEX idx_contract_site_site ON contract_site(site_id);
-- Index: look up a contract's sites (join path contract -> contract_site)
CREATE INDEX idx_contract_site_contract ON contract_site(contract_id);
-- Retire the old 1:M link now that contract_site carries it. DROP COLUMN also auto-drops the
-- old idx_contract_site index and the site FK on contract.
-- Derive-customer path is now: contract -> contract_site -> site -> customer.
ALTER TABLE contract DROP COLUMN site_id;


-- migrate:down
-- Reverse in the opposite order. The up dropped contract.site_id (lossy), so this restores the
-- SHAPE only (fine here: rollback, re-migrate, regenerate synthetic data). site_id is re-added
-- NULLABLE because the original values can't be recovered and a NOT NULL add would fail on any
-- existing rows.
ALTER TABLE contract ADD COLUMN site_id BIGINT REFERENCES site(site_id);
CREATE INDEX idx_contract_site ON contract(site_id);
DROP TABLE contract_site;   -- its constraint (contract_site_no_overlap) drops with it
-- btree_gist is left installed; harmless.
