-- Query 8: Trigger -- log every contract status change to an audit table
-- Category: triggers
--
-- Business question: keep an append-only history of contract status transitions
-- (ACTIVE -> EXPIRED / CANCELLED) for compliance.
--
-- Tables/columns: new table contract_status_audit(audit_id, contract_id, old_status,
--                 new_status, changed_at); AFTER UPDATE OF contract_status ON contract.
-- Technique hint: CREATE TABLE for the audit log; a plpgsql trigger function that inserts
--                 OLD.contract_status / NEW.contract_status when they differ; CREATE TRIGGER.
--
CREATE TABLE IF NOT EXISTS contract_status_audit (
    audit_id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    contract_id bigint      NOT NULL REFERENCES contract(contract_id),
    old_status  text        NOT NULL,
    new_status  text        NOT NULL,
    changed_at  timestamptz NOT NULL DEFAULT now()
);

CREATE OR REPLACE FUNCTION log_contract_status_change()
RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.contract_status IS DISTINCT FROM OLD.contract_status THEN
        INSERT INTO contract_status_audit (contract_id, old_status, new_status)
        VALUES (OLD.contract_id, OLD.contract_status, NEW.contract_status);
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_contract_status_audit ON contract;
CREATE TRIGGER trg_contract_status_audit
    AFTER UPDATE OF contract_status ON contract
    FOR EACH ROW
    EXECUTE FUNCTION log_contract_status_change();

-- Demonstration (wrapped so it leaves the data unchanged):
-- BEGIN;
--   UPDATE contract SET contract_status = 'CANCELLED'
--    WHERE contract_id = (SELECT contract_id FROM contract WHERE contract_status = 'ACTIVE' LIMIT 1);
--   SELECT * FROM contract_status_audit ORDER BY audit_id DESC LIMIT 1;  -- the logged transition
-- ROLLBACK;
