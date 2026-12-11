-- Read inside the JSON document two ways.

-- Read 1: nested-object extraction.
-- FLOATING plans that carry a price cap: pull cap_per_mwh out of the embedded rate_plan object
-- and count the covered sites from the array, without touching the relational tables.
SELECT
    contract_id,
    doc->>'contract_number'          AS contract_number,
    doc->'rate_plan'->>'cap_per_mwh' AS cap_per_mwh,
    jsonb_array_length(doc->'sites') AS n_sites
FROM contract_document
WHERE doc->'rate_plan'->>'type' = 'FLOATING'
  AND doc->'rate_plan' ? 'cap_per_mwh'
ORDER BY (doc->'rate_plan'->>'cap_per_mwh')::numeric
LIMIT 20;

-- Read 2: containment (@>), served by the GIN index on doc.
-- Find the contract whose covered-sites array includes a given site (here site_id = 1).
SELECT
    contract_id,
    doc->>'contract_number' AS contract_number,
    jsonb_array_length(doc->'sites') AS n_sites
FROM contract_document
WHERE doc @> '{"sites": [{"site_id": 1}]}'::jsonb;
