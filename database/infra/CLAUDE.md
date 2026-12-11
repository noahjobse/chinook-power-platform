# infra/ — conventions

Deployment: the full stack on an Azure VM (Canada Central) + managed BigQuery + Aiven Kafka.
Owner: **Noah**. STUB.

## Rules
- Consequential infra (Terraform/compose/cloud config) is hand-written — this is core new-infra
  learning. Claude Code scaffolds + writes checks/tests, doesn't author the infra.
- The root `docker-compose.yml` is the local stack; cloud deployment definitions land here.
- **No secrets in the repo.** Env via `.env` (gitignored) locally; real secrets via the platform.
- Accounts: each member owns their own layer's account (Melody=Aiven, Altesse=Google Cloud,
  Noah=Azure); all enroll in Azure for Students.

See root `CLAUDE.md` and `../docs/decisions.md`.
**Self-maintaining:** update this file automatically whenever an `infra/` convention changes.
