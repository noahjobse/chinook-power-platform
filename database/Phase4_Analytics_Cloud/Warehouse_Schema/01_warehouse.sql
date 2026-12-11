-- ============================================================================
-- Phase 4 · Warehouse schema (owner: Altesse). Star schema in schema "warehouse".
--
-- GRAIN: one row in warehouse.fact_site_day per site per UTC calendar day on which the
--        site was covered by a contract and had at least one meter reading.
--
-- Measures (all NUMERIC, never float): consumption_mwh, revenue, wholesale_cost,
-- gross_margin, plus reading_count (hours of data behind the row, 24 for a complete day).
-- Margin rules are query #5's (Phase2_Implementation/Query_Portfolio/05_gross_margin_per_site_month.sql):
--   FIXED    revenue rate = price_per_mwh
--   FLOATING revenue rate = clamp(wholesale + adder, floor, cap)
--   wholesale = constant $50/MWh (AESO pool price not ingested), cost = consumption * wholesale.
-- Money measures keep 8 decimal places, so summing days to a month reproduces query #5 exactly
-- after rounding (no rounding drift from rounding each day to cents).
--
-- Dimensions and hierarchies:
--   dim_date       day -> month -> quarter -> year   (and day -> ISO week; season)
--   dim_site       site -> city -> province;  site -> customer -> customer type
--   dim_segment    segment (load-profile class: RES, SML_COMM)
--   dim_rate_plan  rate plan -> plan type (FIXED / FLOATING), with its pricing terms
--
-- Rerunnable: drops and recreates the schema's tables. The ETL (ETL/02_etl.sql) truncates and
-- reloads them. Each column's source is recorded with COMMENT ON (see \d+ warehouse.<table>).
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS warehouse;

DROP TABLE IF EXISTS warehouse.fact_site_day;
DROP TABLE IF EXISTS warehouse.dim_date;
DROP TABLE IF EXISTS warehouse.dim_site;
DROP TABLE IF EXISTS warehouse.dim_segment;
DROP TABLE IF EXISTS warehouse.dim_rate_plan;

-- ---------------------------------------------------------------------------
-- dim_date: one row per calendar day. Smart key YYYYMMDD (readable, sorts by date).
-- ---------------------------------------------------------------------------
CREATE TABLE warehouse.dim_date (
    date_key      integer  PRIMARY KEY,                    -- 20250131
    full_date     date     NOT NULL UNIQUE,
    day_of_month  smallint NOT NULL CHECK (day_of_month BETWEEN 1 AND 31),
    day_of_week   smallint NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),   -- ISO: 1 = Monday
    day_name      text     NOT NULL,
    is_weekend    boolean  NOT NULL,
    iso_week      smallint NOT NULL CHECK (iso_week BETWEEN 1 AND 53),
    month         smallint NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name    text     NOT NULL,
    quarter       smallint NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    year          smallint NOT NULL,
    season        text     NOT NULL CHECK (season IN ('WINTER','SPRING','SUMMER','FALL')),
    CONSTRAINT dim_date_key_matches_date
        CHECK (date_key = to_char(full_date, 'YYYYMMDD')::integer)
);
COMMENT ON TABLE warehouse.dim_date IS
    'One row per calendar day covering the fact''s date range (generated, not from a source table). '
    'Hierarchy: day -> month -> quarter -> year. Season: WINTER = Dec-Feb, SPRING = Mar-May, '
    'SUMMER = Jun-Aug, FALL = Sep-Nov.';

-- ---------------------------------------------------------------------------
-- dim_segment: load-profile class of a site.
-- ---------------------------------------------------------------------------
CREATE TABLE warehouse.dim_segment (
    segment_key          integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    segment_code         text    NOT NULL UNIQUE,
    segment_description  text    NOT NULL
);
COMMENT ON TABLE warehouse.dim_segment IS 'Source: public.segment (one row per segment).';
COMMENT ON COLUMN warehouse.dim_segment.segment_code IS 'Source: segment.segment_code (natural key).';
COMMENT ON COLUMN warehouse.dim_segment.segment_description IS 'Source: segment.description.';

-- ---------------------------------------------------------------------------
-- dim_rate_plan: the plan that priced the energy, flattened from the supertype/subtype tables.
-- ---------------------------------------------------------------------------
CREATE TABLE warehouse.dim_rate_plan (
    rate_plan_key   integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    rate_plan_id    bigint        NOT NULL UNIQUE,
    plan_name       text          NOT NULL,
    plan_type       text          NOT NULL CHECK (plan_type IN ('FIXED','FLOATING')),
    price_per_mwh   numeric(10,2),                         -- FIXED only
    adder_per_mwh   numeric(10,2),                         -- FLOATING only
    floor_per_mwh   numeric(10,2),                         -- FLOATING, optional collar
    cap_per_mwh     numeric(10,2),                         -- FLOATING, optional collar
    CONSTRAINT dim_rate_plan_terms CHECK (
        (plan_type = 'FIXED'    AND price_per_mwh IS NOT NULL AND adder_per_mwh IS NULL
                                AND floor_per_mwh IS NULL AND cap_per_mwh IS NULL)
     OR (plan_type = 'FLOATING' AND price_per_mwh IS NULL AND adder_per_mwh IS NOT NULL)
    )
);
COMMENT ON TABLE warehouse.dim_rate_plan IS
    'Source: public.rate_plan LEFT JOIN fixed_rate_plan / floating_rate_plan (one row per plan). '
    'Hierarchy: rate plan -> plan type.';
COMMENT ON COLUMN warehouse.dim_rate_plan.rate_plan_id IS 'Source: rate_plan.rate_plan_id (natural key).';
COMMENT ON COLUMN warehouse.dim_rate_plan.price_per_mwh IS 'Source: fixed_rate_plan.price_per_mwh.';
COMMENT ON COLUMN warehouse.dim_rate_plan.adder_per_mwh IS 'Source: floating_rate_plan.adder_per_mwh.';
COMMENT ON COLUMN warehouse.dim_rate_plan.floor_per_mwh IS 'Source: floating_rate_plan.floor_per_mwh.';
COMMENT ON COLUMN warehouse.dim_rate_plan.cap_per_mwh IS 'Source: floating_rate_plan.cap_per_mwh.';

-- ---------------------------------------------------------------------------
-- dim_site: a service point, with its location and its customer (denormalized, star style).
-- ---------------------------------------------------------------------------
CREATE TABLE warehouse.dim_site (
    site_key        integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    site_id         bigint  NOT NULL UNIQUE,
    city            text    NOT NULL,
    province        text    NOT NULL,
    postal_code     text    NOT NULL,
    site_status     text    NOT NULL,
    customer_id     bigint  NOT NULL,
    customer_name   text    NOT NULL,
    customer_type   text    NOT NULL CHECK (customer_type IN ('RESIDENTIAL','COMMERCIAL'))
);
COMMENT ON TABLE warehouse.dim_site IS
    'Source: public.site JOIN customer (one row per site). '
    'Hierarchies: site -> city -> province; site -> customer -> customer type. '
    'Type 1 (current values; history is not kept).';
COMMENT ON COLUMN warehouse.dim_site.site_id IS 'Source: site.site_id (natural key).';
COMMENT ON COLUMN warehouse.dim_site.customer_name IS 'Source: customer.legal_name.';
COMMENT ON COLUMN warehouse.dim_site.customer_type IS 'Source: customer.customer_type.';

-- ---------------------------------------------------------------------------
-- fact_site_day: the grain. One plan and one segment per site-day (contract_site periods
-- start and end on whole dates, read in UTC), so both are attributes of the row, not of the key.
-- ---------------------------------------------------------------------------
CREATE TABLE warehouse.fact_site_day (
    date_key         integer NOT NULL REFERENCES warehouse.dim_date (date_key),
    site_key         integer NOT NULL REFERENCES warehouse.dim_site (site_key),
    segment_key      integer NOT NULL REFERENCES warehouse.dim_segment (segment_key),
    rate_plan_key    integer NOT NULL REFERENCES warehouse.dim_rate_plan (rate_plan_key),
    reading_count    smallint       NOT NULL CHECK (reading_count BETWEEN 1 AND 24),
    consumption_mwh  numeric(14,6)  NOT NULL CHECK (consumption_mwh >= 0),
    revenue          numeric(18,8)  NOT NULL,
    wholesale_cost   numeric(18,8)  NOT NULL CHECK (wholesale_cost >= 0),
    gross_margin     numeric(18,8)  NOT NULL,
    PRIMARY KEY (date_key, site_key),                       -- enforces the grain
    CONSTRAINT fact_margin_is_revenue_minus_cost CHECK (gross_margin = revenue - wholesale_cost)
);
COMMENT ON TABLE warehouse.fact_site_day IS
    'Grain: one row per site per UTC day with covered readings. Source: meter_reading -> meter -> '
    'site -> contract_site (period containing the reading''s UTC date) -> contract -> rate_plan. '
    'Margin rules and $50/MWh wholesale from query #5.';
COMMENT ON COLUMN warehouse.fact_site_day.reading_count IS 'Hourly readings summed into the row (24 = complete day).';
COMMENT ON COLUMN warehouse.fact_site_day.consumption_mwh IS 'SUM(meter_reading.consumption_mwh) for the site and day.';
COMMENT ON COLUMN warehouse.fact_site_day.revenue IS 'SUM(consumption_mwh * billed rate); billed rate per query #5.';
COMMENT ON COLUMN warehouse.fact_site_day.wholesale_cost IS 'SUM(consumption_mwh * 50.00).';
COMMENT ON COLUMN warehouse.fact_site_day.gross_margin IS 'revenue - wholesale_cost.';

-- Join and filter paths the dashboard uses (date_key range scans use the primary key).
CREATE INDEX idx_fact_site_day_site      ON warehouse.fact_site_day (site_key);
CREATE INDEX idx_fact_site_day_rate_plan ON warehouse.fact_site_day (rate_plan_key);
CREATE INDEX idx_fact_site_day_segment   ON warehouse.fact_site_day (segment_key);
