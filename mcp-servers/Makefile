.PHONY: test test-postgres test-vault test-obsidian test-chrome

test: test-postgres test-vault test-obsidian test-chrome

# Integration tests run only when DATABASE_URL points at a seeded demo_shop (see postgres-mcp/README.md).
test-postgres:
	cd postgres-mcp && python -m pip install -q -e '.[dev]' && python -m pytest -q

test-vault:
	cd obsidian-vault-retrieval && python -m pip install -q -e '.[dev,mcp]' && python -m pytest -q

test-obsidian:
	cd obsidian-mcp && python -m pip install -q -r requirements.txt -r requirements-dev.txt && python -m pytest -q

test-chrome:
	cd chrome-bridge/server && npm ci && npm test
