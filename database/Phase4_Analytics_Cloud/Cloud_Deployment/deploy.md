# Deploy to Neon (owner: Noah)

- Region and plan: AWS US West 2 (Oregon), free plan, PostgreSQL 18.7
- Database size and compute used (from the Neon console): 39 MB; 0.25 to 2 CU autoscaling
- Performance observation: warm count(*) on fact_site_day about 60 ms; the compute scales to zero when idle, so the first query after idle is slower (not timed)
- Commands used (no connection strings): `bash Phase4_Analytics_Cloud/Cloud_Deployment/load_to_neon.sh` (local build and checks, then `pg_dump -n warehouse --no-owner --no-privileges` piped to `psql` on Neon, then `check_query.sql`); backup and restore with pgAdmin (custom format)
- Architecture diagram: see report section 4.2 (Mermaid)
