package metadata

import (
	"context"
	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
)

type Item struct {
	ID        string `json:"id"`
	Revision  int64  `json:"revision"`
	Lifecycle string `json:"lifecycle,omitempty"`
}
type Page struct {
	Items     []Item `json:"items"`
	NextAfter string `json:"next_after,omitempty"`
}

func (s SpatialStore) ListArea(ctx context.Context, p access.Identity, area, after string) (Page, error) {
	if _, e := pgxUUID(area); e != nil {
		return Page{}, e
	}
	if after != "" {
		if _, e := pgxUUID(after); e != nil {
			return Page{}, e
		}
	}
	out := Page{Items: []Item{}}
	e := s.Authority.Apply(ctx, p, "history", area, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != "area" {
			return access.ErrNotFound
		}
		i, a, _, _ := p.Authority()
		rows, e := tx.Query(ctx, `SELECT r.id::text,r.revision,v.lifecycle FROM spatial.metadata_objects o JOIN spatial.resource_authorities r ON r.id=o.id JOIN spatial.metadata_record_revisions v ON (v.object_id,v.revision)=(o.id,o.current_revision) WHERE o.object_kind='record' AND v.subject_id=$1 AND ($2='' OR r.id>NULLIF($2,'')::uuid) AND ((r.owner_issuer=$3 AND r.owner_subject=$4) OR EXISTS(SELECT FROM spatial.resource_grants g WHERE g.resource_id=r.id AND g.issuer=$3 AND g.subject=$4 AND 'read'=ANY(g.permissions))) ORDER BY r.id LIMIT 21 FOR SHARE OF r`, area, after, i, a)
		if e != nil {
			return access.ErrUnavailable
		}
		items := []Item{}
		for rows.Next() {
			var item Item
			if e = rows.Scan(&item.ID, &item.Revision, &item.Lifecycle); e != nil {
				rows.Close()
				return access.ErrUnavailable
			}
			items = append(items, item)
		}
		e = rows.Err()
		rows.Close()
		if e != nil {
			return access.ErrUnavailable
		}
		for _, item := range items {
			if e = related(ctx, tx, p, item.ID, "metadata", "read"); e != nil {
				return access.ErrUnavailable
			}
			if len(out.Items) == 20 {
				out.NextAfter = out.Items[19].ID
				break
			}
			out.Items = append(out.Items, item)
		}
		return nil
	})
	if e != nil {
		return Page{}, e
	}
	return out, nil
}
func (s SpatialStore) ListTemplates(ctx context.Context, p access.Identity, after string) (Page, error) {
	if p == nil {
		return Page{}, access.ErrUnauthenticated
	}
	if after != "" {
		if _, e := pgxUUID(after); e != nil {
			return Page{}, e
		}
	}
	out := Page{Items: []Item{}}
	e := s.Authority.PageWhere(ctx, p, after, 21, `r.kind='metadata' AND EXISTS(SELECT FROM spatial.metadata_objects o WHERE o.id=r.id AND o.object_kind='template')`, nil, func(ctx context.Context, tx pgx.Tx, rs []access.Resource) error {
		for _, r := range rs {
			if len(out.Items) == 20 {
				out.NextAfter = out.Items[19].ID
				break
			}
			out.Items = append(out.Items, Item{ID: r.ID, Revision: r.Revision})
		}
		return nil
	})
	if e != nil {
		return Page{}, e
	}
	return out, nil
}
