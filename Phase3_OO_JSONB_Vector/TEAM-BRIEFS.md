# Phase 3 team briefs

Due **Nov 18, 11:59 PM**. The repo scaffold, the ticket generator and the embeddings script are
in place. Noah hand-writes the schema/hierarchy (01), the Part D query (06) and the design plan,
and sets up the data. Then:

## Altesse — Part C (vector search), file `SQL_Scripts/05_vector_queries.sql`

You own the embedding pipeline + the vector evaluation (same half you did on CA3).
1. After Noah loads the schema + tickets, run
   `python Embeddings/make_embeddings.py --in tickets.csv` and load `03_load_embeddings.sql`.
2. Build the HNSW index (cosine) if 01 didn't.
3. Write the five natural-language searches + **precision@5** each + the average (embed each query
   phrase with the same model; a small pre-embedded `search_phrases` table is the easy way).
4. One vector + filter query (with EXPLAIN + row count), one hybrid full-text+vector vs
   vector-only, and one with/without-index top-10 comparison.
5. Put every output in `Query_Results/` and fill the evaluation table for the report.

## Melody — Part B (JSONB) + the technical report, files `SQL_Scripts/04_jsonb_queries.sql` + `Technical_Report/`

1. Part B: the validating CHECK on `details`, a containment `@>`, a `jsonb_path_query`, an
   array→rows + JOIN, a `jsonb_set` update, and the EXPLAIN on the containment query (did it use
   the GIN index?). Outputs to `Query_Results/`.
2. The **technical report** (3-5 pages): environment overview, the two diagrams + design summary,
   query samples/outputs for each part, the precision@5 + with/without-index table (from Altesse),
   a short performance + "when is each structure the wrong choice" discussion, challenges, and the
   **contribution table** (all three members, task-based).
3. The two **diagrams** (`Diagrams/`): the UML class diagram (from Noah's hierarchy) and the data
   pipeline (source → clean → embed → load → index → query; show where JSONB enters).

## Noah — foundation (hand-written)
- `SQL_Scripts/01_ticket_hierarchy.sql` (table + CHECKs + polymorphic view + encapsulation +
  business-rule trigger), `02_load_tickets.sql` (the \copy), `06_combined_query.sql` (Part D),
  `Design_Plan/design_plan.md`, and generating + loading the ticket data.
