-- Query 9: Stored procedure -- sign a contract and its site links atomically
-- Category: stored procedure + transaction
--
-- Business question: signing a contract must insert the contract row AND its contract_site
-- coverage rows together, or not at all (no half-written contract).
--
-- Tables/columns: INSERT into contract (contract_number, rate_plan_id, start_date, status) and
--                 one contract_site row per covered site.
-- Technique hint: CREATE PROCEDURE sp_sign_contract(number, rate_plan_id, site_ids[], start_date)
--                 doing the inserts in one transaction; the contract_site_no_overlap EXCLUDE
--                 constraint rejects a site already under an active contract, rolling the whole
--                 thing back. Demonstrate both the COMMIT and a ROLLBACK path.
--
CREATE OR REPLACE PROCEDURE sp_sign_contract(
    p_contract_number text,
    p_rate_plan_id    bigint,
    p_site_ids        bigint[],
    p_start_date      date
)
LANGUAGE plpgsql AS $$
DECLARE
    v_contract_id bigint;
    v_site_id     bigint;
BEGIN
    INSERT INTO contract (contract_number, rate_plan_id, start_date, contract_status)
    VALUES (p_contract_number, p_rate_plan_id, p_start_date, 'ACTIVE')
    RETURNING contract_id INTO v_contract_id;

    FOREACH v_site_id IN ARRAY p_site_ids LOOP
        INSERT INTO contract_site (contract_id, site_id, start_date)
        VALUES (v_contract_id, v_site_id, p_start_date);
    END LOOP;
    -- If any site is already under an active contract, the contract_site_no_overlap
    -- EXCLUDE constraint raises here, so the whole CALL rolls back: no orphan contract row.
END;
$$;

-- Demonstration:
--   COMMIT path (free sites):
--     CALL sp_sign_contract('DEMO-TXN-1', <rate_plan_id>, ARRAY[<free_site_id>]::bigint[], DATE '2026-01-01');
--   ROLLBACK path (a site already under an active contract):
--     CALL sp_sign_contract('DEMO-TXN-2', <rate_plan_id>, ARRAY[<taken_site_id>]::bigint[], DATE '2026-01-01');
--     -> ERROR: conflicting key value violates exclusion constraint "contract_site_no_overlap";
--        the contract row inserted first is rolled back with it.
