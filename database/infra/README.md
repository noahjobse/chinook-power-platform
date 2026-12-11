# `infra/` — Deployment (STUB)

Owner: **Noah**.

Planned scope (per proposal): the full stack defined in Docker Compose and deployed to a cloud
virtual machine (**Microsoft Azure, Canada Central**). Managed services alongside it: Google
BigQuery (warehouse) and Aiven (managed Kafka).

Accounts (team): each member registers their own free AESO API key; Melody owns the Aiven org
(one free Kafka per org, shared), Altesse owns the Google Cloud project (BigQuery), Noah owns the
Azure VM. All three enroll in Azure for Students ($100 credit; verification often fails on the
first attempt, so any member's credit can carry the server).

The root `docker-compose.yml` is the local stack today. Cloud deployment definitions land here.
