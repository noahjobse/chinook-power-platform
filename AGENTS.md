# Agent instructions

This project's working agreement for AI tools (Claude Code and any other agents) lives in
[CLAUDE.md](CLAUDE.md). Read it before contributing.

**Summary:** humans hand-write the consequential code (schema, pipelines, API, frontend, infra);
agents scaffold and own the tests + CI. Money/volumes are `NUMERIC`; schema changes go through
dbmate migrations; never hand-edit `db/schema.sql`.
