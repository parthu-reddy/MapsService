PYTHON ?= python3

.PHONY: contracts-test contracts-check doctor source-tests technology-tools-test technology-go technology-go-smoke technology-converter technology-postgis-probe technology-fixture-probe technology-editor-typecheck
contracts-test:
	$(PYTHON) tools/run_phase0.py

contracts-check:
	$(PYTHON) tools/check_contracts.py

doctor:
	$(PYTHON) scripts/dev/lifecycle.py doctor

.PHONY: database-test
database-test:
	$(PYTHON) scripts/implementation/probe_database.py

.PHONY: telemetry-test
telemetry-test:
	$(PYTHON) scripts/implementation/probe_telemetry.py

.PHONY: resource-test
resource-test:
	$(PYTHON) scripts/implementation/probe_resource_constraints.py

source-tests:
	$(PYTHON) tools/run_source_tests.py

technology-tools-test:
	$(PYTHON) -m unittest discover -s tests/technology -v

# Deploy-target tooling (docs/deployment/OracleStagingDeployment); contacts no host.
deploy-test:
	$(PYTHON) -m unittest discover -s tests/deploy -v
	$(PYTHON) scripts/deploy/validate_plan.py

technology-go:
	$(PYTHON) scripts/technology/bootstrap_go.py

technology-go-smoke:
	$(PYTHON) scripts/technology/run_go_smoke.py

technology-converter:
	$(PYTHON) -m venv .tools/pyosmium
	.tools/pyosmium/bin/python -m pip install --require-hashes --only-binary=:all: --no-deps --cache-dir .tools/pip-cache -r experiments/P02/requirements-tools-darwin-arm64.lock
	.tools/pyosmium/bin/python -m pip check

technology-postgis-probe:
	$(PYTHON) scripts/technology/run_postgis_probe.py

PLATFORM ?= linux/arm64
technology-fixture-probe:
	$(PYTHON) scripts/technology/run_fixture_probe.py --platform $(PLATFORM)

technology-editor-typecheck:
	npm --prefix experiments/P02 run typecheck

.PHONY: technology-editor-test technology-editor-build technology-editor-preview
technology-editor-test:
	node --test experiments/P02/ring-composition.test.mjs experiments/P02/editor-style.test.mjs experiments/P02/editor-vertices.test.mjs

technology-editor-build:
	$(PYTHON) scripts/technology/build_editor_preview.py

technology-editor-preview:
	$(PYTHON) -u -m http.server 8765 --bind 127.0.0.1 --directory .tools/P02/editor-preview

DEV_NAME ?= local
DEV_PORT ?= 8790
DEV_BASE ?= /
.PHONY: dev-up dev-down migrate fixtures validate dev-status dev-reset lifecycle-test
dev-up:
	$(PYTHON) scripts/dev/lifecycle.py up --name $(DEV_NAME) --port $(DEV_PORT) --base $(DEV_BASE)

dev-down:
	$(PYTHON) scripts/dev/lifecycle.py down --name $(DEV_NAME)

migrate:
	$(PYTHON) scripts/dev/lifecycle.py migrate --name $(DEV_NAME)

fixtures:
	$(PYTHON) scripts/dev/lifecycle.py fixtures --name $(DEV_NAME) --synthetic

validate:
	$(PYTHON) scripts/dev/lifecycle.py validate --name $(DEV_NAME)

dev-status:
	$(PYTHON) scripts/dev/lifecycle.py status --name $(DEV_NAME)

dev-reset:
	$(PYTHON) scripts/dev/lifecycle.py reset --name $(DEV_NAME) --confirm-owner "$(CONFIRM_OWNER)"

lifecycle-test:
	$(PYTHON) scripts/implementation/probe_lifecycle.py

.PHONY: postal-import-test
postal-import-test:
	$(PYTHON) scripts/implementation/probe_postal_import.py

.PHONY: quality-test
quality-test:
	$(PYTHON) scripts/implementation/probe_quality.py

.PHONY: osm-input-test
osm-input-test:
	$(PYTHON) scripts/implementation/probe_osm_inputs.py

.PHONY: ingestion-jobs-test
ingestion-jobs-test:
	$(PYTHON) scripts/implementation/probe_jobs.py

.PHONY: identity-test
identity-test:
	$(PYTHON) scripts/implementation/probe_identity.py

.PHONY: permissions-test
permissions-test:
	$(PYTHON) scripts/implementation/probe_permissions.py

.PHONY: delivery-test
delivery-test:
	$(PYTHON) scripts/implementation/probe_delivery.py

.PHONY: saved-places-test
saved-places-test:
	$(PYTHON) scripts/savedplaces/probe.py

.PHONY: controls-test
controls-test:
	$(PYTHON) scripts/implementation/probe_controls.py

.PHONY: session-recovery-test
session-recovery-test:
	$(PYTHON) scripts/implementation/probe_session_recovery.py

.PHONY: postal-api-test
postal-api-test:
	$(PYTHON) scripts/postal/probe.py

.PHONY: postal-cache-test
postal-cache-test:
	$(PYTHON) scripts/postalcache/probe.py

.PHONY: postal-explorer-test
postal-explorer-test:
	$(PYTHON) scripts/postalexplorer/probe.py

.PHONY: spatial-relations-test
spatial-relations-test:
	$(PYTHON) scripts/relations/probe.py

.PHONY: metadata-test
metadata-test:
	$(PYTHON) scripts/implementation/probe_metadata.py

.PHONY: roads-test
roads-test:
	$(PYTHON) scripts/implementation/probe_roads.py

.PHONY: metadata-editor-test
metadata-editor-test:
	$(PYTHON) scripts/implementation/probe_metadata_editor.py

.PHONY: saved-routes-test
saved-routes-test:
	$(PYTHON) scripts/implementation/probe_saved_routes.py

.PHONY: enrichment-test
enrichment-test:
	$(PYTHON) scripts/implementation/probe_enrichment.py

.PHONY: metadata-corrections-test
metadata-corrections-test:
	$(PYTHON) scripts/implementation/probe_corrections.py

.PHONY: typed-routing-controls-test
typed-routing-controls-test:
	$(PYTHON) scripts/implementation/probe_typed_controls.py

.PHONY: workflows-test
workflows-test:
	$(PYTHON) scripts/workflows/matrix.py

.PHONY: catalogue-test
catalogue-test:
	$(PYTHON) scripts/catalogue/probe.py

.PHONY: compatibility-test
compatibility-test:
	$(PYTHON) scripts/compatibility/unit.py
	$(PYTHON) -m unittest tests/compatibility/test_archive_run.py
	$(PYTHON) scripts/compatibility/matrix.py

.PHONY: releases-test
releases-test:
	$(PYTHON) scripts/releases/probe.py

.PHONY: graph-upgrade-test
graph-upgrade-test:
	python3 scripts/graphupgrade/probe.py

.PHONY: database-upgrade-test
database-upgrade-test:
	python3 scripts/dbupgrade/probe.py

.PHONY: osm-stream-test
osm-stream-test:
	$(PYTHON) scripts/implementation/probe_pbf_stream.py

.PHONY: osm-staging-test
osm-staging-test:
	python3 scripts/implementation/probe_osm_staging.py

.PHONY: engine-jobs-test
engine-jobs-test:
	python3 scripts/implementation/probe_engine_jobs.py

.PHONY: engine-regional-jobs-test
engine-regional-jobs-test:
	python3 scripts/implementation/probe_engine_jobs.py --workload regional

.PHONY: tile-jobs-test
tile-jobs-test:
	python3 scripts/implementation/probe_engine_jobs.py --workload tiles

.PHONY: search-scale-jobs-test
search-scale-jobs-test:
	python3 scripts/implementation/probe_search_scale.py

.PHONY: public-postal-integration-test actual-region-test actual-region-verify
public-postal-integration-test:
	$(PYTHON) scripts/releasecomposition/probe.py --startup
	$(PYTHON) scripts/releasecomposition/probe.py --startup --base /maps-service/

actual-region-test:
	$(PYTHON) scripts/implementation/probe_real_region.py

actual-region-verify:
	$(PYTHON) scripts/implementation/verify_real_region.py --report "$(REGION_REPORT)"

.PHONY: postal-source-test catalogue-upgrade-test
postal-source-test:
	$(PYTHON) scripts/implementation/probe_postal_source.py

catalogue-upgrade-test:
	$(PYTHON) scripts/graphupgrade/probe.py --native-graphs
