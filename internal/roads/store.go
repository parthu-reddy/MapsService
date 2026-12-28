package roads

import (
	"context"
	"encoding/json"
	"fmt"
	"regexp"
	"strings"
	"unicode/utf8"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
)

// Store is deliberately unmounted. The routing capability role owns every
// domain/authority table; it receives no spatial/private-table privileges.
type Store struct {
	authority access.Store
	catalog   *Catalog
}

func NewStore(db access.Beginner, c *Catalog) Store { return Store{access.NewRouting(db), c} }

func command(p access.Identity, operation, key string) (string, string, error) {
	if !regexp.MustCompile(`^[A-Za-z0-9_-]{16,128}$`).MatchString(key) {
		return "", "", ErrInput
	}
	if p == nil {
		return "", "", access.ErrUnauthenticated
	}
	i, a, _, _ := p.Authority()
	raw, _ := json.Marshal([]string{i, a, operation, key})
	h := digest.Hex(raw)
	return fmt.Sprintf("%s-%s-8%s-a%s-%s", h[:8], h[8:12], h[13:16], h[17:20], h[20:32]), digest.Hex([]byte(operation + "\x00" + key)), nil
}

func (s Store) CreateRoad(ctx context.Context, p access.Identity, key, label string) (access.Receipt, error) {
	if !utf8.ValidString(label) || len(label) > 256 || strings.TrimSpace(label) == "" || strings.ContainsRune(label, 0) {
		return access.Receipt{}, ErrInput
	}
	id, k, e := command(p, "roads:asset-create:v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	body, _ := json.Marshal(label)
	return s.authority.Mutate(ctx, p, access.Mutation{Key: k, Action: "create", ID: id, Kind: "road", Body: body}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		_, e := tx.Exec(ctx, `INSERT INTO routing.road_assets(id,label) VALUES($1,$2)`, r.ID, label)
		if e != nil {
			return access.ErrUnavailable
		}
		return nil
	})
}

func related(ctx context.Context, tx pgx.Tx, p access.Identity, road, permission string) error {
	if p == nil {
		return access.ErrNotFound
	}
	i, a, _, _ := p.Authority()
	var oi, oa string
	if e := tx.QueryRow(ctx, `SELECT r.owner_issuer,r.owner_subject FROM routing.resource_authorities r JOIN routing.road_assets a ON a.id=r.id WHERE r.id=$1 AND r.kind='road' FOR SHARE OF r`, road).Scan(&oi, &oa); e != nil {
		return access.ErrNotFound
	}
	if i == oi && a == oa {
		return nil
	}
	var ok bool
	if e := tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM routing.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3 AND $4=ANY(permissions))`, road, i, a, permission).Scan(&ok); e != nil {
		return access.ErrUnavailable
	}
	if !ok {
		return access.ErrNotFound
	}
	return nil
}

func (s Store) checkCatalog(ctx context.Context, tx pgx.Tx) error {
	if s.catalog == nil {
		return ErrGraph
	}
	var hash string
	if e := tx.QueryRow(ctx, `SELECT catalog_sha256 FROM routing.road_graph_catalogs WHERE graph_release=$1 AND profile_release=$2 FOR SHARE`, s.catalog.doc.Graph, s.catalog.doc.Profile).Scan(&hash); e != nil || hash != s.catalog.hash {
		return ErrGraph
	}
	return nil
}

func (s Store) insert(ctx context.Context, tx pgx.Tx, p access.Identity, r access.Resource, sel Selection) error {
	if e := s.checkCatalog(ctx, tx); e != nil {
		return e
	}
	if e := related(ctx, tx, p, sel.RoadID(), "edit"); e != nil {
		return e
	}
	i, a, _, _ := p.Authority()
	_, e := tx.Exec(ctx, `INSERT INTO routing.road_section_revisions(section_id,revision,road_id,graph_release,profile_release,catalog_sha256,binding_state,document,canonical_document,document_sha256,author_issuer,author_subject) VALUES($1,$2,$3,$4,$5,$6,$7,$8::jsonb,$9,$10,$11,$12)`, r.ID, r.Revision, sel.RoadID(), sel.doc.Graph, sel.doc.Profile, sel.doc.CatalogSHA256, sel.State(), string(sel.raw), sel.raw, digest.Hex(sel.raw), i, a)
	if e != nil {
		return access.ErrUnavailable
	}
	return nil
}

func (s Store) CreateSection(ctx context.Context, p access.Identity, key string, sel Selection) (access.Receipt, error) {
	sel, e := s.catalog.restore(sel.raw)
	if e != nil {
		return access.Receipt{}, e
	}
	id, k, e := command(p, "roads:section-create:v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	return s.authority.Mutate(ctx, p, access.Mutation{Key: k, Action: "create", ID: id, Kind: "road_section", Body: sel.raw}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if _, e := tx.Exec(ctx, `INSERT INTO routing.road_sections(id,road_id) VALUES($1,$2)`, r.ID, sel.RoadID()); e != nil {
			return access.ErrUnavailable
		}
		return s.insert(ctx, tx, p, r, sel)
	})
}

// ReviseSection is an explicit new selection, never an automatic graph rebind.
// A durable section cannot change its durable road group or graph context.
// Cross-graph changes must use ReviewRebinding and its retained review receipt.
func (s Store) ReviseSection(ctx context.Context, p access.Identity, id, key string, expected int64, sel Selection) (access.Receipt, error) {
	if !uuid.MatchString(id) {
		return access.Receipt{}, ErrInput
	}
	sel, e := s.catalog.restore(sel.raw)
	if e != nil {
		return access.Receipt{}, e
	}
	_, k, e := command(p, "roads:section-revise:v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	return s.authority.Mutate(ctx, p, access.Mutation{Key: k, Action: "edit", ID: id, Expected: expected, Body: sel.raw}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		var road string
		if e := tx.QueryRow(ctx, `SELECT road_id::text FROM routing.road_sections WHERE id=$1 FOR UPDATE`, id).Scan(&road); e != nil {
			return access.ErrNotFound
		}
		if road != sel.RoadID() {
			return ErrInput
		}
		prior, e := loadSelection(ctx, tx, id, expected)
		if e != nil {
			return e
		}
		if prior.doc.Graph != sel.doc.Graph || prior.doc.Profile != sel.doc.Profile || prior.doc.CatalogSHA256 != sel.doc.CatalogSHA256 {
			return ErrReview
		}
		if e := s.insert(ctx, tx, p, r, sel); e != nil {
			return e
		}
		if _, e := tx.Exec(ctx, `UPDATE routing.road_sections SET current_revision=$2 WHERE id=$1`, r.ID, r.Revision); e != nil {
			return access.ErrUnavailable
		}
		return nil
	})
}

type Snapshot struct {
	ID                                      string
	Revision                                int64
	Selection                               Selection
	AuthorIssuer, AuthorSubject, RecordedAt string
}

func (s Store) ReadSection(ctx context.Context, p access.Identity, id string, revision int64) (Snapshot, error) {
	if !uuid.MatchString(id) || revision < 0 {
		return Snapshot{}, ErrInput
	}
	out := Snapshot{ID: id}
	e := s.authority.Apply(ctx, p, "history", id, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		var raw, catalog []byte
		var ch, dh, road string
		if e := tx.QueryRow(ctx, `SELECT v.revision,v.canonical_document,v.document_sha256,v.road_id::text,c.canonical_document,c.catalog_sha256,v.author_issuer,v.author_subject,to_char(v.recorded_at AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS.US"Z"') FROM routing.road_sections s JOIN routing.road_section_revisions v ON v.section_id=s.id AND v.revision=CASE WHEN $2::bigint=0 THEN s.current_revision ELSE $2::bigint END JOIN routing.road_graph_catalogs c ON (c.graph_release,c.profile_release,c.catalog_sha256)=(v.graph_release,v.profile_release,v.catalog_sha256) WHERE s.id=$1`, id, revision).Scan(&out.Revision, &raw, &dh, &road, &catalog, &ch, &out.AuthorIssuer, &out.AuthorSubject, &out.RecordedAt); e != nil {
			return access.ErrNotFound
		}
		if e := related(ctx, tx, p, road, "read"); e != nil {
			return e
		}
		if digest.Hex(raw) != dh || digest.Hex(catalog) != ch {
			return access.ErrUnavailable
		}
		var cd CatalogDocument
		if json.Unmarshal(catalog, &cd) != nil {
			return access.ErrUnavailable
		}
		c, e := NewCatalog(cd)
		if e != nil || c.hash != ch {
			return access.ErrUnavailable
		}
		sel, e := c.restore(raw)
		if e != nil || sel.RoadID() != road {
			return access.ErrUnavailable
		}
		out.Selection = sel
		return nil
	})
	if e != nil {
		return Snapshot{}, e
	}
	return out, nil
}
