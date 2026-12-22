.DEFAULT_GOAL := help
VARIANTS ?= vulnerable hardened

help: ## List targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-10s %s\n", $$1, $$2}'

build: ## Build the image variants (vulnerable, hardened)
	@for v in $(VARIANTS); do docker build -f docker/Dockerfile.$$v -t csl:$$v . || exit 1; done

build-dhi: ## Build the Docker Hardened Images variant (needs docker login)
	docker build -f docker/Dockerfile.dhi -t csl:dhi .

test: ## Run the app's unit tests
	cd app && python -m pytest -q

scan: ## Scan all variants with Trivy and Grype, write reports/comparison.md
	VARIANTS="$(VARIANTS)" bash scripts/scan_all.sh

up: ## Run both variants side by side (8001 vulnerable, 8002 hardened)
	docker compose -p csl-vulnerable -f deploy/compose.vulnerable.yml up -d
	docker compose -p csl-hardened -f deploy/compose.hardened.yml up -d

prove: ## Show what runtime hardening blocks
	bash scripts/prove_runtime.sh

bench: ## Audit running containers with Docker Bench for Security
	bash scripts/bench.sh

down: ## Stop both variants
	-docker compose -p csl-vulnerable -f deploy/compose.vulnerable.yml down
	-docker compose -p csl-hardened -f deploy/compose.hardened.yml down

pin: ## Pin the hardened base image to its current digest
	@digest=$$(docker buildx imagetools inspect python:3.12-slim --format '{{json .Manifest.Digest}}' | tr -d '"'); \
	sed -i "s|^ARG PYTHON_IMAGE=.*|ARG PYTHON_IMAGE=python:3.12-slim@$$digest|" docker/Dockerfile.hardened; \
	grep '^ARG PYTHON_IMAGE' docker/Dockerfile.hardened

demo: build scan up prove ## Whole story: build, scan, run, prove

.PHONY: help build build-dhi test scan up prove bench down pin demo
