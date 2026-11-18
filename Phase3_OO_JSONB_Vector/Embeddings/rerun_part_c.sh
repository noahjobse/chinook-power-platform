#!/usr/bin/env bash
# Regenerate the Part C embeddings + load file from the raw ticket text, and rerun the
# vector-search evaluation (05_vector_queries.sql) into Query_Results/.
#
# Prereqs: a pgvector PostgreSQL with the Phase 2 base data loaded, DATABASE_URL set, and the
# Python deps installed (pip install -r Embeddings/requirements.txt).
#
# Usage (from anywhere):
#   export DATABASE_URL=postgresql://chinook:chinook@localhost:5432/chinook
#   Embeddings/rerun_part_c.sh               # re-embed Embeddings/tickets.csv (already loaded)
#   Embeddings/rerun_part_c.sh --regenerate  # also rebuild the ticket table and regenerate the tickets
#
# --regenerate drops and recreates the ticket table (01), so any edits made to tickets are lost.
# Everything is deterministic (fixed seed), so a rerun reproduces the same tickets and results.
set -euo pipefail

: "${DATABASE_URL:?set DATABASE_URL to your pgvector database}"
HERE="$(cd "$(dirname "$0")" && pwd)"       # Embeddings/ (tickets.csv + embeddings.csv live here)
PHASE="$(dirname "$HERE")"
PY="${PYTHON:-python3}"
cd "$HERE"

if [[ "${1:-}" == "--regenerate" ]]; then
    echo "== 01: (re)create the ticket hierarchy"
    psql "$DATABASE_URL" -q -v ON_ERROR_STOP=1 -f "$PHASE/SQL_Scripts/01_ticket_hierarchy.sql"
    echo "== generate 2,500 tickets"
    "$PY" generate_tickets.py --count 2500 --out tickets.csv
    echo "== 02: load the tickets"
    psql "$DATABASE_URL" -q -v ON_ERROR_STOP=1 -f "$PHASE/SQL_Scripts/02_load_tickets.sql"
fi

[[ -f tickets.csv ]] || { echo "tickets.csv not found; run with --regenerate" >&2; exit 1; }

echo "== embed the ticket bodies + search phrases (all-MiniLM-L6-v2, 384 dims)"
"$PY" make_embeddings.py --in tickets.csv --sql-out "$PHASE/SQL_Scripts"

echo "== 03: load the vectors + search phrases"
psql "$DATABASE_URL" -q -v ON_ERROR_STOP=1 -f "$PHASE/SQL_Scripts/03_load_embeddings.sql"

echo "== 05: run the Part C evaluation"
mkdir -p "$PHASE/Query_Results"
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f "$PHASE/SQL_Scripts/05_vector_queries.sql" \
    > "$PHASE/Query_Results/05_vector_queries_output.txt"
grep -A 8 'precision@5 per search' "$PHASE/Query_Results/05_vector_queries_output.txt"
echo "full output: $PHASE/Query_Results/05_vector_queries_output.txt"
