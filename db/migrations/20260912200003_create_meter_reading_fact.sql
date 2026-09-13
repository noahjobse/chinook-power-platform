-- migrate:up

-- Interval consumption fact: one row per meter per hour. This is the large table that gives
-- the PostgreSQL arm of the three-engine performance study something real to benchmark.
-- Partitioned monthly by time so the physical-design study (partition pruning, BRIN, matviews)
-- has a surface to work on. Consumption is NUMERIC, never floating point.
CREATE TABLE meter_reading (
    meter_id        BIGINT NOT NULL REFERENCES meter(meter_id),
    reading_ts      TIMESTAMPTZ NOT NULL,
    consumption_mwh NUMERIC(12,6) NOT NULL CHECK (consumption_mwh >= 0),
    PRIMARY KEY (meter_id, reading_ts)
) PARTITION BY RANGE (reading_ts);

-- BRIN on the time key: tiny footprint, ideal for append-only time-ordered data.
-- Declared on the parent; PostgreSQL cascades it to every partition.
CREATE INDEX idx_meter_reading_ts ON meter_reading USING BRIN (reading_ts);

-- Monthly partitions covering the 5-year backfill window plus headroom.
DO $$
DECLARE
    m         DATE := DATE '2021-01-01';
    end_month DATE := DATE '2027-01-01';
    part_name TEXT;
BEGIN
    WHILE m < end_month LOOP
        part_name := format('meter_reading_%s', to_char(m, 'YYYY_MM'));
        EXECUTE format(
            'CREATE TABLE %I PARTITION OF meter_reading FOR VALUES FROM (%L) TO (%L)',
            part_name, m::timestamptz, (m + INTERVAL '1 month')::timestamptz
        );
        m := (m + INTERVAL '1 month')::date;
    END LOOP;
END $$;

-- migrate:down
DROP TABLE meter_reading;
