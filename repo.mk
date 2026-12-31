# blood_embedder: the contract is that of hero_provider_embedder, the service has a name of its own
# The program is hembed (server/): the server and the command line. The service has the name blood_embedder.
NAME     = hembed
CONTRACT = hero_provider_embedder
override OSCHEMA = scripts/oschema.sh
COMPAT_CMD = python3 compatibility_test/compare.py

##@ blood_embedder
.PHONY: contract clients kernels performance screens test-screens docs-check docs-build
contract: ## Copy the contract again from ../hero_provider_embedder, not the screens: those are ours. Commit it by itself
	@rsync -a --delete --exclude=/oschema --exclude=/happs --exclude=/happs2 --exclude=/oschemas/http ../hero_provider_embedder/services/hero_provider_embedder/ services/hero_provider_embedder/
	@git status --short services

kernels: ## Write lib/tensor/kernels.blood again, after a change of scripts/kernels.py
	@python3 scripts/kernels.py

performance: release ## Rust beside ours: writes target/performance.json
	@python3 performance_test/measure.py

screens: ## happs (for the Rust Navigator) is a copy of happs2: change it there, then this
	@rsync -a --delete services/hero_provider_embedder/happs2/ services/hero_provider_embedder/happs/

test-screens: ## Open every page of the screens, and use them, on the service that runs here
	@diff -r services/hero_provider_embedder/happs2 services/hero_provider_embedder/happs
	@python3 integration_test/screens.py

clients: ## The calls that we make to hero_router and hero_db, from their schemas (only when these changed)
	@python3 ../blood_lib/scripts/calls.py server/clients/secrets.blood embedder.router_secrets hero_router/services/hero_router/oschemas hero_router secrets:secret_get_by_key,secret_query,secret_exists,secret_set
	@python3 ../blood_lib/scripts/calls.py server/clients/kvs.blood embedder.hero_db hero_db/services/hero_db/oschemas hero_db kvs:database_create,stream_add,stream_trim,redis_hincrby,redis_expire,redis_hgetall

HDOCS ?= $(HOME)/hero/bin/hdocs

docs-check: ## Verify manual chapter order and links
	@$(HDOCS) check docs/blood_embedder_manual

docs-build: ## Build the Blood Embedder Manual (PDF + ebook) with strict checks
	@$(HDOCS) build docs/blood_embedder_manual --strict
