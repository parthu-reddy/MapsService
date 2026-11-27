package delivery

import (
	"context"
	"errors"
	"regexp"
	"testing"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
)

type row struct {
	sha *string
	rev int64
	err error
}

func (r row) Scan(dest ...any) error {
	if r.err != nil {
		return r.err
	}
	*dest[0].(**string) = r.sha
	*dest[1].(*int64) = r.rev
	return nil
}

type querier struct {
	row  row
	sql  string
	args int
}

func (q *querier) QueryRow(_ context.Context, sql string, args ...any) pgx.Row {
	q.sql, q.args = sql, len(args)
	return q.row
}

// P13-T025: the private cache identity names the active release and the
// caller's current authorisation, so no old key survives a switch, rollback,
// revocation or withdrawal, and keys never cross callers or views.
func TestPrivateCacheIdentityBindsReleaseAuthorisationActorAndView(t *testing.T) {
	sha := "1111111111111111111111111111111111111111111111111111111111111111"
	q := &querier{row: row{sha: &sha, rev: 7}}
	rel, err := activeRelease(context.Background(), q)
	if err != nil || rel != (Release{sha, 7}) || q.sql != `SELECT release_sha256,revision FROM platform.release_active WHERE singleton` || q.args != 0 {
		t.Errorf("active-release-read: %+v %v %q", rel, err, q.sql)
	}
	if rel, err := activeRelease(context.Background(), &querier{row: row{rev: 4}}); err != nil || rel != (Release{"", 4}) {
		t.Errorf("active-release-none: %+v %v", rel, err)
	}
	if _, err := activeRelease(context.Background(), &querier{row: row{err: errors.New("denied")}}); !errors.Is(err, access.ErrUnavailable) {
		t.Errorf("active-release-unavailable: %v", err)
	}

	res := access.Resource{ID: "11111111-1111-4111-8111-111111111111", Kind: "area", OwnerIssuer: "iss", OwnerSubject: "owner", Visibility: "private", Publication: "draft", Revision: 3, Epoch: 5}
	view := View{Name: "tile", Z: 14, X: 11720, Y: 7600}
	base := cacheKey(rel, "iss", "reader", res, view)
	if !regexp.MustCompile(`^[0-9a-f]{64}$`).MatchString(base) || base != cacheKey(rel, "iss", "reader", res, view) {
		t.Fatalf("cache-key-stable: %q", base)
	}
	other := "2222222222222222222222222222222222222222222222222222222222222222"
	for name, key := range map[string]string{
		"release-sha-in-key":         cacheKey(Release{other, rel.Revision}, "iss", "reader", res, view),
		"release-revision-in-key":    cacheKey(Release{rel.SHA256, rel.Revision + 2}, "iss", "reader", res, view),
		"authorisation-epoch-in-key": cacheKey(rel, "iss", "reader", func() access.Resource { r := res; r.Epoch++; return r }(), view),
		"content-revision-in-key":    cacheKey(rel, "iss", "reader", func() access.Resource { r := res; r.Revision++; return r }(), view),
		"publication-in-key":         cacheKey(rel, "iss", "reader", func() access.Resource { r := res; r.Visibility, r.Publication = "public", "published"; return r }(), view),
		"actor-subject-in-key":       cacheKey(rel, "iss", "other-reader", res, view),
		"actor-issuer-in-key":        cacheKey(rel, "other-iss", "reader", res, view),
		"resource-in-key":            cacheKey(rel, "iss", "reader", func() access.Resource { r := res; r.ID = "22222222-2222-4222-8222-222222222222"; return r }(), view),
		"view-in-key":                cacheKey(rel, "iss", "reader", res, View{Name: "document"}),
		"tile-address-in-key":        cacheKey(rel, "iss", "reader", res, View{Name: "tile", Z: 14, X: 11720, Y: 7601}),
		// "a"+"bc" and "ab"+"c" must not collide: fields are framed, not concatenated.
		"actor-fields-framed": cacheKey(rel, "issr", "eader", res, view),
	} {
		if key == base {
			t.Errorf("%s: an old cache key equals the new one", name)
		}
	}

	if !notModified(`"other", "`+base+`"`, base) {
		t.Errorf("conditional-current-key: the current key did not match")
	}
	for _, header := range []string{"", "*", `W/"` + base + `"`, base, `"` + base[:63] + `"`, `"` + cacheKey(Release{other, 7}, "iss", "reader", res, view) + `"`} {
		if notModified(header, base) {
			t.Errorf("conditional-old-key: %q matched", header)
		}
	}
}

func TestPrivatePageCursorBindsActorPathAndReleaseContext(t *testing.T) {
	now := int64(1_000_000)
	want := cursor{Issuer: "iss", Subject: "reader", Query: "q", Path: "/api/v1/search/resources", Kind: "area", Limit: 20, Release: "a", ReleaseRevision: 3, Until: now + 60}
	old := want
	old.After = "11111111-1111-4111-8111-111111111111"
	if !want.continues(old, now) {
		t.Fatal("cursor-continues: a cursor for the same context was refused")
	}
	for name, change := range map[string]func(*cursor){
		"cursor-release-sha":      func(c *cursor) { c.Release = "b" },
		"cursor-release-revision": func(c *cursor) { c.ReleaseRevision = 4 },
		"cursor-actor-subject":    func(c *cursor) { c.Subject = "other" },
		"cursor-actor-issuer":     func(c *cursor) { c.Issuer = "other" },
		"cursor-path":             func(c *cursor) { c.Path = "/api/v1/resources" },
		"cursor-query":            func(c *cursor) { c.Query = "other" },
		"cursor-kind":             func(c *cursor) { c.Kind = "" },
		"cursor-limit":            func(c *cursor) { c.Limit = 21 },
		"cursor-expired":          func(c *cursor) { c.Until = now },
		"cursor-after":            func(c *cursor) { c.After = "not-a-uuid" },
	} {
		stale := old
		change(&stale)
		if want.continues(stale, now) {
			t.Errorf("%s: a cursor from another context continued", name)
		}
	}
}
