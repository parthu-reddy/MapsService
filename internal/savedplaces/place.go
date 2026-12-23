// Package savedplaces keeps one account's private Home, Work and starred points.
// A place belongs to its owner alone: grants, publication and export do not
// exist for it, and no read returns an archived one. Coordinates and labels
// never enter logs, errors, headers or telemetry.
package savedplaces

import (
	"context"
	"errors"

	"mapsservice.local/maps/internal/access"
)

const (
	// MaxPlaces bounds one owner's active places. Archived ones do not count.
	MaxPlaces = 500
	// MaxPage is the largest page List returns, and the default.
	MaxPage = 50
	// LabelBytes is the largest UTF-8 label.
	LabelBytes = 64
)

var (
	ErrInput = errors.New("MALFORMED_REQUEST")
	// ErrKindTaken: the owner already has an active Home (or Work).
	ErrKindTaken = errors.New("PLACE_KIND_TAKEN")
	// ErrLimit: the owner already has MaxPlaces active places.
	ErrLimit = errors.New("PLACE_LIMIT")
	// ErrActive: restore of a place that is not archived.
	ErrActive = errors.New("PLACE_ACTIVE")
)

// Input is the whole editable value. PUT replaces all of it.
type Input struct {
	Label      string     `json:"label"`
	Kind       string     `json:"kind"`
	FeatureRef string     `json:"feature_ref,omitempty"`
	Point      [2]float64 `json:"point"`
}

// Place is the owner's view. It carries no owner, state or authority field.
type Place struct {
	ID         string     `json:"id"`
	Revision   int64      `json:"revision"`
	Label      string     `json:"label"`
	Kind       string     `json:"kind"`
	FeatureRef string     `json:"feature_ref,omitempty"`
	Point      [2]float64 `json:"point"`
	CreatedAt  string     `json:"created_at"`
	UpdatedAt  string     `json:"updated_at"`
}

// Page is one page of active places in id order.
type Page struct {
	Items     []Place `json:"items"`
	NextAfter string  `json:"next_after,omitempty"`
}

// Repository is what the HTTP adapter needs. Every call takes the verified
// identity and rechecks its current authority in the same transaction.
//
// Error contract:
//   - an ID that is unknown, foreign, archived (except to Restore), of another
//     resource kind, or asked for by an actor who may no longer act is
//     access.ErrNotFound, before any stale, retry or validation answer;
//   - Create and List by an actor who may not use them are access.ErrDenied.
//
// The string from Read and List is the private cache identity: a SHA-256 over
// the caller, each returned place's id, revision and authorisation epoch, and
// for List the page asked for. Two callers never share one, empty pages included.
type Repository interface {
	Create(ctx context.Context, p access.Identity, key string, in Input) (access.Receipt, error)
	Replace(ctx context.Context, p access.Identity, id, key string, expected int64, in Input) (access.Receipt, error)
	Archive(ctx context.Context, p access.Identity, id, key string, expected int64) (access.Receipt, error)
	Restore(ctx context.Context, p access.Identity, id, key string, expected int64) (access.Receipt, error)
	Read(ctx context.Context, p access.Identity, id string) (Place, string, error)
	List(ctx context.Context, p access.Identity, after string, limit int) (Page, string, error)
}
