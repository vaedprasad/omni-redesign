-include .env
export CARTO_API_KEY

PYTHON ?= python3
PORT ?= 8000

.PHONY: build serve verify test lint format snapshot content deploy clean

build: ## Build the site into dist/
	$(PYTHON) -m sitegen

serve: build ## Build, then serve dist/ at http://localhost:$(PORT)
	$(PYTHON) -m http.server $(PORT) --directory dist

verify: build ## Check every built page against the live site's text
	$(PYTHON) -m tools.verify

test: ## Run the test suite
	$(PYTHON) -m pytest

lint: ## Check formatting and lint rules
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .
	npx prettier --check .

format: ## Format Python, JavaScript, CSS and Markdown
	$(PYTHON) -m ruff check --fix .
	$(PYTHON) -m ruff format .
	npx prettier --write .

snapshot: ## Download the live site's pages into .cache/snapshot
	$(PYTHON) -m tools.snapshot

content: ## Rebuild content/ from the snapshot
	$(PYTHON) -m tools.extract
	$(PYTHON) -m tools.layout
	$(PYTHON) -m tools.branch_map

deploy: verify ## Deploy dist/ to Vercel
	cd dist && vercel deploy --prod

clean: ## Remove build output and caches
	rm -rf dist .pytest_cache .ruff_cache
	find . -name __pycache__ -not -path './.venv/*' -prune -exec rm -rf {} +
