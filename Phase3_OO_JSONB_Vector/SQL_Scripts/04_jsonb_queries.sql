-- ============================================================================
-- Phase 3 · Part B — JSONB (owner: Melody)
-- The details column already holds: {channel, theme, tags[], interactions:[{...}]}
-- Requirements (write each, keep its output in Query_Results/):
--   1. A CHECK constraint on ticket.details that validates the JSON
--      (e.g. require the "channel" key, or that "interactions" is an array).
--      -> add it here as ALTER TABLE ticket ADD CONSTRAINT ...
--   2. Containment query  (@>)        e.g. tickets whose details contain {"tags":["urgent"]}
--   3. JSON path query    (@? / jsonb_path_query)  e.g. tickets with any interaction by an agent
--   4. Array -> rows + JOIN to a relational table  (jsonb_array_elements over interactions,
--      joined to customer)   e.g. count interactions per customer
--   5. Update a nested value (jsonb_set)   e.g. add a tag or flip an interaction field
--   6. EXPLAIN (ANALYZE) on the containment query; say whether the GIN index was used and why.
-- ============================================================================

-- 1. CHECK that validates the JSON:
-- ALTER TABLE ticket ADD CONSTRAINT ticket_details_valid CHECK ( ... );

-- 2. Containment (@>):

-- 3. JSON path (@? or jsonb_path_query):

-- 4. jsonb_array_elements + JOIN:

-- 5. jsonb_set update:

-- 6. EXPLAIN for the containment query (did the planner use idx on details? why / why not):
