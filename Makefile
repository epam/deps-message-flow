.PHONY: mypy-check lint format format-check install
CURRENT_UID := $(shell id -u):$(shell id -g)
install:
	@#@ Install env variables
	cp .env.example .env

.PHONY: prereq
prereq:
	test -f .env || echo >> .env
	docker network create deps-network || true

.PHONY: build
build:
	docker compose build

mypy-check:
	@#@ Run typechecking using mypy
	docker compose run --rm --no-deps -u "$(CURRENT_UID)" message-flow mypy deps_message_flow --ignore-missing-imports

lint:
	@#@ Run linter
	docker compose run --rm --no-deps -u "$(CURRENT_UID)" message-flow flake8 deps_message_flow

format:
	docker compose run --rm --no-deps -u "$(CURRENT_UID)" message-flow black --exclude 'vendors' -l 120 .
	docker compose run --rm --no-deps -u "$(CURRENT_UID)" message-flow isort --settings-path /app/setup.cfg .

format-check:
	docker compose run --rm --no-deps -u "$(CURRENT_UID)" message-flow black --exclude 'vendors' -l 120 --check .
	docker compose run --rm --no-deps -u "$(CURRENT_UID)" message-flow isort --settings-path /app/setup.cfg --check-only .

tests-unit:
	docker compose -f docker-compose.yml run --rm --no-deps message-flow pytest -vv -x tests/unit

tests-integration:
	docker compose -f docker-compose.yml rm -f
	docker compose -f docker-compose.yml up -d test-rabbitmq test-database kafka
	docker compose -f docker-compose.yml run --rm migrator update
	docker compose -f docker-compose.yml run --rm -u "$(CURRENT_UID)" message-flow pytest -s -vv -x tests/integration
	docker compose -f docker-compose.yml down
	docker compose -f docker-compose.yml rm -f

tests: | tests-unit tests-integration

shell:
	@#@ Open poetry shell
	docker compose run --rm message-flow bash

ci: | prereq format-check lint mypy-check tests
	@#@ Run CI checks
	@echo "Done"

clean:
	@#@ Clean junk files
	find . -name \*.pyc -delete
	find . -name __pycache__ -exec rm -rf {} \;
	rm -rf *.egg-info
