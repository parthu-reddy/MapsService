//go:build integration

package savedplaces

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"os"
	"reflect"
	"slices"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/database"
)

// The authority rules of saved places against the real migrations, the real
// least-privilege role and the real HTTP adapter. Run through
// scripts/savedplaces/probe.py only: it owns the disposable database.

const issuer = "urn:fixture"

type fixture struct {
	ctx   context.Context
	admin *pgx.Conn
	pool  *pgxpool.Pool
	store Store
}

func secret(t *testing.T, name string) string {
	t.Helper()
	raw, err := os.ReadFile("/secrets/" + name + "_dsn")
	if err != nil {
		t.Fatal("private fixture DSN missing")
	}
	return strings.TrimSpace(string(raw))
}
func newFixture(t *testing.T) *fixture {
	t.Helper()
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("use make saved-places-test")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 110*time.Second)
	t.Cleanup(cancel)
	admin, err := pgx.Connect(ctx, secret(t, "operator"))
	if err != nil {
		t.Fatal("operator connection failed")
	}
	t.Cleanup(func() { _ = admin.Close(context.Background()) })
	if err = database.Bootstrap(ctx, admin); err != nil {
		t.Fatal(err)
	}
	if _, err = database.Migrate(ctx, admin); err != nil {
		t.Fatal(err)
	}
	f := &fixture{ctx: ctx, admin: admin}
	config, err := pgxpool.ParseConfig(secret(t, "spatial"))
	if err != nil {
		t.Fatal("spatial DSN")
	}
	var provision string
	if err = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, config.ConnConfig.User, config.ConnConfig.Password).Scan(&provision); err != nil {
		t.Fatal("role provision")
	}
	f.exec(t, provision)
	f.exec(t, `GRANT maps_spatial TO `+pgx.Identifier{config.ConnConfig.User}.Sanitize())
	config.MaxConns = 6
	if f.pool, err = pgxpool.NewWithConfig(ctx, config); err != nil {
		t.Fatal(err)
	}
	t.Cleanup(f.pool.Close)
	f.store = NewStore(access.Store{DB: f.pool})
	return f
}
func (f *fixture) exec(t *testing.T, sql string, args ...any) {
	t.Helper()
	if _, err := f.admin.Exec(f.ctx, sql, args...); err != nil {
		t.Fatal(err)
	}
}
func (f *fixture) text(t *testing.T, sql string, args ...any) string {
	t.Helper()
	var out string
	if err := f.admin.QueryRow(f.ctx, sql, args...).Scan(&out); err != nil {
		t.Fatal(err)
	}
	return out
}

// actor provisions one fresh account, so no case depends on another's rows.
func (f *fixture) actor(t *testing.T, subject, role string) person {
	t.Helper()
	f.exec(t, `INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES($1,$2,$3,true)`, issuer, subject, role)
	return person{subject, time.Now().Add(time.Hour)}
}
func (f *fixture) create(t *testing.T, p person, key string, in Input) access.Receipt {
	t.Helper()
	r, err := f.store.Create(f.ctx, p, key, in)
	if err != nil {
		t.Fatal(err)
	}
	return r
}
func (f *fixture) handler(p access.Identity) http.Handler {
	return Handler(f.store, func(*http.Request) access.Identity { return p })
}

// ledger counts every row a refused command must not add.
func (f *fixture) ledger(t *testing.T) string {
	t.Helper()
	return f.text(t, `SELECT (SELECT count(*) FROM spatial.resource_authorities)||'|'||(SELECT count(*) FROM spatial.saved_places)||'|'||(SELECT count(*) FROM spatial.permission_events)||'|'||(SELECT count(*) FROM spatial.mutation_receipts)||'|'||(SELECT count(*) FROM spatial.mutation_outbox)||'|'||(SELECT coalesce(sum(revision+epoch),0) FROM spatial.resource_authorities)`)
}
func starred(label string) Input {
	return Input{Label: label, Kind: "starred", Point: [2]float64{77.594612, 12.971623}}
}
func key(parts ...any) string {
	return "saved-place-" + strings.ReplaceAll(strings.TrimSpace(fmt.Sprintln(parts...)), " ", "-") + "-000000"
}

// answer is all a caller can observe of a response.
type answer struct {
	Status int         `json:"status"`
	Header http.Header `json:"header"`
	Body   string      `json:"body"`
}

func ask(h http.Handler, x exchange, idempotency string) answer {
	r := x.request()
	if x.method != "GET" {
		r.Header.Set("Idempotency-Key", idempotency)
	}
	w := serve(h, r)
	return answer{w.Code, w.Header().Clone(), w.Body.String()}
}

func at(id string, revision int64) []exchange {
	match := fmt.Sprintf(`"place:%s:%d"`, id, revision)
	return []exchange{
		{"GET", base + "/" + id, "", ""},
		{"PUT", base + "/" + id, match, goodBody},
		{"POST", base + "/" + id + "/archive", match, "{}"},
		{"POST", base + "/" + id + "/restore", match, "{}"},
	}
}

const unknownID = "99999999-9999-4999-8999-999999999999"

func TestNativeSavedPlaces(t *testing.T) {
	f := newFixture(t)
	t.Run("OwnerScope", func(t *testing.T) { ownerScope(t, f) })
	t.Run("UnknownForeignArchivedIDsAnswerAlike", func(t *testing.T) { idParity(t, f) })
	t.Run("RevocationStopsReadsWritesAndReplays", func(t *testing.T) { revocation(t, f) })
	t.Run("AnySignedInAccountSavesItsOwn", func(t *testing.T) { ordinaryAccount(t, f) })
	t.Run("SessionChangeNeverCarriesAnOwner", func(t *testing.T) { sessionChange(t, f) })
	t.Run("CacheIdentityBindsCallerRevisionAndEpoch", func(t *testing.T) { cacheIdentity(t, f) })
	t.Run("OneActiveHomeAndWorkPerOwner", func(t *testing.T) { singleKind(t, f) })
	t.Run("FiveHundredActivePlacesPerOwner", func(t *testing.T) { limit(t, f) })
	t.Run("RevisionsReplaysAndExactValues", func(t *testing.T) { revisions(t, f) })
}

func ownerScope(t *testing.T, f *fixture) {
	a, b := f.actor(t, "scope-a", "editor"), f.actor(t, "scope-b", "publisher")
	r := f.create(t, a, key("scope", 1), starred("Only A sees this"))
	if f.text(t, `SELECT kind||'|'||owner_subject||'|'||visibility||'|'||publication FROM spatial.resource_authorities WHERE id=$1`, r.ResourceID) != "place|scope-a|private|draft" {
		t.Fatal("ownership does not come from the verified identity")
	}
	if got, _, err := f.store.Read(f.ctx, a, r.ResourceID); err != nil || got.Label != "Only A sees this" || got.Revision != 1 {
		t.Fatal(got, err)
	}
	if page, _, err := f.store.List(f.ctx, a, "", MaxPage); err != nil || len(page.Items) != 1 || page.Items[0].ID != r.ResourceID {
		t.Fatal(page, err)
	}
	foreign := func(why string) {
		t.Helper()
		if _, _, err := f.store.Read(f.ctx, b, r.ResourceID); !errors.Is(err, access.ErrNotFound) {
			t.Fatal(why, "read", err)
		}
		if page, _, err := f.store.List(f.ctx, b, "", MaxPage); err != nil || page.Items == nil || len(page.Items) != 0 || page.NextAfter != "" {
			t.Fatal(why, "list", page, err)
		}
		before := f.ledger(t)
		_, e1 := f.store.Replace(f.ctx, b, r.ResourceID, key("scope", why, 1), 1, starred("taken"))
		_, e2 := f.store.Archive(f.ctx, b, r.ResourceID, key("scope", why, 2), 1)
		_, e3 := f.store.Restore(f.ctx, b, r.ResourceID, key("scope", why, 3), 1)
		for _, err := range []error{e1, e2, e3} {
			if !errors.Is(err, access.ErrNotFound) {
				t.Fatal(why, "write", err)
			}
		}
		if f.ledger(t) != before {
			t.Fatal(why, "a foreign write changed rows")
		}
	}
	foreign("plain")
	// The ledger's own grant command and direct SQL both refuse to share a place.
	if err := f.store.authority.Grant(f.ctx, a, r.ResourceID, 1, issuer, "scope-b", []string{"read", "edit"}); err == nil {
		t.Fatal("a saved place was shared")
	}
	const grant = `INSERT INTO spatial.resource_grants(resource_id,issuer,subject,permissions) VALUES($1,'urn:fixture','scope-b','{read,edit,export}')`
	var refused *pgconn.PgError
	if _, err := f.admin.Exec(f.ctx, grant, r.ResourceID); !errors.As(err, &refused) || refused.Code != "23514" {
		t.Fatal("the database accepted a grant on a place", err)
	}
	// With the database guard out of the way, the store alone still refuses.
	f.exec(t, `ALTER TABLE spatial.resource_grants DISABLE TRIGGER refuse_place_grant`)
	f.exec(t, grant, r.ResourceID)
	foreign("granted")
	f.exec(t, `DELETE FROM spatial.resource_grants WHERE resource_id=$1`, r.ResourceID)
	f.exec(t, `ALTER TABLE spatial.resource_grants ENABLE TRIGGER refuse_place_grant`)
}

func idParity(t *testing.T, f *fixture) {
	a, b := f.actor(t, "parity-a", "editor"), f.actor(t, "parity-b", "editor")
	own := f.create(t, a, key("parity", 1), starred("archived one"))
	archivedReceipt, err := f.store.Archive(f.ctx, a, own.ResourceID, key("parity", 2), 1)
	if err != nil {
		t.Fatal(err)
	}
	foreign := f.create(t, b, key("parity", 3), starred("B's"))
	foreignArchived := f.create(t, b, key("parity", 4), starred("B's archived"))
	if _, err = f.store.Archive(f.ctx, b, foreignArchived.ResourceID, key("parity", 5), 1); err != nil {
		t.Fatal(err)
	}
	// The caller's own resource of another kind is not a place either.
	const area = "20000000-0000-4000-8000-000000000001"
	f.exec(t, `INSERT INTO spatial.resource_authorities(id,kind,owner_issuer,owner_subject) VALUES($1,'area',$2,'parity-a')`, area, issuer)
	h := f.handler(a)
	operations := []string{"read", "replace", "archive", "restore"}
	report := map[string]map[string]answer{}
	before := f.ledger(t)
	n := 0
	// Revision 1 is current for some of these IDs, 2 for others and 7 for none:
	// a stale or matching precondition must not tell them apart. Neither may a
	// key the caller has already spent on another command.
	for _, revision := range []int64{1, 2, 7} {
		for _, spent := range []bool{false, true} {
			for i, op := range operations {
				use := func() string {
					if spent {
						return key("parity", 2)
					}
					n++
					return key("parity", "ask", n)
				}
				var want answer
				if spent {
					// With a spent key only a refusal that ignores the key is acceptable.
					want = ask(h, at(unknownID, revision)[i], key("parity", "ask", "fresh", revision, i))
				} else {
					want = ask(h, at(unknownID, revision)[i], use())
				}
				if want.Status != 404 || !strings.Contains(want.Body, `"NOT_FOUND"`) {
					t.Fatal(op, want)
				}
				if report[op] == nil {
					report[op] = map[string]answer{"unknown": want}
				}
				for name, id := range map[string]string{"foreign": foreign.ResourceID, "foreign_archived": foreignArchived.ResourceID, "archived": own.ResourceID, "other_kind": area} {
					if name == "archived" && (op == "restore" || spent && op == "archive") {
						continue // Restore is the owner's way back; a replay of the archive itself is checked below.
					}
					got := ask(h, at(id, revision)[i], use())
					if !reflect.DeepEqual(got, want) {
						t.Fatalf("%s of a %s ID differs from an unknown one (revision %d, spent key %t):\n%+v\n%+v", op, name, revision, spent, got, want)
					}
					report[op][name] = got
				}
			}
		}
	}
	if f.ledger(t) != before {
		t.Fatal("a refused request changed rows")
	}
	// The archive's own lost reply still replays, and only for its owner.
	if again, err := f.store.Archive(f.ctx, a, own.ResourceID, key("parity", 2), 1); err != nil || again != archivedReceipt {
		t.Fatal(again, err)
	}
	if page, _, err := f.store.List(f.ctx, a, "", MaxPage); err != nil || len(page.Items) != 0 {
		t.Fatal("list shows an archived place", page, err)
	}
	if _, err = f.store.Restore(f.ctx, a, own.ResourceID, key("parity", 6), 2); err != nil {
		t.Fatal(err)
	}
	if got, _, err := f.store.Read(f.ctx, a, own.ResourceID); err != nil || got.Revision != 3 || got.Label != "archived one" {
		t.Fatal(got, err)
	}
	if _, err = f.store.Restore(f.ctx, a, own.ResourceID, key("parity", 7), 3); !errors.Is(err, ErrActive) {
		t.Fatal(err)
	}
	raw, _ := json.Marshal(report)
	t.Logf("ID_PARITY %s", raw)
}

func revocation(t *testing.T, f *fixture) {
	a := f.actor(t, "revoked-a", "editor")
	r := f.create(t, a, key("revoked", 1), starred("before revocation"))
	if _, err := f.store.Replace(f.ctx, a, r.ResourceID, key("revoked", 2), 1, starred("still mine")); err != nil {
		t.Fatal(err)
	}
	h := f.handler(a)
	unknown := make([]answer, 4)
	for i := range unknown {
		unknown[i] = ask(h, at(unknownID, 2)[i], key("revoked", "unknown", i))
	}
	before := f.ledger(t)
	refusedLikeUnknown := func(why string) {
		t.Helper()
		for i := range unknown {
			if got := ask(h, at(r.ResourceID, 2)[i], key("revoked", why, i)); !reflect.DeepEqual(got, unknown[i]) {
				t.Fatalf("%s: operation %d differs from an unknown ID\n%+v\n%+v", why, i, got, unknown[i])
			}
		}
		// A committed command's receipt is not handed out again.
		if _, err := f.store.Replace(f.ctx, a, r.ResourceID, key("revoked", 2), 1, starred("still mine")); !errors.Is(err, access.ErrNotFound) {
			t.Fatal(why, "replace replay", err)
		}
		if _, err := f.store.Create(f.ctx, a, key("revoked", 1), starred("before revocation")); !errors.Is(err, access.ErrDenied) {
			t.Fatal(why, "create replay", err)
		}
		if _, err := f.store.Create(f.ctx, a, key("revoked", why), starred("new")); !errors.Is(err, access.ErrDenied) {
			t.Fatal(why, "create", err)
		}
	}
	f.exec(t, `UPDATE spatial.actor_authorities SET active=false WHERE subject='revoked-a'`)
	refusedLikeUnknown("inactive")
	// An empty page would read as "you saved nothing".
	if page, _, err := f.store.List(f.ctx, a, "", MaxPage); !errors.Is(err, access.ErrDenied) {
		t.Fatal("inactive list", page, err)
	}
	if f.ledger(t) != before || f.account(t, "revoked-a") != "editor|true|false" {
		t.Fatal("a refused request changed rows")
	}
	// Losing the editor role or its approval is not losing the account.
	revision := int64(2)
	for _, state := range []string{"active=true,approved=false", "role='viewer'", "role='unapproved'"} {
		f.exec(t, `UPDATE spatial.actor_authorities SET `+state+` WHERE subject='revoked-a'`)
		if _, err := f.store.Replace(f.ctx, a, r.ResourceID, key("revoked", state[:4], revision), revision, starred("still mine")); err != nil {
			t.Fatal(state, err)
		}
		revision++
		if got, _, err := f.store.Read(f.ctx, a, r.ResourceID); err != nil || got.Revision != revision {
			t.Fatal(state, got, err)
		}
	}
}

// account is the ledger's row for one subject, or "none".
func (f *fixture) account(t *testing.T, subject string) string {
	t.Helper()
	return f.text(t, `SELECT coalesce((SELECT role||'|'||approved||'|'||active FROM spatial.actor_authorities WHERE issuer=$1 AND subject=$2),'none')`, issuer, subject)
}

// ordinaryAccount: a person who only signed in, whom no operator ever added.
func ordinaryAccount(t *testing.T, f *fixture) {
	p, other := person{"ordinary-p", time.Now().Add(time.Hour)}, person{"ordinary-q", time.Now().Add(time.Hour)}
	h := f.handler(p)
	// Looking adds nothing, and a person without places has an empty list.
	if got := ask(h, exchange{"GET", base, "", ""}, ""); got.Status != 200 || !strings.Contains(got.Body, `"items":[]`) {
		t.Fatal(got)
	}
	for i, x := range at(unknownID, 1) {
		if got := ask(h, x, key("ordinary", "unknown", i)); got.Status != 404 {
			t.Fatal(got)
		}
	}
	// Neither does a save that fails, whether by its input or in the database.
	bad := starred("x")
	bad.Kind = "office"
	if _, err := f.store.Create(f.ctx, p, key("ordinary", "bad"), bad); !errors.Is(err, ErrInput) {
		t.Fatal(err)
	}
	f.exec(t, `ALTER TABLE spatial.saved_places ADD CONSTRAINT refuse_all CHECK(label<>'refused')`)
	if _, err := f.store.Create(f.ctx, p, key("ordinary", "refused"), starred("refused")); !errors.Is(err, access.ErrUnavailable) {
		t.Fatal(err)
	}
	f.exec(t, `ALTER TABLE spatial.saved_places DROP CONSTRAINT refuse_all`)
	if f.account(t, "ordinary-p") != "none" {
		t.Fatal("an account was added without a saved place")
	}
	// The first saves of a new account race and all succeed.
	var wg sync.WaitGroup
	receipts, results := make([]access.Receipt, 4), make([]error, 4)
	for i := range results {
		wg.Go(func() { receipts[i], results[i] = f.store.Create(f.ctx, p, key("ordinary", i), starred("mine")) })
	}
	wg.Wait()
	if err := errors.Join(results...); err != nil {
		t.Fatal(err)
	}
	if got := f.account(t, "ordinary-p"); got != "viewer|false|true" {
		t.Fatal("a first save must add an unapproved viewer, got", got)
	}
	id := receipts[0].ResourceID
	if _, err := f.store.Replace(f.ctx, p, id, key("ordinary", "edit"), 1, starred("moved")); err != nil {
		t.Fatal(err)
	}
	if _, err := f.store.Archive(f.ctx, p, id, key("ordinary", "archive"), 2); err != nil {
		t.Fatal(err)
	}
	if _, err := f.store.Restore(f.ctx, p, id, key("ordinary", "restore"), 3); err != nil {
		t.Fatal(err)
	}
	if page, _, err := f.store.List(f.ctx, p, "", MaxPage); err != nil || len(page.Items) != 4 {
		t.Fatal(page, err)
	}
	// Another ordinary account sees and changes none of it.
	if page, _, err := f.store.List(f.ctx, other, "", MaxPage); err != nil || len(page.Items) != 0 {
		t.Fatal(page, err)
	}
	if _, err := f.store.Replace(f.ctx, other, id, key("ordinary", "steal"), 4, starred("taken")); !errors.Is(err, access.ErrNotFound) {
		t.Fatal(err)
	}
	// Saving a place opens nothing else in the shared ledger.
	const area = "20000000-0000-4000-8000-000000000077"
	for _, who := range []person{p, other} {
		if err := f.store.authority.Create(f.ctx, who, area, "area", nil); !errors.Is(err, access.ErrDenied) {
			t.Fatal(who.subject, "created an area", err)
		}
	}
	if f.account(t, "ordinary-q") != "none" {
		t.Fatal("a refused area added an account")
	}
	// A blocked account stays blocked: a save neither re-adds nor reactivates it.
	f.exec(t, `UPDATE spatial.actor_authorities SET active=false WHERE subject='ordinary-p'`)
	before := f.ledger(t)
	if _, err := f.store.Create(f.ctx, p, key("ordinary", "blocked"), starred("back")); !errors.Is(err, access.ErrDenied) {
		t.Fatal(err)
	}
	if f.ledger(t) != before || f.account(t, "ordinary-p") != "viewer|false|false" {
		t.Fatal("a blocked account came back")
	}
	// The service's own credential can add a plain account and no more.
	for _, sql := range []string{
		`INSERT INTO spatial.actor_authorities(issuer,subject,role) VALUES('urn:fixture','forged','publisher')`,
		`INSERT INTO spatial.actor_authorities(issuer,subject,approved) VALUES('urn:fixture','forged',true)`,
		`INSERT INTO spatial.actor_authorities(issuer,subject) VALUES('urn:fixture','ordinary-p') ON CONFLICT(issuer,subject) DO UPDATE SET active=true`,
		`UPDATE spatial.actor_authorities SET role='editor',approved=true`,
		`DELETE FROM spatial.actor_authorities`,
	} {
		var refused *pgconn.PgError
		if _, err := f.pool.Exec(f.ctx, sql); !errors.As(err, &refused) || refused.Code != "42501" {
			t.Fatal(sql, err)
		}
	}
}

// swapping hands out another person's decision on renewal, as a browser that
// signed out and in again while its request waited would.
type swapping struct {
	person
	next access.Identity
}

func (s swapping) Renew(context.Context) (access.Identity, error) { return s.next, nil }

func sessionChange(t *testing.T, f *fixture) {
	a, b := f.actor(t, "session-a", "editor"), f.actor(t, "session-b", "editor")
	r := f.create(t, a, key("session", 1), starred("A's"))
	past := time.Now().Add(-time.Second)
	for name, p := range map[string]access.Identity{
		"ended": person{"session-a", past}, "changed": swapping{person{"session-a", past}, b}, "signed out": nil,
	} {
		if p != nil {
			if _, _, err := f.store.Read(f.ctx, p, r.ResourceID); !errors.Is(err, access.ErrUnauthenticated) {
				t.Fatal(name, "read", err)
			}
			if _, _, err := f.store.List(f.ctx, p, "", MaxPage); !errors.Is(err, access.ErrUnauthenticated) {
				t.Fatal(name, "list", err)
			}
			if _, err := f.store.Replace(f.ctx, p, r.ResourceID, key("session", name), 1, starred("x")); !errors.Is(err, access.ErrUnauthenticated) {
				t.Fatal(name, "replace", err)
			}
		}
		h := f.handler(p)
		for i := range 4 {
			got, unknown := ask(h, at(r.ResourceID, 1)[i], key("session", "own", i)), ask(h, at(unknownID, 1)[i], key("session", "none", i))
			if got.Status != 401 || !reflect.DeepEqual(got, unknown) {
				t.Fatal(name, i, got, unknown)
			}
		}
	}
	// The same key under the next session is a new command for a new owner.
	other := f.create(t, b, key("session", 1), starred("A's"))
	if other.ResourceID == r.ResourceID || other.EventID == r.EventID {
		t.Fatal("a receipt crossed accounts")
	}
	if _, _, err := f.store.Read(f.ctx, b, r.ResourceID); !errors.Is(err, access.ErrNotFound) {
		t.Fatal(err)
	}
}

func cacheIdentity(t *testing.T, f *fixture) {
	a, b := f.actor(t, "cache-a", "editor"), f.actor(t, "cache-b", "editor")
	seen := map[string]string{}
	take := func(name string, p access.Identity, x exchange) {
		t.Helper()
		got := ask(f.handler(p), x, "")
		value := got.Header.Get("X-Maps-Cache-Key")
		if got.Status != 200 || len(value) != 64 || strings.Trim(value, "0123456789abcdef") != "" || got.Header.Get("Cache-Control") != "private, no-store" {
			t.Fatal(name, got)
		}
		if prior, ok := seen[value]; ok {
			t.Fatal(name, "shares a cache identity with", prior)
		}
		seen[value] = name
		if again := ask(f.handler(p), x, ""); !reflect.DeepEqual(again, got) {
			t.Fatal(name, "is not stable")
		}
	}
	list := exchange{"GET", base, "", ""}
	take("A empty list", a, list)
	take("B empty list", b, list)
	r := f.create(t, a, key("cache", 1), starred("one"))
	take("A list of one", a, list)
	take("A item, revision 1", a, at(r.ResourceID, 1)[0])
	take("A list, page of 1", a, exchange{"GET", base + "?limit=1", "", ""})
	if _, err := f.store.Replace(f.ctx, a, r.ResourceID, key("cache", 2), 1, starred("one")); err != nil {
		t.Fatal(err)
	}
	take("A item, revision 2", a, at(r.ResourceID, 2)[0])
	take("A list, revision 2", a, list)
	// The authorisation revision alone also makes a new identity.
	f.exec(t, `UPDATE spatial.resource_authorities SET epoch=epoch+1 WHERE id=$1`, r.ResourceID)
	take("A item, next epoch", a, at(r.ResourceID, 2)[0])
	take("A list, next epoch", a, list)
	if _, err := f.store.Archive(f.ctx, a, r.ResourceID, key("cache", 3), 2); err != nil {
		t.Fatal(err)
	}
	if got := ask(f.handler(a), at(r.ResourceID, 3)[0], ""); got.Status != 404 || got.Header.Get("X-Maps-Cache-Key") != "" || got.Header.Get("ETag") != "" {
		t.Fatal("a refusal names a representation", got)
	}
}

func singleKind(t *testing.T, f *fixture) {
	a, b := f.actor(t, "kind-a", "editor"), f.actor(t, "kind-b", "editor")
	of := func(kind string, n int) Input {
		in := starred(fmt.Sprint(kind, " ", n))
		in.Kind = kind
		return in
	}
	for _, kind := range []string{"home", "work"} {
		var wg sync.WaitGroup
		results := make([]error, 4)
		for i := range results {
			wg.Go(func() { _, results[i] = f.store.Create(f.ctx, a, key("kind", kind, i), of(kind, i)) })
		}
		wg.Wait()
		won := 0
		for _, err := range results {
			if err == nil {
				won++
			} else if !errors.Is(err, ErrKindTaken) {
				t.Fatal(kind, err)
			}
		}
		if won != 1 || f.text(t, `SELECT count(*)::text FROM spatial.saved_places WHERE owner_subject='kind-a' AND kind=$1`, kind) != "1" {
			t.Fatal(kind, "winners", won)
		}
	}
	// Another owner's Home is no obstacle and is not mentioned.
	f.create(t, b, key("kind", "home", 0), of("home", 0))
	id := func(kind string) string {
		return f.text(t, `SELECT id::text FROM spatial.saved_places WHERE owner_subject='kind-a' AND kind=$1 AND state='active'`, kind)
	}
	star := f.create(t, a, key("kind", "star"), starred("becomes home"))
	before := f.ledger(t)
	if _, err := f.store.Create(f.ctx, a, key("kind", "second"), of("home", 9)); !errors.Is(err, ErrKindTaken) {
		t.Fatal(err)
	}
	if _, err := f.store.Replace(f.ctx, a, star.ResourceID, key("kind", "turn"), 1, of("home", 9)); !errors.Is(err, ErrKindTaken) {
		t.Fatal(err)
	}
	if f.ledger(t) != before {
		t.Fatal("a refused Home left rows behind")
	}
	// Home itself can move. Archiving it frees the slot, and restoring it then conflicts.
	home := id("home")
	if _, err := f.store.Replace(f.ctx, a, home, key("kind", "move"), 1, of("home", 10)); err != nil {
		t.Fatal(err)
	}
	if _, err := f.store.Archive(f.ctx, a, home, key("kind", "archive"), 2); err != nil {
		t.Fatal(err)
	}
	if _, err := f.store.Replace(f.ctx, a, star.ResourceID, key("kind", "turn"), 1, of("home", 9)); err != nil {
		t.Fatal(err)
	}
	if _, err := f.store.Restore(f.ctx, a, home, key("kind", "restore"), 3); !errors.Is(err, ErrKindTaken) {
		t.Fatal(err)
	}
	if id("home") != star.ResourceID {
		t.Fatal("wrong Home")
	}
}

func limit(t *testing.T, f *fixture) {
	a, b := f.actor(t, "limit-a", "editor"), f.actor(t, "limit-b", "editor")
	first := f.create(t, a, key("limit", "first"), starred("first"))
	// 498 more active and 20 archived ones, written as the owner role would.
	f.exec(t, `WITH n AS (SELECT gen_random_uuid() AS id,g FROM generate_series(1,518) g),
	 ledger AS (INSERT INTO spatial.resource_authorities(id,kind,owner_issuer,owner_subject) SELECT id,'place',$1,'limit-a' FROM n RETURNING id)
	 INSERT INTO spatial.saved_places(id,owner_issuer,owner_subject,kind,label,lon,lat,state)
	 SELECT n.id,$1,'limit-a','starred','seed '||g,g/10.0,1,CASE WHEN g>498 THEN 'archived' ELSE 'active' END FROM n JOIN ledger USING(id)`, issuer)
	active := func() string {
		return f.text(t, `SELECT count(*)::text FROM spatial.saved_places WHERE owner_subject='limit-a' AND state='active'`)
	}
	if active() != "499" {
		t.Fatal("seed", active())
	}
	// Creates and a restore race for the last slot.
	archived := f.text(t, `SELECT id::text FROM spatial.saved_places WHERE owner_subject='limit-a' AND state='archived' ORDER BY id LIMIT 1`)
	var wg sync.WaitGroup
	results := make([]error, 5)
	for i := range 4 {
		wg.Go(func() { _, results[i] = f.store.Create(f.ctx, a, key("limit", i), starred("race")) })
	}
	wg.Go(func() { _, results[4] = f.store.Restore(f.ctx, a, archived, key("limit", "restore"), 1) })
	wg.Wait()
	won := 0
	for _, err := range results {
		if err == nil {
			won++
		} else if !errors.Is(err, ErrLimit) {
			t.Fatal(err)
		}
	}
	if won != 1 || active() != "500" {
		t.Fatal("winners", won, "active", active())
	}
	if again, err := f.store.Create(f.ctx, a, key("limit", "first"), starred("first")); err != nil || again != first {
		t.Fatal("a full account cannot replay its own create", err)
	}
	if _, err := f.store.Replace(f.ctx, a, first.ResourceID, key("limit", "edit"), 1, starred("edited")); err != nil {
		t.Fatal("a full account cannot edit", err)
	}
	f.create(t, b, key("limit", "b"), starred("B is not limited by A"))
	// Paging returns every active place once, in id order, and nothing archived.
	ids, after, pages := []string{}, "", 0
	for {
		page, _, err := f.store.List(f.ctx, a, after, MaxPage)
		if err != nil {
			t.Fatal(err)
		}
		for _, item := range page.Items {
			ids = append(ids, item.ID)
		}
		pages++
		if page.NextAfter == "" || pages > 12 {
			break
		}
		if page.NextAfter != ids[len(ids)-1] {
			t.Fatal("cursor is not the last visible place")
		}
		after = page.NextAfter
	}
	if len(ids) != 500 || !slices.IsSorted(ids) || len(slices.Compact(slices.Clone(ids))) != 500 {
		t.Fatal("pages", pages, "places", len(ids))
	}
	if _, err := f.store.Archive(f.ctx, a, first.ResourceID, key("limit", "archive"), 2); err != nil {
		t.Fatal(err)
	}
	f.create(t, a, key("limit", "after"), starred("the freed slot"))
	if active() != "500" {
		t.Fatal(active())
	}
}

func revisions(t *testing.T, f *fixture) {
	a := f.actor(t, "revision-a", "editor")
	in := Input{"ಮನೆ 🏠 \"<b>\"", "home", "osm:way:9223372036854775807", [2]float64{77.59461234567891, -12.000000000000002}}
	r := f.create(t, a, key("revision", 1), in)
	got, _, err := f.store.Read(f.ctx, a, r.ResourceID)
	if err != nil || (Input{got.Label, got.Kind, got.FeatureRef, got.Point}) != in || got.CreatedAt == "" || got.UpdatedAt != got.CreatedAt {
		t.Fatal(got, err)
	}
	if again, err := f.store.Create(f.ctx, a, key("revision", 1), in); err != nil || again != r {
		t.Fatal(again, err)
	}
	changed := in
	changed.Point[0] += 0.1
	if _, err = f.store.Create(f.ctx, a, key("revision", 1), changed); !errors.Is(err, access.ErrIdempotencyConflict) {
		t.Fatal(err)
	}
	// Four writers hold revision 1; one wins and the others learn it is stale.
	var wg sync.WaitGroup
	results := make([]error, 4)
	for i := range results {
		wg.Go(func() {
			_, results[i] = f.store.Replace(f.ctx, a, r.ResourceID, key("revision", "race", i), 1, starred("writer"))
		})
	}
	wg.Wait()
	won := 0
	for _, err := range results {
		if err == nil {
			won++
		} else if !errors.Is(err, access.ErrStale) {
			t.Fatal(err)
		}
	}
	next, _, err := f.store.Read(f.ctx, a, r.ResourceID)
	if won != 1 || err != nil || next.Revision != 2 || next.FeatureRef != "" || next.Kind != "starred" || next.CreatedAt != got.CreatedAt || next.UpdatedAt <= got.UpdatedAt {
		t.Fatal(won, next, err)
	}
	if _, err = f.store.Replace(f.ctx, a, r.ResourceID, key("revision", "bare"), 0, in); !errors.Is(err, access.ErrPreconditionRequired) {
		t.Fatal(err)
	}
	// The store validates for itself, not only behind HTTP.
	for _, bad := range []Input{{}, {Label: "x", Kind: "school"}, {Label: "a\x00b", Kind: "home"}, {Label: strings.Repeat("x", 65), Kind: "home"}, {Label: "x", Kind: "home", FeatureRef: "osm:node:0"}, {Label: "x", Kind: "home", Point: [2]float64{181, 0}}} {
		if _, err = f.store.Create(f.ctx, a, key("revision", "bad"), bad); !errors.Is(err, ErrInput) {
			t.Fatal(bad, err)
		}
		if _, err = f.store.Replace(f.ctx, a, r.ResourceID, key("revision", "bad"), 2, bad); !errors.Is(err, ErrInput) {
			t.Fatal(bad, err)
		}
	}
}
