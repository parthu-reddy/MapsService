#!/usr/bin/env python3
"""Use the existing scoped recorder for the live path/annotation continuation."""
import record as recorder

recorder.CHANGED |= recorder.NEW | {
 'internal/platform/httpapi/http.go','internal/platform/httpapi/controls_test.go',
 'internal/savedroutes/store.go','internal/savedroutes/http.go',
 'internal/savedroutes/http_test.go','internal/savedroutes/native_integration_test.go',
 'docs/development/SAVED-SELECTION.md',
 'scripts/implementation/probe_metadata.py','scripts/implementation/probe_saved_routes.py',
 'scripts/implementation/probe_roads.py','scripts/implementation/probe_metadata_browser.py','scripts/arearevisions/probe.py',
}
recorder.NEW = {'scripts/testing/go_closure.py'}
recorder.NOTE = ('Verified opt-in P10-W04 live explicit selected-path replacement/recalculation and whole/point/segment annotation creation/edit/removal in the owned fixed-principal fixture. Strong route preconditions and exact native calculation-time/alternative/context pins protect each replacement. New path revisions inherit no notes, including identical recalculation; exact old paths and notes remain inspectable under current authority. Raw metadata fields preserve exact decimals/null/false/Unicode. Disconnected committed-reply/cancelled same-command edit recovery and all captured paths/notes/history/receipts survive actual database/process restart with an empty staging store, with independent SQL duplicate counts. Historical-note removal now checks its path pin. Product private handlers remain unmounted; full original/authenticated/source/India/operator/device/production acceptance, independent note ACLs/templates/publication and cross-navigation pending mutation recovery remain open.')
recorder.CONTEXT = ('Scoped continuation of the existing P10-W04 native selection transport and rendered save journey. Exact old bytes, diffs and proofs remain retained. Existing domain/native/HTTP/model/browser tests are extended; the same full 100-cell directions matrix, four selected workflow checks, current owning native/restart and lifecycle-owned complete CI/packaging gates cover the changed closure. Unchanged prerequisites are reused only after every input/artifact/native-binary hash matches. Historical shared browser/scenario outcomes keep their original scope. This neither accepts independently owned P13-W03 tile/search slices nor changes product mounts, migrations, source admission, identity or original scenario outcomes.')
recorder.NEXT = ('Continue P10-W05 / OG22 live native road/route metadata enrichment and inspection composition, using exact P10-W02/P10-W03/P10-W04 maps prerequisites and the current native catalogue/selection bridges. Reuse the existing domain matching/correction implementation; do not reimplement it or infer annotation carry-forward. Read current owner plans/observations, common pitfalls and coverage/reuse/runtime preflight before that next slice. P10-W04 full original/authenticated scenarios, independent annotation ACLs/templates/publication and cross-navigation pending-edit recovery remain open. Keep identity/session and source/language/corpus work deferred; preserve independent P13-W03 evidence, source data/uploads/resources/releases.')

if __name__ == '__main__':
 recorder.main()
