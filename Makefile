# Every command an agent needs (docs/spec/AGENTS.md section 4).
# A target whose source does not exist yet prints "not built yet" and succeeds (TASKS T-1.1).

SHELL := /bin/bash
UV ?= uv
RUN := $(UV) run --frozen
PYTEST := $(RUN) pytest
FR_REPORT := build/fr-results.json
# Local database from tools/localdb.sh unless the environment supplies one (CI does).
TC_DATABASE_URL ?= postgresql+psycopg://tc@localhost:55432/tc
export TC_DATABASE_URL
ifeq ($(origin TC_DATABASE_URL),environment)
DB_READY :=
else
DB_READY := db-up
endif
LAYERS := golden property scenarios integration api

.DEFAULT_GOAL := help
.PHONY: help setup check lint types pytest-all web-unit trace-only test test-fr golden scenario \
        web-test e2e a11y visual dev db-migrate db-reset replay backtest event-study gates openapi \
        trace guard settings schema db-up db-down

help:
	@echo "Targets: setup check test test-fr golden scenario web-test e2e a11y visual dev db-migrate"
	@echo "         db-reset replay backtest event-study gates openapi trace guard (AGENTS.md section 4)"

define not_built
	@echo "$(1): not built yet (docs/spec/TASKS.md: $(2))"
endef

# ------------------------------------------------------------------ setup
setup:
	$(UV) sync --frozen
	@if [ -f web/package.json ]; then cd web && npm ci; else echo "web dependencies: not built yet (T-1.4)"; fi

# ------------------------------------------------------------------ check
check: lint types $(DB_READY) pytest-all web-unit trace-only
	@echo "make check: all stages passed"

lint:
	$(RUN) ruff check src tools tests
	$(RUN) ruff format --check src tools tests
	$(RUN) lint-imports
	$(RUN) python tools/check_literals.py --root .

types:
	$(RUN) mypy

pytest-all:
	@for d in $(LAYERS); do [ -d tests/$$d ] || echo "tests/$$d: not built yet, skipped"; done
	$(PYTEST) -q --fr-report $(FR_REPORT)

web-unit:
	@if [ -f web/package.json ]; then cd web && npm test --silent; else echo "web unit tests: not built yet (T-1.4), skipped"; fi

trace-only:
	$(RUN) python tools/check_traceability.py --spec docs/spec --results $(FR_REPORT)

# ------------------------------------------------------------------ tests
test:
	$(PYTEST) -q $(if $(k),-k "$(k)",)

test-fr:
	@if [ -z "$(fr)" ]; then echo "usage: make test-fr fr=FR-x.y"; exit 2; fi
	$(PYTEST) -q --fr-only $(fr)

golden:
	@if [ -d tests/golden ]; then $(PYTEST) -q tests/golden; else echo "golden: not built yet (T-3.1 onward)"; fi

scenario:
	@if [ -d tests/scenarios ]; then $(PYTEST) -q tests/scenarios $(if $(gs),-k "$(gs)",); \
	 else echo "scenario: not built yet (T-4.4)"; fi

web-test:
	@if [ -f web/package.json ]; then cd web && npm test --silent; else echo "web-test: not built yet (T-1.4)"; fi

e2e:
	$(call not_built,e2e,T-1.5)

a11y:
	$(call not_built,a11y,T-1.5)

visual:
	$(call not_built,visual,T-1.5)

# ------------------------------------------------------------------ running
dev:
	$(call not_built,dev,T-1.5 and T-5.1)

db-up:
	@tools/localdb.sh up

db-down:
	@tools/localdb.sh down

db-migrate: $(DB_READY)
	$(RUN) python -m tc.core.db migrate

db-reset: $(DB_READY)
	$(RUN) python -m tc.core.db reset

replay:
	$(call not_built,replay,T-4.4)

backtest:
	$(call not_built,backtest,T-4.4)

event-study:
	$(call not_built,event-study,T-3.6)

gates:
	$(call not_built,gates,T-4.5)

openapi:
	$(call not_built,openapi,T-1.5 and T-5.5)

# ------------------------------------------------------------------ generated code
settings:
	$(RUN) python tools/gen_settings.py

schema:
	$(RUN) python tools/ddl_from_spec.py

# ------------------------------------------------------------------ guards
trace: $(DB_READY)
	$(PYTEST) -q -m fr --fr-report $(FR_REPORT) || [ $$? -eq 5 ]
	$(RUN) python tools/check_traceability.py --spec docs/spec --results $(FR_REPORT)

guard:
	$(RUN) python tools/check_live_hosts.py --root .
