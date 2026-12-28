package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/httpapi"
)

var _ metadata.TemplateEditor = Store{}

// This domain capability is exposed only by the opt-in MetadataHandler. Routing never
// resolves a template through spatial tables or accepts client-supplied schema.
func templateFailure(ctx context.Context, stage httpapi.DiagnosticStage, started time.Time, cause error) error {
	httpapi.DependencyFailure(ctx, stage, started, cause)
	return access.ErrUnavailable
}
func templateOperation(ctx context.Context, started time.Time, err *error) {
	if errors.Is(*err, access.ErrUnavailable) || ctx.Err() != nil {
		cause := *err
		if ctx.Err() != nil {
			cause = ctx.Err()
		}
		httpapi.DependencyFailure(ctx, httpapi.RoutingTemplateOperation, started, cause)
	}
}

func (s Store) CreateTemplate(ctx context.Context, p access.Identity, key string, t metadata.Template) (out access.Receipt, err error) {
	defer templateOperation(ctx, time.Now(), &err)
	t, err = metadata.DecodeTemplate(bytes.NewReader(t.JSON()))
	if err != nil {
		return out, err
	}
	id, k, err := command(p, "roads:template-create:v1", key)
	if err != nil {
		return out, err
	}
	return s.authority.Mutate(ctx, p, access.Mutation{Key: k, Action: "create", ID: id, Kind: "metadata", Body: t.JSON()}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		started := time.Now()
		if _, e := tx.Exec(ctx, `INSERT INTO routing.metadata_templates(id) VALUES($1)`, r.ID); e != nil {
			return templateFailure(ctx, httpapi.RoutingTemplateInsert, started, e)
		}
		return insertRoadTemplate(ctx, tx, p, r, t, false)
	})
}
func insertRoadTemplate(ctx context.Context, tx pgx.Tx, p access.Identity, r access.Resource, t metadata.Template, retired bool) error {
	started := time.Now()
	i, a, _, _ := p.Authority()
	if _, e := tx.Exec(ctx, `INSERT INTO routing.metadata_template_revisions(template_id,revision,canonical_document,document_sha256,retired,author_issuer,author_subject) VALUES($1,$2,$3,$4,$5,$6,$7)`, r.ID, r.Revision, t.JSON(), digest.Hex(t.JSON()), retired, i, a); e != nil {
		return templateFailure(ctx, httpapi.RoutingTemplateInsert, started, e)
	}
	if _, e := tx.Exec(ctx, `UPDATE routing.metadata_templates SET current_revision=$2 WHERE id=$1`, r.ID, r.Revision); e != nil {
		return templateFailure(ctx, httpapi.RoutingTemplateHead, started, e)
	}
	return nil
}
func (s Store) ReviseTemplate(ctx context.Context, p access.Identity, id, key string, expected int64, t metadata.Template, retired bool) (out access.Receipt, err error) {
	defer templateOperation(ctx, time.Now(), &err)
	if !uuid.MatchString(id) {
		return out, ErrInput
	}
	t, err = metadata.DecodeTemplate(bytes.NewReader(t.JSON()))
	if err != nil {
		return out, err
	}
	_, k, err := command(p, "roads:template-revise:v1", key)
	if err != nil {
		return out, err
	}
	body, _ := json.Marshal([]any{json.RawMessage(t.JSON()), retired})
	return s.authority.Mutate(ctx, p, access.Mutation{Key: k, Action: "edit", ID: id, Expected: expected, Body: body}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		started := time.Now()
		var wasRetired bool
		if e := tx.QueryRow(ctx, `SELECT v.retired FROM routing.metadata_templates t JOIN routing.metadata_template_revisions v ON (v.template_id,v.revision)=(t.id,t.current_revision) WHERE t.id=$1 FOR UPDATE OF t`, id).Scan(&wasRetired); e != nil {
			if errors.Is(e, pgx.ErrNoRows) {
				return access.ErrNotFound
			}
			return templateFailure(ctx, httpapi.RoutingTemplateRead, started, e)
		}
		if wasRetired {
			return &metadata.Issue{Status: 422, Code: "TEMPLATE_RETIRED"}
		}
		return insertRoadTemplate(ctx, tx, p, r, t, retired)
	})
}

func decodeRoadTemplate(ctx context.Context, raw []byte, hash string) (metadata.Template, error) {
	started := time.Now()
	t, e := metadata.DecodeTemplate(bytes.NewReader(raw))
	if e != nil || digest.Hex(raw) != hash {
		return metadata.Template{}, templateFailure(ctx, httpapi.RoutingTemplateIntegrity, started, access.ErrUnavailable)
	}
	return t, nil
}
func (s Store) ReadTemplate(ctx context.Context, p access.Identity, id string, revision int64) (out metadata.Template, err error) {
	defer templateOperation(ctx, time.Now(), &err)
	if !uuid.MatchString(id) || revision < 1 {
		return out, ErrInput
	}
	err = s.authority.Apply(ctx, p, "history", id, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		started := time.Now()
		var raw []byte
		var hash string
		if e := tx.QueryRow(ctx, `SELECT canonical_document,document_sha256 FROM routing.metadata_template_revisions WHERE template_id=$1 AND revision=$2`, r.ID, revision).Scan(&raw, &hash); e != nil {
			if errors.Is(e, pgx.ErrNoRows) {
				return access.ErrNotFound
			}
			return templateFailure(ctx, httpapi.RoutingTemplateRead, started, e)
		}
		var e error
		out, e = decodeRoadTemplate(ctx, raw, hash)
		return e
	})
	if err != nil {
		return metadata.Template{}, err
	}
	return out, nil
}
func (s Store) ListTemplates(ctx context.Context, p access.Identity, after string) (out metadata.Page, err error) {
	defer templateOperation(ctx, time.Now(), &err)
	if p == nil {
		return out, access.ErrUnauthenticated
	}
	if after != "" && !uuid.MatchString(after) {
		return out, ErrInput
	}
	out.Items = []metadata.Item{}
	err = s.authority.PageWhere(ctx, p, after, 21, `r.kind='metadata' AND EXISTS(SELECT FROM routing.metadata_templates t WHERE t.id=r.id)`, nil, func(_ context.Context, _ pgx.Tx, rs []access.Resource) error {
		for _, r := range rs {
			if len(out.Items) == 20 {
				out.NextAfter = out.Items[19].ID
				break
			}
			out.Items = append(out.Items, metadata.Item{ID: r.ID, Revision: r.Revision})
		}
		return nil
	})
	if err != nil {
		return metadata.Page{}, err
	}
	return out, nil
}

// Pin and lock the current authority/head before receipt replay as well as new
// effects. An old explicit revision is admitted while active; retirement denies
// all new content. Existing records keep resolving their immutable definition.
func validateRoadTemplate(ctx context.Context, tx pgx.Tx, p access.Identity, d metadata.Document) error {
	id, rev := roadTemplateRef(d)
	if id == "" {
		return nil
	}
	if !uuid.MatchString(id) {
		return ErrInput
	}
	started := time.Now()
	i, a, _, _ := p.Authority()
	var oi, oa string
	if e := tx.QueryRow(ctx, `SELECT r.owner_issuer,r.owner_subject FROM routing.resource_authorities r JOIN routing.metadata_templates t ON t.id=r.id WHERE r.id=$1 AND r.kind='metadata' FOR SHARE OF r`, id).Scan(&oi, &oa); e != nil {
		if errors.Is(e, pgx.ErrNoRows) {
			return access.ErrNotFound
		}
		return templateFailure(ctx, httpapi.RoutingTemplateAuthority, started, e)
	}
	if oi != i || oa != a {
		var ok bool
		if e := tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM routing.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3 AND 'read'=ANY(permissions))`, id, i, a).Scan(&ok); e != nil {
			return templateFailure(ctx, httpapi.RoutingTemplateAuthority, started, e)
		}
		if !ok {
			return access.ErrNotFound
		}
	}
	var raw []byte
	var hash string
	var retired bool
	if e := tx.QueryRow(ctx, `SELECT h.retired,v.canonical_document,v.document_sha256 FROM routing.metadata_templates t JOIN routing.metadata_template_revisions h ON (h.template_id,h.revision)=(t.id,t.current_revision) JOIN routing.metadata_template_revisions v ON v.template_id=t.id AND v.revision=$2 WHERE t.id=$1 FOR SHARE OF t`, id, rev).Scan(&retired, &raw, &hash); e != nil {
		if errors.Is(e, pgx.ErrNoRows) {
			return access.ErrNotFound
		}
		return templateFailure(ctx, httpapi.RoutingTemplateRead, started, e)
	}
	if retired {
		return &metadata.Issue{Status: 422, Code: "TEMPLATE_RETIRED"}
	}
	t, e := decodeRoadTemplate(ctx, raw, hash)
	if e != nil {
		return e
	}
	return d.Validate(t)
}
func roadTemplateRef(d metadata.Document) (string, int64) {
	var v struct {
		Template *struct {
			ID       string `json:"id"`
			Revision int64  `json:"revision"`
		} `json:"template"`
	}
	_ = json.Unmarshal(d.JSON(), &v) // DecodeRecord already checked the envelope.
	if v.Template == nil {
		return "", 0
	}
	return v.Template.ID, v.Template.Revision
}
