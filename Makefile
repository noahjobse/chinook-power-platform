# Chinook Power Data Platform — developer entrypoints.
# Operational database (db/) is the only fully-built layer today.

DC := docker compose

.PHONY: help up down logs psql db-migrate db-rollback db-status db-reset db-new venv test load grafana-setup grafana clean

help: ## Show targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

up: ## Start Postgres (detached)
	$(DC) up -d postgres

down: ## Stop all services (keep data)
	$(DC) down

logs: ## Tail Postgres logs
	$(DC) logs -f postgres

psql: ## Open a psql shell in the Postgres container
	$(DC) exec postgres psql -U $${POSTGRES_USER:-chinook} -d $${POSTGRES_DB:-chinook}

db-migrate: up ## Apply all pending migrations (regenerates db/schema.sql)
	$(DC) run --rm dbmate up

db-rollback: ## Roll back the most recent migration
	$(DC) run --rm dbmate rollback

db-status: ## Show migration status
	$(DC) run --rm dbmate status

db-new: ## Create a new migration: make db-new name=create_x
	$(DC) run --rm dbmate new $(name)

db-reset: ## Drop the volume, recreate, and re-migrate from scratch
	$(DC) down -v
	$(MAKE) db-migrate

venv: ## Create the Python dev virtualenv for tests + generator
	python3 -m venv .venv && ./.venv/bin/pip install -U pip -r db/requirements.txt

test: ## Run the schema/constraint/generator + dashboard test suites (needs a migrated DB)
	./.venv/bin/pytest -v

load: ## Generate + load synthetic data. Override scale: make load SITES=500 YEARS=1
	./.venv/bin/python -m db.synthetic.generate --sites $${SITES:-500} --years $${YEARS:-1}

# psql inside the Postgres container, reading SQL from stdin
PSQL_IN := $(DC) exec -T postgres sh -c 'psql -v ON_ERROR_STOP=1 -q -U "$$POSTGRES_USER" -d "$$POSTGRES_DB" "$$@"' --

grafana-setup: up ## Build dashboard objects + read-only Grafana login (rerun after `make load`)
	$(PSQL_IN) < Phase2_Implementation/Query_Portfolio/07_view_active_contract_site.sql
	$(PSQL_IN) < grafana/sql/dashboard_objects.sql
	$(PSQL_IN) -v reader_password="$${GRAFANA_DB_PASSWORD:-grafana_reader}" < grafana/sql/grafana_reader.sql

grafana: up ## Start Grafana with the provisioned dashboards on http://localhost:3000
	$(DC) --profile dashboards up -d grafana

clean: ## Stop services and remove the data volume
	$(DC) down -v
