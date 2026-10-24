-- Populate contract_document: one JSONB document per contract, embedding its rate plan (object)
-- and its covered sites (array), built from the authoritative relational tables.
-- Target: contract_document(contract_id, doc jsonb, built_at)  [created by the dbmate migration,
-- with a GIN index on doc]. Re-runnable: ON CONFLICT rebuilds the document in place.

INSERT INTO contract_document (contract_id, doc)
SELECT
    c.contract_id,
    jsonb_build_object(
        'contract_number', c.contract_number,
        'status',          c.contract_status,
        'start_date',      c.start_date,
        'end_date',        c.end_date,
        'rate_plan', jsonb_strip_nulls(jsonb_build_object(
            'rate_plan_id',  rp.rate_plan_id,
            'plan_name',     rp.plan_name,
            'type',          rp.plan_type,
            'price_per_mwh', f.price_per_mwh,    -- set for FIXED, dropped (null) for FLOATING
            'adder_per_mwh', fl.adder_per_mwh,   -- set for FLOATING, dropped for FIXED
            'floor_per_mwh', fl.floor_per_mwh,
            'cap_per_mwh',   fl.cap_per_mwh
        )),
        'sites', COALESCE((
            SELECT jsonb_agg(jsonb_build_object(
                       'site_id',      s.site_id,
                       'segment_code', s.segment_code,
                       'city',         s.city
                   ) ORDER BY s.site_id)
            FROM contract_site cs
            JOIN site s ON s.site_id = cs.site_id
            WHERE cs.contract_id = c.contract_id
        ), '[]'::jsonb)
    )
FROM contract c
JOIN rate_plan rp              ON rp.rate_plan_id = c.rate_plan_id
LEFT JOIN fixed_rate_plan f    ON f.rate_plan_id  = rp.rate_plan_id
LEFT JOIN floating_rate_plan fl ON fl.rate_plan_id = rp.rate_plan_id
ON CONFLICT (contract_id) DO UPDATE
    SET doc = EXCLUDED.doc, built_at = now();
