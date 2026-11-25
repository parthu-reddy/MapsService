package delivery

import (
	"context"
	"errors"
	"net/http"
	"regexp"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

var grantKey = regexp.MustCompile(`^[A-Za-z0-9_-]{16,128}$`)

func (h *Handler) changeGrant(w http.ResponseWriter, r *http.Request, principal access.Identity) {
	if !httpapi.Method(w, r, "POST") || httpapi.RejectQuery(w, r) {
		return
	}
	if principal == nil {
		fail(w, r, access.ErrUnauthenticated)
		return
	}
	if h.AuthorizeMutation == nil || !h.AuthorizeMutation(r) {
		fail(w, r, access.ErrDenied)
		return
	}
	parts := strings.Split(strings.TrimPrefix(r.URL.Path, "/api/v1/resource-grants/"), "/")
	if len(parts) != 2 || !uuid.MatchString(parts[1]) {
		fail(w, r, access.ErrNotFound)
		return
	}
	kind, id := parts[0], parts[1]
	store := h.Store
	// The stored authority kind. "metadata" is a road-metadata record in the routing
	// schema; an area-metadata record is stored as kind "metadata" in the spatial schema,
	// so its route kind is "area_metadata".
	stored := kind
	switch kind {
	case "area":
	case "area_metadata":
		stored = "metadata"
	case "saved_route", "metadata":
		if h.RoutingSearch == nil || h.RoutingSearch.Store.DB == nil {
			fail(w, r, access.ErrNotFound)
			return
		}
		store = h.RoutingSearch.Store
	default:
		fail(w, r, access.ErrNotFound)
		return
	}
	keys := r.Header.Values("Idempotency-Key")
	if len(keys) != 1 || !grantKey.MatchString(keys[0]) {
		malformed(w, r)
		return
	}
	var command struct {
		Action      string   `json:"action"`
		Subject     string   `json:"subject"`
		Revision    int64    `json:"revision"`
		Permissions []string `json:"permissions"`
	}
	if !httpapi.DecodeObject(w, r, &command) {
		return
	}
	if !uuid.MatchString(command.Subject) || command.Revision < 1 ||
		!(command.Action == "grant" && len(command.Permissions) > 0 || command.Action == "revoke" && len(command.Permissions) == 0) {
		malformed(w, r)
		return
	}
	for _, permission := range command.Permissions {
		if permission != "read" && permission != "edit" && permission != "export" {
			malformed(w, r)
			return
		}
	}
	issuer, _, _, _ := principal.Authority()
	started := time.Now()
	receipt, err := store.Mutate(r.Context(), principal, access.Mutation{
		Key: keys[0], Action: command.Action, ID: id, Kind: stored, Expected: command.Revision,
		GranteeIssuer: issuer, GranteeSubject: command.Subject, Permissions: command.Permissions,
		Guard: func(_ context.Context, _ pgx.Tx, resource access.Resource) error {
			if resource.Kind != stored {
				return access.ErrNotFound
			}
			return nil
		},
	}, nil)
	switch {
	case errors.Is(err, access.ErrIdempotencyConflict):
		httpapi.Fail(w, r, 409, "IDEMPOTENCY_CONFLICT", "Use a new key for a different permission change.")
	case errors.Is(err, access.ErrStale):
		httpapi.Fail(w, r, 412, "REVISION_CHANGED", "Read the current resource before changing its permissions.")
	case err != nil:
		if errors.Is(err, access.ErrUnavailable) {
			httpapi.DependencyFailure(r.Context(), httpapi.DeliveryGrantChange, started, err)
		}
		fail(w, r, err)
	default:
		httpapi.JSON(w, 200, receipt)
	}
}
