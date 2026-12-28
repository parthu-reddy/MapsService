package savedroutes

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"regexp"
	"strconv"
	"strings"
	"unicode/utf8"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/digest"
)

// Annotations inherit the route ACL. Every mutation locks the route's current
// authority, including durable retries; there is no cached annotation bypass.
type Store struct{ authority access.Store }

func NewStore(db access.Beginner) Store { return Store{access.NewRouting(db)} }
func command(p access.Identity, op, key string) (string, string, error) {
	if !regexp.MustCompile(`^[A-Za-z0-9_-]{16,128}$`).MatchString(key) {
		return "", "", ErrInput
	}
	if p == nil {
		return "", "", access.ErrUnauthenticated
	}
	i, a, _, _ := p.Authority()
	raw, _ := json.Marshal([]string{i, a, "savedroutes:" + op, key})
	h := digest.Hex(raw)
	return fmt.Sprintf("%s-%s-8%s-a%s-%s", h[:8], h[8:12], h[13:16], h[17:20], h[20:32]), digest.Hex([]byte("savedroutes:" + op + "\x00" + key)), nil
}
func label(n string) bool {
	return utf8.ValidString(n) && len(n) <= 256 && strings.TrimSpace(n) != "" && !strings.ContainsRune(n, 0)
}

type head struct {
	Name         string
	State        string
	PathRevision int64
}

func loadHead(ctx context.Context, tx pgx.Tx, id string) (head, error) {
	var h head
	e := tx.QueryRow(ctx, `SELECT v.name,v.state,v.path_revision FROM routing.saved_routes s JOIN routing.saved_route_revisions v ON (v.route_id,v.revision)=(s.id,s.current_revision) WHERE s.id=$1`, id).Scan(&h.Name, &h.State, &h.PathRevision)
	if e != nil {
		return h, access.ErrNotFound
	}
	return h, nil
}
func writeHead(ctx context.Context, tx pgx.Tx, p access.Identity, r access.Resource, h head) error {
	i, a, _, _ := p.Authority()
	_, e := tx.Exec(ctx, `INSERT INTO routing.saved_route_revisions(route_id,revision,name,state,path_revision,author_issuer,author_subject) VALUES($1,$2,$3,$4,$5,$6,$7)`, r.ID, r.Revision, h.Name, h.State, h.PathRevision, i, a)
	if e != nil {
		return access.ErrUnavailable
	}
	_, e = tx.Exec(ctx, `UPDATE routing.saved_routes SET current_revision=$2 WHERE id=$1`, r.ID, r.Revision)
	if e != nil {
		return access.ErrUnavailable
	}
	return nil
}
func insertPath(ctx context.Context, tx pgx.Tx, p access.Identity, id string, revision int64, path Path) error {
	i, a, _, _ := p.Authority()
	_, e := tx.Exec(ctx, `INSERT INTO routing.path_revisions(route_id,revision,canonical_document,document_sha256,graph_release,profile_release,author_issuer,author_subject) VALUES($1,$2,$3,$4,$5,$6,$7,$8)`, id, revision, path.raw, path.SHA256(), path.doc.Direction.GraphRelease, path.doc.Direction.ProfileRelease, i, a)
	if e != nil {
		return access.ErrUnavailable
	}
	return nil
}
func (s Store) Create(ctx context.Context, p access.Identity, key, name string, path Path) (access.Receipt, error) {
	if !label(name) {
		return access.Receipt{}, ErrInput
	}
	path, e := restore(path.raw)
	if e != nil {
		return access.Receipt{}, e
	}
	id, k, e := command(p, "create:v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	body, _ := json.Marshal([]any{name, json.RawMessage(path.raw)})
	return s.authority.Mutate(ctx, p, access.Mutation{Key: k, Action: "create", ID: id, Kind: "saved_route", Body: body}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if _, e := tx.Exec(ctx, `INSERT INTO routing.saved_routes(id) VALUES($1)`, r.ID); e != nil {
			return access.ErrUnavailable
		}
		if e := insertPath(ctx, tx, p, r.ID, 1, path); e != nil {
			return e
		}
		return writeHead(ctx, tx, p, r, head{name, "active", 1})
	})
}
func (s Store) edit(ctx context.Context, p access.Identity, id, key, op string, expected int64, body []byte, effect func(context.Context, pgx.Tx, access.Resource, *head) error) (access.Receipt, error) {
	if !uuid.MatchString(id) {
		return access.Receipt{}, ErrInput
	}
	_, k, e := command(p, op, key)
	if e != nil {
		return access.Receipt{}, e
	}
	return s.authority.Mutate(ctx, p, access.Mutation{Key: k, Action: "edit", ID: id, Expected: expected, Body: body}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != "saved_route" {
			return access.ErrNotFound
		}
		h, e := loadHead(ctx, tx, id)
		if e != nil {
			return e
		}
		if e = effect(ctx, tx, r, &h); e != nil {
			return e
		}
		return writeHead(ctx, tx, p, r, h)
	})
}
func (s Store) Rename(ctx context.Context, p access.Identity, id, key string, expected int64, name string) (access.Receipt, error) {
	if !label(name) {
		return access.Receipt{}, ErrInput
	}
	body, _ := json.Marshal(name)
	return s.edit(ctx, p, id, key, "rename:v1", expected, body, func(_ context.Context, _ pgx.Tx, _ access.Resource, h *head) error {
		if h.State != "active" {
			return ErrArchived
		}
		h.Name = name
		return nil
	})
}

// ReplacePath is explicit. Even an identical recalculation creates a fresh path
// revision and carries no annotations. No engine call or rebind occurs here.
func (s Store) ReplacePath(ctx context.Context, p access.Identity, id, key string, expected int64, path Path) (access.Receipt, error) {
	path, e := restore(path.raw)
	if e != nil {
		return access.Receipt{}, e
	}
	return s.edit(ctx, p, id, key, "path:v1", expected, path.raw, func(ctx context.Context, tx pgx.Tx, r access.Resource, h *head) error {
		if h.State != "active" {
			return ErrArchived
		}
		if e := insertPath(ctx, tx, p, id, r.Revision, path); e != nil {
			return e
		}
		h.PathRevision = r.Revision
		return nil
	})
}

// Archive is retained deletion. Restore never resurrects grants or republishes.
func (s Store) Archive(ctx context.Context, p access.Identity, id, key string, expected int64, archived bool) (access.Receipt, error) {
	body, _ := json.Marshal(archived)
	return s.edit(ctx, p, id, key, "archive:v1", expected, body, func(_ context.Context, _ pgx.Tx, _ access.Resource, h *head) error {
		h.State = "active"
		if archived {
			h.State = "archived"
		}
		return nil
	})
}

type Annotation struct {
	ID           string          `json:"id"`
	Revision     int64           `json:"revision"`
	PathRevision int64           `json:"path_revision"`
	Scope        Scope           `json:"scope"`
	Anchors      [][2]float64    `json:"anchors"`
	Record       json.RawMessage `json:"record"`
	State        string          `json:"state"`
}

func annotation(path Path, id, route string, revision, pathRevision int64, scope Scope, doc metadata.Document, state string) (Annotation, []byte, error) {
	d, e := metadata.DecodeRecord(bytes.NewReader(doc.JSON()))
	if e != nil {
		return Annotation{}, nil, e
	}
	if d.Subject() != (metadata.Subject{Kind: "saved_route", ID: route, Revision: strconv.FormatInt(pathRevision, 10)}) {
		return Annotation{}, nil, ErrPath
	}
	// Template definitions need a routing-owned approved registry. Keep an
	// unresolved reference unavailable rather than reading private spatial tables.
	var envelope struct {
		Template json.RawMessage `json:"template"`
	}
	_ = json.Unmarshal(d.JSON(), &envelope)
	if len(envelope.Template) > 0 && string(envelope.Template) != "null" {
		return Annotation{}, nil, ErrInput
	}
	anchors, e := path.anchors(scope)
	if e != nil {
		return Annotation{}, nil, e
	}
	a := Annotation{id, revision, pathRevision, scope, anchors, d.JSON(), state}
	raw, e := json.Marshal(a)
	return a, raw, e
}
func readPath(ctx context.Context, tx pgx.Tx, id string, rev int64) (Path, error) {
	var raw []byte
	var hash, graph, profile string
	if e := tx.QueryRow(ctx, `SELECT canonical_document,document_sha256,graph_release,profile_release FROM routing.path_revisions WHERE route_id=$1 AND revision=$2`, id, rev).Scan(&raw, &hash, &graph, &profile); e != nil {
		return Path{}, access.ErrNotFound
	}
	p, e := restore(raw)
	if e != nil || p.SHA256() != hash || p.doc.Direction.GraphRelease != graph || p.doc.Direction.ProfileRelease != profile {
		return Path{}, access.ErrUnavailable
	}
	return p, nil
}
func (s Store) PutAnnotation(ctx context.Context, p access.Identity, route, id, key string, expected, pathRevision int64, scope Scope, doc metadata.Document) (access.Receipt, error) {
	return s.putAnnotation(ctx, p, route, id, key, expected, pathRevision, scope, doc, "")
}

func (s Store) putAnnotation(ctx context.Context, p access.Identity, route, id, key string, expected, pathRevision int64, scope Scope, doc metadata.Document, pathHash string) (access.Receipt, error) {
	if pathRevision <= 0 {
		return access.Receipt{}, ErrInput
	}
	newID, _, e := command(p, "annotation-id:v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	if id == "" {
		id = newID
	} else if !uuid.MatchString(id) {
		return access.Receipt{}, ErrInput
	}
	values := []any{id, pathRevision, scope, json.RawMessage(doc.JSON())}
	if pathHash != "" {
		values = append(values, pathHash)
	}
	body, _ := json.Marshal(values)
	return s.edit(ctx, p, route, key, "annotation:v1", expected, body, func(ctx context.Context, tx pgx.Tx, r access.Resource, h *head) error {
		if h.State != "active" {
			return ErrArchived
		}
		if h.PathRevision != pathRevision {
			return ErrPath
		}
		var prior int64
		if e := tx.QueryRow(ctx, `SELECT COALESCE(max(revision),0) FROM routing.annotations WHERE route_id=$1 AND id=$2`, route, id).Scan(&prior); e != nil {
			return access.ErrUnavailable
		}
		if prior == 0 && id != newID {
			return access.ErrNotFound
		}
		if prior == 0 {
			var count int
			if e := tx.QueryRow(ctx, `SELECT count(DISTINCT id) FROM routing.annotations WHERE route_id=$1`, route).Scan(&count); e != nil {
				return access.ErrUnavailable
			}
			if count >= MaxAnnotations {
				return ErrComplex
			}
		}
		if prior > 0 {
			var bound int64
			if e := tx.QueryRow(ctx, `SELECT path_revision FROM routing.annotations WHERE route_id=$1 AND id=$2 AND revision=$3`, route, id, prior).Scan(&bound); e != nil {
				return access.ErrUnavailable
			}
			if bound != pathRevision {
				return ErrPath
			}
		}
		path, e := readPath(ctx, tx, route, pathRevision)
		if e != nil {
			return e
		}
		if pathHash != "" && path.SHA256() != pathHash {
			return ErrPath
		}
		_, raw, e := annotation(path, id, route, prior+1, pathRevision, scope, doc, "active")
		if e != nil {
			return e
		}
		_, e = tx.Exec(ctx, `INSERT INTO routing.annotations(route_id,id,revision,path_revision,route_revision,canonical_document,document_sha256) VALUES($1,$2,$3,$4,$5,$6,$7)`, route, id, prior+1, pathRevision, r.Revision, raw, digest.Hex(raw))
		if e != nil {
			return access.ErrUnavailable
		}
		return nil
	})
}
func (s Store) RemoveAnnotation(ctx context.Context, p access.Identity, route, id, key string, expected int64) (access.Receipt, error) {
	if !uuid.MatchString(id) {
		return access.Receipt{}, ErrInput
	}
	body, _ := json.Marshal(id)
	return s.edit(ctx, p, route, key, "annotation-remove:v1", expected, body, func(ctx context.Context, tx pgx.Tx, r access.Resource, h *head) error {
		if h.State != "active" {
			return ErrArchived
		}
		var raw []byte
		var revision, pathRevision int64
		if e := tx.QueryRow(ctx, `SELECT canonical_document,revision,path_revision FROM routing.annotations WHERE route_id=$1 AND id=$2 ORDER BY revision DESC LIMIT 1`, route, id).Scan(&raw, &revision, &pathRevision); e != nil {
			return access.ErrNotFound
		}
		if pathRevision != h.PathRevision {
			return ErrPath
		}
		var a Annotation
		if json.Unmarshal(raw, &a) != nil {
			return access.ErrUnavailable
		}
		a.Revision = revision + 1
		a.State = "removed"
		raw, _ = json.Marshal(a)
		_, e := tx.Exec(ctx, `INSERT INTO routing.annotations(route_id,id,revision,path_revision,route_revision,canonical_document,document_sha256) VALUES($1,$2,$3,$4,$5,$6,$7)`, route, id, a.Revision, pathRevision, r.Revision, raw, digest.Hex(raw))
		if e != nil {
			return access.ErrUnavailable
		}
		return nil
	})
}

type Snapshot struct {
	ID                                      string
	Revision                                int64
	Name, State                             string
	PathRevision                            int64
	Path                                    Path
	Annotations                             []Annotation
	AuthorIssuer, AuthorSubject, RecordedAt string
}

// Read uses current private authority even for history. Archived routes are
// retained and inspectable; consumers must respect State. Only annotations on
// the selected historical path, as known at that route revision, are returned.
func (s Store) Read(ctx context.Context, p access.Identity, id string, revision int64) (Snapshot, error) {
	if !uuid.MatchString(id) || revision < 0 {
		return Snapshot{}, ErrInput
	}
	out := Snapshot{ID: id, Annotations: []Annotation{}}
	e := s.authority.Apply(ctx, p, "history", id, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != "saved_route" {
			return access.ErrNotFound
		}
		if e := tx.QueryRow(ctx, `SELECT v.revision,v.name,v.state,v.path_revision,v.author_issuer,v.author_subject,to_char(v.recorded_at AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS.US"Z"') FROM routing.saved_routes s JOIN routing.saved_route_revisions v ON v.route_id=s.id AND v.revision=CASE WHEN $2::bigint=0 THEN s.current_revision ELSE $2::bigint END WHERE s.id=$1`, id, revision).Scan(&out.Revision, &out.Name, &out.State, &out.PathRevision, &out.AuthorIssuer, &out.AuthorSubject, &out.RecordedAt); e != nil {
			return access.ErrNotFound
		}
		var e error
		out.Path, e = readPath(ctx, tx, id, out.PathRevision)
		if e != nil {
			return e
		}
		rows, e := tx.Query(ctx, `SELECT canonical_document,document_sha256,id::text,revision FROM (SELECT DISTINCT ON(id) * FROM routing.annotations WHERE route_id=$1 AND route_revision<=$2 ORDER BY id,revision DESC) a WHERE path_revision=$3 ORDER BY id LIMIT 101`, id, out.Revision, out.PathRevision)
		if e != nil {
			return access.ErrUnavailable
		}
		defer rows.Close()
		for rows.Next() {
			var raw []byte
			var hash, aid string
			var arev int64
			if rows.Scan(&raw, &hash, &aid, &arev) != nil || digest.Hex(raw) != hash {
				return access.ErrUnavailable
			}
			var a Annotation
			if json.Unmarshal(raw, &a) != nil || a.ID != aid || a.Revision != arev || a.PathRevision != out.PathRevision || a.State != "active" && a.State != "removed" {
				return access.ErrUnavailable
			}
			d, e := metadata.DecodeRecord(bytes.NewReader(a.Record))
			if e != nil {
				return access.ErrUnavailable
			}
			_, canonical, e := annotation(out.Path, aid, id, arev, out.PathRevision, a.Scope, d, a.State)
			if e != nil || !bytes.Equal(canonical, raw) {
				return access.ErrUnavailable
			}
			if a.State == "active" {
				out.Annotations = append(out.Annotations, a)
			}
		}
		if rows.Err() != nil || len(out.Annotations) > MaxAnnotations {
			return access.ErrUnavailable
		}
		return nil
	})
	if e != nil {
		return Snapshot{}, e
	}
	return out, nil
}
