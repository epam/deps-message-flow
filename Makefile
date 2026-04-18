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
	docker-compose build

mypy-check:
	@#@ Run typechecking using mypy
	docker-compose run --rm --no-deps -u "$(CURRENT_UID)" pubsub mypy deps_pubsub --ignore-missing-imports

lint:
	@#@ Run linter
	docker-compose run --rm --no-deps -u "$(CURRENT_UID)" pubsub flake8 deps_pubsub

format:
	docker-compose run --rm --no-deps -u "$(CURRENT_UID)" pubsub black --exclude 'vendors' -l 120 .
	docker-compose run --rm --no-deps -u "$(CURRENT_UID)" pubsub isort --settings-path /app/setup.cfg .

format-check:
	docker-compose run --rm --no-deps -u "$(CURRENT_UID)" pubsub black --exclude 'vendors' -l 120 --check .
	docker-compose run --rm --no-deps -u "$(CURRENT_UID)" pubsub isort --settings-path /app/setup.cfg --check-only .


copyright-headers:
	@#@ Add copyright headers to all project sourse code files
	docker-compose run --rm pubsub licenseheaders --dir . --tmpl /.copyright.tmpl --current-year


tests-unit:
	docker-compose -f docker-compose.yml run --rm --no-deps pubsub pytest -vv -x tests/unit

tests-integration:
	docker-compose -f docker-compose.yml rm -f
	docker-compose -f docker-compose.yml up -d test-rabbitmq test-database zookeeper kafka
	docker-compose -f docker-compose.yml run --rm migrator update
	docker-compose -f docker-compose.yml run --rm -u "$(CURRENT_UID)" pubsub pytest -s -vv -x tests/integration
	docker-compose -f docker-compose.yml down
	docker-compose -f docker-compose.yml rm -f

tests: | tests-unit tests-integration

shell:
	@#@ Open poetry shell
	docker-compose run --rm pubsub bash

ci: | prereq format-check lint mypy-check tests
	@#@ Run CI checks
	@echo "Done"

clean:
	@#@ Clean junk files
	find . -name \*.pyc -delete
	find . -name __pycache__ -exec rm -rf {} \;
	rm -rf *.egg-info
