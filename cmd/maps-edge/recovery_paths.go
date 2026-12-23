package main

import (
	"net/http"
	"strings"

	"mapsservice.local/maps/internal/recoveryfence"
)

// recoveryScopes are every scope a recovering edge fences.
var recoveryScopes = []recoveryfence.Scope{recoveryfence.Areas, recoveryfence.Roads, recoveryfence.Controls, recoveryfence.Jobs}

var all = recoveryScopes

// recoveryPublic is served while fenced: identity, release capability documents
// and public immutable terrain. None of these returns a private or
// policy-dependent representation.
func recoveryPublic(path string) bool {
	switch path {
	case "/api/v1/capabilities", "/api/v1/routes/capabilities", "/api/v1/routes/analyses/capabilities":
		return true
	}
	for _, prefix := range []string{"/api/v1/auth/", "/api/v1/maps-session/", "/terrain/"} {
		if strings.HasPrefix(path, prefix) {
			return true
		}
	}
	return false
}

// recoveryScopesFor names the scopes a path's response depends on. An unknown
// path depends on all of them: a new route is fenced until it is classified.
func recoveryScopesFor(path string) []recoveryfence.Scope {
	for _, rule := range []struct {
		prefixes []string
		scopes   []recoveryfence.Scope
	}{
		{[]string{"/api/v1/areas", "/api/v1/places", "/api/v1/area-editor/", "/api/v1/spatial/", "/api/v1/metadata/"}, []recoveryfence.Scope{recoveryfence.Areas}},
		{[]string{"/api/v1/roads/", "/api/v1/road-metadata/", "/api/v1/saved-routes", "/api/v1/inspection/"}, []recoveryfence.Scope{recoveryfence.Roads}},
		// Route answers depend on current typed controls.
		{[]string{"/api/v1/routes/", "/api/v1/editor-routes/"}, []recoveryfence.Scope{recoveryfence.Controls}},
	} {
		for _, prefix := range rule.prefixes {
			if strings.HasPrefix(path, prefix) {
				return rule.scopes
			}
		}
	}
	// Search, delivery, grants, jobs and anything unclassified span both ledgers.
	return all
}

// recovering fences next for a restored process: protected responses answer
// 503 RECOVERY_SECURITY_FENCED until the fence opens each scope they depend
// on. Readiness and health stay on the server's own listener.
func recovering(next http.Handler, f *recoveryfence.Fence) http.Handler {
	fenced := map[string]http.Handler{}
	for _, scopes := range [][]recoveryfence.Scope{{recoveryfence.Areas}, {recoveryfence.Roads}, {recoveryfence.Controls}, all} {
		fenced[scopeKey(scopes)] = f.Covering(scopes, next)
	}
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if recoveryPublic(r.URL.Path) {
			next.ServeHTTP(w, r)
			return
		}
		fenced[scopeKey(recoveryScopesFor(r.URL.Path))].ServeHTTP(w, r)
	})
}

func scopeKey(scopes []recoveryfence.Scope) string {
	b := strings.Builder{}
	for _, s := range scopes {
		b.WriteString(s.String())
		b.WriteByte(',')
	}
	return b.String()
}
