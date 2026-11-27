package delivery

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"strings"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
)

// Release is the active release pointer: its SHA-256 (empty when no release is
// active) and its revision, which grows on every publish, revert and
// withdrawal. A rollback to an earlier SHA therefore has a new revision.
type Release struct {
	SHA256   string
	Revision int64
}

type rowQuerier interface {
	QueryRow(context.Context, string, ...any) pgx.Row
}

// activeRelease reads the pointer in the caller's authority transaction, so a
// response's cache identity names the release it was projected under.
func activeRelease(ctx context.Context, q rowQuerier) (Release, error) {
	var r Release
	var sha *string
	if q.QueryRow(ctx, `SELECT release_sha256,revision FROM platform.release_active WHERE singleton`).Scan(&sha, &r.Revision) != nil {
		return Release{}, access.ErrUnavailable
	}
	if sha != nil {
		r.SHA256 = *sha
	}
	return r, nil
}

// cacheKey is the private cache identity of one projected representation. It
// binds the active release, the resource's content revision and authorisation
// epoch (every grant, revoke, publish and withdraw advances it), the caller and
// the exact view. A key issued before a switch, rollback or authority change
// can never equal a later one, and two callers never share a key.
func cacheKey(rel Release, issuer, subject string, res access.Resource, view View) string {
	raw, _ := json.Marshal([]any{"resource-representation-v1", rel.SHA256, rel.Revision, issuer, subject, res.ID, res.Kind, res.Revision, res.Epoch, res.Visibility, res.Publication, view.Name, view.Z, view.X, view.Y, view.Query})
	sum := sha256.Sum256(raw)
	return hex.EncodeToString(sum[:])
}

// notModified matches If-None-Match against the current key only. It is asked
// after the authority transaction has rechecked the caller's grants.
func notModified(header, key string) bool {
	for _, v := range strings.Split(header, ",") {
		if strings.TrimSpace(v) == `"`+key+`"` {
			return true
		}
	}
	return false
}

// continues reports whether a sealed page cursor was issued for exactly this
// request context: caller, path, query, kind, limit and active release.
func (c cursor) continues(old cursor, now int64) bool {
	return old.Issuer == c.Issuer && old.Subject == c.Subject && old.Query == c.Query && old.Kind == c.Kind && old.Limit == c.Limit && old.Path == c.Path &&
		old.Release == c.Release && old.ReleaseRevision == c.ReleaseRevision && old.Until > now && uuid.MatchString(old.After)
}
