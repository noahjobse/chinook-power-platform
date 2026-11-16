# Phase 3 Design Plan — Chinook Power (owner: Noah)

*1-2 pages. Decisions are locked (below); write the prose + the "why we rejected" arguments.*

## The slice we extend
Customer **support tickets** for Chinook Power: billing, outage and meter issues raised by our
existing customers. New entity `ticket`, linked by `customer_id` (and, per type, `site_id` /
`meter_id`) to the Phase 2 tables.

## 1. Class hierarchy + mapping strategy
- Hierarchy: `ticket` (superclass) → `BILLING` / `OUTAGE` / `METER` (subclasses), each with its
  own attributes (billing: disputed_amount, invoice_ref; outage: affected_site, cause; meter:
  meter_id, reading_issue).
- Strategy chosen: **single-table inheritance** — one `ticket` table, a `ticket_type`
  discriminator, nullable subtype columns, CHECK constraints per type.
- TODO: **why single-table**, and why we rejected the other two:
  - *rejected class-table (CTI):* the subtypes share almost every column (body, embedding,
    details, status, timestamps); splitting a handful of fields into child tables adds joins to
    every Part D query for little integrity gain. (Phase 2 used CTI where subtypes genuinely
    differed — rate_plan price vs adder/floor/cap — so the trade-off was different there.)
  - *rejected concrete-table:* duplicates body/embedding/details across three tables and blocks a
    single query across the whole hierarchy (which Parts C and D need).

## 2. JSONB vs relational
- JSONB: `ticket.details` = `{channel, theme, tags[], interactions:[{seq,by,channel,at}]}`.
  TODO: why these vary per ticket and don't fit fixed columns (the interactions array is
  unbounded and per-ticket; tags are open-ended), while customer/site/meter/type/status/amounts
  stay **relational** because we filter, join and constrain on them.

## 3. What we embed, model, distance, index
- Embed: `ticket.body`. Model: **all-MiniLM-L6-v2 (384-dim)**, free/open. Distance: **cosine**
  (`<=>`), vectors normalized. Index: **HNSW** (`vector_cosine_ops`).
- TODO: one line on why cosine + HNSW (approximate NN, fast top-k at our row count).

## 4. Authoritative copy of each piece of data
- TODO: relational columns are authoritative for identity/money/links; `details` JSONB is
  authoritative for the varying metadata; `embedding` is **derived** from `body` (re-generatable,
  never the source of truth).
