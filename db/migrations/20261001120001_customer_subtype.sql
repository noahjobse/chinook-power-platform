-- migrate:up

-- Phase 1 modelling change: CUSTOMER gains a RESIDENTIAL / COMMERCIAL specialization
-- (class-table inheritance, the same pattern as rate_plan). Total + disjoint: every customer
-- is exactly one subtype. Disjointness is enforced declaratively by the composite
-- (customer_id, customer_type) FK; completeness (every customer has exactly one child row) is
-- left to the loader/app, same accepted gap as rate_plan (see D11).
-- Rationale: docs/decisions.md (D15) + docs/normalization-rationale.md.
-- Assumed attributes (Section 5): commercial customers carry a business number + NAICS industry
-- code; residential customers carry a date of birth + contact phone. Reasonable, type-specific
-- fields chosen to justify the specialization; neither set applies to the other kind.

-- 1) Discriminator on the supertype + the composite UNIQUE the subtype tables FK on.
--    Added with a default ('RESIDENTIAL', the common case) so the ALTER succeeds against an
--    already-loaded customer table and bare inserts stay valid; the generator always sets the
--    real type explicitly. Disjointness is enforced by the composite FK; completeness (every
--    customer has exactly one child row) is the accepted gap, same as rate_plan (D11).
ALTER TABLE customer
    ADD COLUMN customer_type TEXT NOT NULL DEFAULT 'RESIDENTIAL'
        CHECK (customer_type IN ('RESIDENTIAL','COMMERCIAL'));
ALTER TABLE customer ADD CONSTRAINT customer_id_type_uq UNIQUE (customer_id, customer_type);

-- 2) Residential subtype: an individual.
CREATE TABLE residential_customer (
    customer_id   BIGINT PRIMARY KEY,
    customer_type TEXT NOT NULL DEFAULT 'RESIDENTIAL' CHECK (customer_type = 'RESIDENTIAL'),
    date_of_birth DATE,
    contact_phone TEXT,
    FOREIGN KEY (customer_id, customer_type)
        REFERENCES customer (customer_id, customer_type) ON DELETE CASCADE
);

-- 3) Commercial subtype: a business.
CREATE TABLE commercial_customer (
    customer_id     BIGINT PRIMARY KEY,
    customer_type   TEXT NOT NULL DEFAULT 'COMMERCIAL' CHECK (customer_type = 'COMMERCIAL'),
    business_number TEXT NOT NULL UNIQUE,
    industry_code   TEXT,
    FOREIGN KEY (customer_id, customer_type)
        REFERENCES customer (customer_id, customer_type) ON DELETE CASCADE
);

-- migrate:down
DROP TABLE commercial_customer;
DROP TABLE residential_customer;
ALTER TABLE customer DROP CONSTRAINT customer_id_type_uq;
ALTER TABLE customer DROP COLUMN customer_type;
