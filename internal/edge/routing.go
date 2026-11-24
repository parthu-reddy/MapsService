package edge

import (
	"crypto/rand"
	"net/http"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/identity"
	"mapsservice.local/maps/internal/inspection"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/privaterouting"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routeinspection"
	"mapsservice.local/maps/internal/savedroutes"
)

// HandlerWithRouting composes only configured domains through the same current
// Java decision. The caller retains existing area/session/public composition.
func HandlerWithRouting(auth *identity.JavaAdapter, runtime *privaterouting.Runtime, next http.Handler) http.Handler {
	if next == nil {
		next = HandlerWithIdentity(auth)
	}
	if auth == nil || runtime == nil {
		return next
	}
	resolve := func(r *http.Request) access.Identity {
		p, err := auth.Resolve(r)
		if err != nil {
			return nil
		}
		return p
	}
	mux := http.NewServeMux()
	savedDomain := savedroutes.Handler(runtime.Saved, runtime.Selections, resolve)
	saved := auth.GuardBody(savedDomain, httpapi.ObjectBytes)
	for _, route := range []string{
		"POST /api/v1/saved-routes",
		"GET /api/v1/saved-routes/{id}", "GET /api/v1/saved-routes/{id}/revisions/{revision}",
		"POST /api/v1/saved-routes/{id}/name", "POST /api/v1/saved-routes/{id}/path",
		"POST /api/v1/saved-routes/{id}/archive", "POST /api/v1/saved-routes/{id}/restore",
		"POST /api/v1/saved-routes/{id}/annotations/{note}/remove",
	} {
		mux.Handle(route, saved)
	}
	mux.Handle("POST /api/v1/saved-routes/{id}/annotations", auth.GuardBody(savedDomain, savedroutes.AnnotationBytes))
	readers := map[string]inspection.Reader{"saved-routes": routeinspection.Saved(runtime.Saved)}
	if runtime.Roads != nil {
		readers["road-sections"] = runtime.Roads.PrivateSectionReader()
		sections := auth.GuardBody(roads.Handler(*runtime.Roads, resolve), httpapi.RoadObjectBytes)
		for _, route := range []string{"GET /api/v1/roads/catalog", "GET /api/v1/roads/catalog/{id}", "GET /api/v1/roads/sections/{id}", "POST /api/v1/roads/preview", "POST /api/v1/roads/sections"} {
			mux.Handle(route, sections)
		}
		roadMetadata := auth.GuardBody(roads.MetadataHandler(*runtime.Roads, resolve), metadata.RecordBytes)
		for _, route := range []string{
			"GET /api/v1/road-metadata/sections/{id}", "POST /api/v1/road-metadata/records",
			"GET /api/v1/road-metadata/records/{id}", "GET /api/v1/road-metadata/records/{id}/{revision}", "PUT /api/v1/road-metadata/records/{id}",
			"GET /api/v1/road-metadata/templates", "POST /api/v1/road-metadata/templates",
			"GET /api/v1/road-metadata/templates/{id}/{revision}", "PUT /api/v1/road-metadata/templates/{id}", "POST /api/v1/road-metadata/templates/{id}/retire",
		} {
			mux.Handle(route, roadMetadata)
		}
		if runtime.ReviewedRoadPublication {
			mux.Handle("POST /api/v1/road-metadata/records/{id}/publish", roadMetadata)
			mux.Handle("POST /api/v1/road-metadata/records/{id}/withdraw", roadMetadata)
		}
	}
	if runtime.RoadInspection != nil {
		readers["routes"] = routeinspection.BoundNative(runtime.Selections, *runtime.RoadInspection)
		readers["saved-route-roads"] = routeinspection.BoundSaved(runtime.Saved, *runtime.RoadInspection)
	}
	var key [32]byte
	if _, err := rand.Read(key[:]); err == nil {
		handler, err := inspection.Handler(key[:], resolve, readers)
		if err == nil {
			mux.Handle("GET /api/v1/inspection/saved-routes/{id}/{revision}", auth.Guard(handler))
			if runtime.Roads != nil {
				mux.Handle("GET /api/v1/inspection/road-sections/{id}/{revision}", auth.Guard(handler))
			}
			if runtime.RoadInspection != nil {
				if runtime.ReviewedRoadPublication {
					// The public reader accepts only staged native paths and current published
					// road records. It has no access to a cookie or a private reader.
					public, err := inspection.Handler(key[:], func(*http.Request) access.Identity { return nil },
						map[string]inspection.Reader{"public-routes": readers["routes"]})
					if err == nil {
						mux.Handle("GET /api/v1/inspection/public-routes/{selection}/{alternative}", auth.Wrap(public))
					}
				}
				mux.Handle("GET /api/v1/inspection/routes/{selection}/{alternative}", auth.Guard(handler))
				mux.Handle("GET /api/v1/inspection/saved-route-roads/{id}/{revision}", auth.Guard(handler))
			}
		}
	}
	clear(key[:])
	mux.Handle("/", next)
	return mux
}
