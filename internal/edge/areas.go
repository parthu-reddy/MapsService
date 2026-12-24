package edge

import (
	"context"
	"crypto/rand"
	"net/http"
	"strconv"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/delivery"
	"mapsservice.local/maps/internal/identity"
	"mapsservice.local/maps/internal/inspection"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/privaterouting"
	"mapsservice.local/maps/internal/relations"
	"mapsservice.local/maps/internal/savedplaces"
	"mapsservice.local/maps/internal/savedroutes"
)

// HandlerWithAreas only mounts explicitly configured private area repositories.
// The current Java identity boundary owns each read and mutation.
func HandlerWithAreas(auth *identity.JavaAdapter, repo *areas.Repository, origin string) http.Handler {
	return HandlerWithAreasAndRoutingSearch(auth, repo, origin, nil)
}

// HandlerWithAreasAndRoutingSearch mounts routing projections only when their
// own capability role and runtime were explicitly configured.
func HandlerWithAreasAndRoutingSearch(auth *identity.JavaAdapter, repo *areas.Repository, origin string, routing *privaterouting.Runtime) http.Handler {
	if auth == nil {
		return Handler()
	}
	if repo == nil {
		return HandlerWithIdentity(auth)
	}
	resolve := func(r *http.Request) access.Identity {
		p, err := auth.Resolve(r)
		if err != nil {
			return nil
		}
		return p
	}
	guarded := auth.GuardWithBodyAdmission(repo.SavedHandler(resolve), areas.AdmitSavedBody)
	mux := http.NewServeMux()
	mux.Handle("/api/v1/areas", guarded)
	mux.Handle("/api/v1/areas/", guarded)
	mux.Handle("GET /api/v1/areas/overlay/{z}/{x}/{y}", auth.Guard(areas.OverlayHandler(*repo, resolve)))
	editor := auth.GuardWithBodyAdmission(areas.EditorHandler(repo.Validator), areas.AdmitEditorBody)
	for _, action := range []string{"import", "validate", "repair"} {
		mux.Handle("/api/v1/area-editor/"+action, editor)
	}
	mountSavedPlaces(mux, auth, repo.Authority, resolve)
	mountAreaMetadata(mux, auth, metadata.SpatialStore{Authority: repo.Authority}, resolve, repo.RecordPublication)
	mountAreaResources(mux, auth, repo.Authority, origin, routing)
	var relationKey [32]byte
	if _, err := rand.Read(relationKey[:]); err == nil {
		if pool, ok := repo.Authority.DB.(*pgxpool.Pool); ok {
			if analyzer, err := relations.New(pool, relationKey[:], true); err == nil {
				mux.Handle("POST /api/v1/spatial/relations", auth.GuardBody(relations.CurrentHandler(analyzer, resolve), relations.ByteLimit))
			}
		}
	}
	clear(relationKey[:])
	mux.Handle("/", HandlerWithIdentity(auth))
	return mux
}

// mountSavedPlaces mounts the owner-only places on the spatial ledger.
func mountSavedPlaces(mux *http.ServeMux, auth *identity.JavaAdapter, store access.Store, resolve func(*http.Request) access.Identity) {
	places := auth.GuardBody(savedplaces.Handler(savedplaces.NewStore(store), resolve), httpapi.ObjectBytes)
	for _, route := range []string{
		"GET /api/v1/places",
		"POST /api/v1/places",
		"GET /api/v1/places/{id}",
		"PUT /api/v1/places/{id}",
		"POST /api/v1/places/{id}/archive",
		"POST /api/v1/places/{id}/restore",
	} {
		mux.Handle(route, places)
	}
}

func mountAreaMetadata(mux *http.ServeMux, auth *identity.JavaAdapter, store metadata.SpatialStore, resolve func(*http.Request) access.Identity, publication bool) {
	notesHandler := metadata.Handler(store, resolve)
	mux.Handle("GET /api/v1/metadata/public/{id}", auth.Wrap(notesHandler))
	notes := auth.GuardBody(notesHandler, metadata.RecordBytes)
	for _, route := range []string{
		"GET /api/v1/metadata/areas/{id}",
		"POST /api/v1/metadata/records",
		"GET /api/v1/metadata/records/{id}",
		"PUT /api/v1/metadata/records/{id}",
		"GET /api/v1/metadata/records/{id}/{revision}",
		"GET /api/v1/metadata/records/{id}/history",
		"POST /api/v1/metadata/records/{id}/withdraw",
		"GET /api/v1/metadata/templates",
		"POST /api/v1/metadata/templates",
		"GET /api/v1/metadata/templates/{id}/{revision}",
		"PUT /api/v1/metadata/templates/{id}",
		"POST /api/v1/metadata/templates/{id}/retire",
	} {
		mux.Handle(route, notes)
	}
	if publication {
		mux.Handle("POST /api/v1/metadata/records/{id}/publish", notes)
	}

	// The bounded synthetic runtime issues process-local cursors. A restart
	// invalidates them and the browser can start a fresh authorized read.
	var key [32]byte
	if _, err := rand.Read(key[:]); err != nil {
		return
	}
	handler, err := inspection.Handler(key[:], resolve, map[string]inspection.Reader{
		"areas": func(ctx context.Context, principal access.Identity, parts []string, at time.Time, after string) (metadata.Enrichment, error) {
			if len(parts) != 2 {
				return metadata.Enrichment{}, metadata.ErrEnrichment
			}
			revision, err := strconv.ParseInt(parts[1], 10, 64)
			if err != nil || revision < 1 || strconv.FormatInt(revision, 10) != parts[1] {
				return metadata.Enrichment{}, metadata.ErrEnrichment
			}
			return store.EnrichPrivateArea(ctx, principal, parts[0], revision, at, after)
		},
	})
	clear(key[:])
	if err == nil {
		mux.Handle("GET /api/v1/inspection/areas/{id}/{revision}", auth.Guard(handler))
	}
}

func mountAreaResources(mux *http.ServeMux, auth *identity.JavaAdapter, store access.Store, origin string, routing *privaterouting.Runtime) {
	handler, err := delivery.New(store, areas.PrivateDelivery{}, func(r *http.Request) (access.Identity, error) {
		return auth.Resolve(r)
	}, origin)
	if err != nil {
		return
	}
	if routing != nil && routing.Authority.DB != nil {
		search := &delivery.RoutingSearch{Store: routing.Authority, SavedRoute: savedroutes.SearchSummary}
		if routing.Roads != nil {
			search.RoadNote = routing.Roads.SearchNoteSummary
		}
		handler.RoutingSearch = search
	}
	handler.CurrentPersonJobs = true
	handler.AuthorizeMutation = auth.AuthorizeMutation
	if auth.MachineExportsEnabled() {
		handler.InitiatingRelay = auth.InitiatingRelay
		handler.ResolveJobInitiator = func(ctx context.Context, ref string) (access.Identity, error) {
			return auth.ResolveJobInitiator(ctx, ref)
		}
		mux.Handle("POST /api/v1/machine/resource-jobs/{id}/execute", auth.WrapMachineExports(handler))
	}
	for _, route := range []string{
		"GET /api/v1/resources",
		"GET /api/v1/search/resources",
		"GET /api/v1/resources/{id}",
		"GET /api/v1/resources/{id}/history",
		"GET /api/v1/resources/{id}/export",
		"GET /api/v1/resources/{id}/tiles/{z}/{x}/{y}",
		"GET /api/v1/resource-jobs",
		"GET /api/v1/resource-jobs/{id}",
		"GET /api/v1/resource-jobs/{id}/download",
	} {
		mux.Handle(route, auth.Guard(handler))
	}
	mux.Handle("POST /api/v1/resource-grants/{kind}/{id}", auth.GuardBody(handler, httpapi.ObjectBytes))
	mux.Handle("POST /api/v1/resources/{id}/export-jobs", auth.GuardBody(handler, httpapi.EmptyBodyBytes))
	mux.Handle("POST /api/v1/resource-jobs/{id}/execute", auth.GuardBody(handler, httpapi.EmptyBodyBytes))
}
