-- Query 3: Active contracts whose covered sites logged no readings in the last 30 days
-- Category: nested / anti-join
--
-- Business question: which active contracts have gone quiet (no recent meter data)? A data-gap
-- or churn signal.
--
-- Tables/columns: contract (status='ACTIVE') -> contract_site -> site -> meter -> meter_reading.
-- Technique hint: NOT EXISTS (correlated subquery) against meter_reading in the last 30 days, or
--                 a LEFT JOIN ... WHERE mr IS NULL anti-join. Mind open contract_site periods
--                 (end_date IS NULL).
--
SELECT
    c.contract_id,
    c.contract_number,
    c.start_date
FROM contract c
WHERE c.contract_status = 'ACTIVE'
  AND NOT EXISTS (
        SELECT 1
        FROM contract_site   cs
        JOIN meter           m  ON m.site_id   = cs.site_id
        JOIN meter_reading   mr ON mr.meter_id = m.meter_id
        WHERE cs.contract_id = c.contract_id
          AND mr.reading_ts >= (SELECT max(reading_ts) - INTERVAL '30 days' FROM meter_reading)
  )
ORDER BY c.contract_id;
