# Restore drill (owner: Noah)

| Item | Value |
|---|---|
| Backup taken (time, tool) | 8:11 PM MST, Dec 9, pgAdmin Backup, custom format |
| What was broken (time) | 8:12 PM: `DROP TABLE warehouse.fact_site_day CASCADE;` |
| Restore finished (time) | 8:13 PM: pgAdmin Restore, Clean before restore (reported "process failed" from harmless already-exists errors) |
| Achieved RPO | 1 minute |
| Rows lost | 0 |
| Achieved RTO | 2 minutes (to verified with the check query, 8:14 PM) |
| Check query matches baseline? | Yes |
