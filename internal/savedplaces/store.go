package savedplaces

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"regexp"
	"strconv"
	"strings"
	"unicode"
	"unicode/utf8"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"mapsservice.local/maps/internal/access"
)

// Store is the spatial ledger's Repository.
type Store struct{ authority access.Store }

func NewStore(authority access.Store) Store { return Store{authority} }

const (
	resourceKind = access.PlaceKind
	// ownerLock seeds the advisory lock that serializes one owner's count of
	// active places with the write that adds one.
	ownerLock = 70202
)

var (
	keyPattern = regexp.MustCompile(`^[A-Za-z0-9_-]{16,128}$`)
	idPattern  = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)
	refPattern = regexp.MustCompile(`^osm:(?:node|way|relation):([1-9][0-9]{0,18})$`)
)

const columns = `id::text,label,kind,COALESCE(feature_ref,''),lon,lat,to_char(created_at AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS.US"Z"'),to_char(updated_at AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS.US"Z"')`

func scan(row pgx.Row, p *Place) error {
	return row.Scan(&p.ID, &p.Label, &p.Kind, &p.FeatureRef, &p.Point[0], &p.Point[1], &p.CreatedAt, &p.UpdatedAt)
}

func validate(in Input) error {
	if !utf8.ValidString(in.Label) || len(in.Label) > LabelBytes || strings.TrimSpace(in.Label) == "" || strings.IndexFunc(in.Label, unicode.IsControl) >= 0 {
		return ErrInput
	}
	if in.Kind != "home" && in.Kind != "work" && in.Kind != "starred" {
		return ErrInput
	}
	if in.FeatureRef != "" {
		parts := refPattern.FindStringSubmatch(in.FeatureRef)
		if parts == nil {
			return ErrInput
		}
		if _, err := strconv.ParseInt(parts[1], 10, 64); err != nil {
			return ErrInput
		}
	}
	lon, lat := in.Point[0], in.Point[1]
	// NaN fails every comparison, so the bounds also require finite values.
	if !(math.Abs(lon) <= 180 && math.Abs(lat) <= 90) {
		return ErrInput
	}
	return nil
}

func digest(parts ...any) string {
	raw, _ := json.Marshal(parts)
	sum := sha256.Sum256(raw)
	return hex.EncodeToString(sum[:])
}

func caller(p access.Identity) (issuer, subject string, err error) {
	if p == nil {
		return "", "", access.ErrUnauthenticated
	}
	issuer, subject, _, _ = p.Authority()
	return issuer, subject, nil
}

// command names one owner's mutation. The receipt key spans every place
// command, so a key spent on one cannot run another.
func command(p access.Identity, key string) (string, error) {
	if !keyPattern.MatchString(key) {
		return "", ErrInput
	}
	if p == nil {
		return "", access.ErrUnauthenticated
	}
	return digest("savedplaces:v1", key), nil
}

func newID(issuer, subject, key string) string {
	h := digest(issuer, subject, "savedplaces:create:v1", key)
	return fmt.Sprintf("%s-%s-8%s-a%s-%s", h[:8], h[8:12], h[13:16], h[17:20], h[20:32])
}

// storeError keeps driver text out of every answer. The single-kind index is
// the one database refusal a caller can act on.
func storeError(err error) error {
	if err == nil {
		return nil
	}
	var pg *pgconn.PgError
	if errors.As(err, &pg) && pg.Code == "23505" && pg.ConstraintName == "saved_place_single_kind" {
		return ErrKindTaken
	}
	return access.ErrUnavailable
}

// reserve holds the owner's lock through commit and refuses a full account.
func reserve(ctx context.Context, tx pgx.Tx, r access.Resource) error {
	if _, err := tx.Exec(ctx, `SELECT pg_advisory_xact_lock(hashtextextended($1,$2::bigint))`, digest(r.OwnerIssuer, r.OwnerSubject), int64(ownerLock)); err != nil {
		return access.ErrUnavailable
	}
	var active int
	if err := tx.QueryRow(ctx, `SELECT count(*) FROM spatial.saved_places WHERE owner_issuer=$1 AND owner_subject=$2 AND state='active'`, r.OwnerIssuer, r.OwnerSubject).Scan(&active); err != nil {
		return access.ErrUnavailable
	}
	if active >= MaxPlaces {
		return ErrLimit
	}
	return nil
}

func (s Store) Create(ctx context.Context, p access.Identity, key string, in Input) (access.Receipt, error) {
	if err := validate(in); err != nil {
		return access.Receipt{}, err
	}
	k, err := command(p, key)
	if err != nil {
		return access.Receipt{}, err
	}
	issuer, subject, err := caller(p)
	if err != nil {
		return access.Receipt{}, err
	}
	body, err := json.Marshal([]any{"create", in})
	if err != nil {
		return access.Receipt{}, ErrInput
	}
	return s.authority.Mutate(ctx, p, access.Mutation{Key: k, Action: "create", ID: newID(issuer, subject, key), Kind: resourceKind, Body: body},
		func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
			if err := reserve(ctx, tx, r); err != nil {
				return err
			}
			_, err := tx.Exec(ctx, `INSERT INTO spatial.saved_places(id,owner_issuer,owner_subject,kind,label,feature_ref,lon,lat) VALUES($1,$2,$3,$4,$5,NULLIF($6,''),$7,$8)`,
				r.ID, r.OwnerIssuer, r.OwnerSubject, in.Kind, in.Label, in.FeatureRef, in.Point[0], in.Point[1])
			return storeError(err)
		})
}

// change runs one command on an existing place. Its guard is checked before the
// receipt replay and the stale check: only the ledger owner passes, never a
// grant. archived reports the state the guard saw.
func (s Store) change(ctx context.Context, p access.Identity, op, id, key string, expected int64, in *Input, effect access.Effect) (receipt access.Receipt, archived bool, err error) {
	if !idPattern.MatchString(id) {
		return receipt, false, access.ErrNotFound
	}
	k, err := command(p, key)
	if err != nil {
		return receipt, false, err
	}
	issuer, subject, err := caller(p)
	if err != nil {
		return receipt, false, err
	}
	body, err := json.Marshal([]any{op, in})
	if err != nil {
		return receipt, false, ErrInput
	}
	guard := func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != resourceKind || r.OwnerIssuer != issuer || r.OwnerSubject != subject {
			return access.ErrNotFound
		}
		var state string
		if err := tx.QueryRow(ctx, `SELECT state FROM spatial.saved_places WHERE id=$1`, r.ID).Scan(&state); errors.Is(err, pgx.ErrNoRows) {
			return access.ErrNotFound
		} else if err != nil {
			return access.ErrUnavailable
		}
		archived = state != "active"
		if archived && op == "replace" {
			return access.ErrNotFound
		}
		return nil
	}
	receipt, err = s.authority.Mutate(ctx, p, access.Mutation{Key: k, Action: "edit", ID: id, Expected: expected, Body: body, Guard: guard}, effect)
	return receipt, archived, err
}

func (s Store) Replace(ctx context.Context, p access.Identity, id, key string, expected int64, in Input) (access.Receipt, error) {
	if err := validate(in); err != nil {
		return access.Receipt{}, err
	}
	receipt, _, err := s.change(ctx, p, "replace", id, key, expected, &in, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		_, err := tx.Exec(ctx, `UPDATE spatial.saved_places SET kind=$2,label=$3,feature_ref=NULLIF($4,''),lon=$5,lat=$6,updated_at=clock_timestamp() WHERE id=$1`,
			r.ID, in.Kind, in.Label, in.FeatureRef, in.Point[0], in.Point[1])
		return storeError(err)
	})
	return receipt, err
}

// Archive answers an archived place like an unknown ID, except to the replay of
// the command that archived it.
func (s Store) Archive(ctx context.Context, p access.Identity, id, key string, expected int64) (access.Receipt, error) {
	var already bool
	receipt, archived, err := s.change(ctx, p, "archive", id, key, expected, nil, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		tag, err := tx.Exec(ctx, `UPDATE spatial.saved_places SET state='archived',updated_at=clock_timestamp() WHERE id=$1 AND state='active'`, r.ID)
		if err != nil {
			return storeError(err)
		}
		already = tag.RowsAffected() != 1
		if already {
			return access.ErrNotFound
		}
		return nil
	})
	if err != nil && (archived || already) && !errors.Is(err, access.ErrUnavailable) && !errors.Is(err, access.ErrUnauthenticated) {
		err = access.ErrNotFound
	}
	return receipt, err
}

func (s Store) Restore(ctx context.Context, p access.Identity, id, key string, expected int64) (access.Receipt, error) {
	receipt, _, err := s.change(ctx, p, "restore", id, key, expected, nil, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		var state string
		if err := tx.QueryRow(ctx, `SELECT state FROM spatial.saved_places WHERE id=$1`, r.ID).Scan(&state); err != nil {
			return access.ErrUnavailable
		}
		if state == "active" {
			return ErrActive
		}
		if err := reserve(ctx, tx, r); err != nil {
			return err
		}
		_, err := tx.Exec(ctx, `UPDATE spatial.saved_places SET state='active',updated_at=clock_timestamp() WHERE id=$1`, r.ID)
		return storeError(err)
	})
	return receipt, err
}

func (s Store) Read(ctx context.Context, p access.Identity, id string) (Place, string, error) {
	issuer, subject, err := caller(p)
	if err != nil {
		return Place{}, "", err
	}
	if !idPattern.MatchString(id) {
		return Place{}, "", access.ErrNotFound
	}
	var out Place
	var key string
	err = s.authority.Apply(ctx, p, "read", id, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != resourceKind || r.OwnerIssuer != issuer || r.OwnerSubject != subject {
			return access.ErrNotFound
		}
		if err := scan(tx.QueryRow(ctx, `SELECT `+columns+` FROM spatial.saved_places WHERE id=$1 AND state='active'`, id), &out); errors.Is(err, pgx.ErrNoRows) {
			return access.ErrNotFound
		} else if err != nil {
			return access.ErrUnavailable
		}
		out.Revision = r.Revision
		key = digest("saved-place-representation-v1", issuer, subject, r.ID, r.Revision, r.Epoch)
		return nil
	})
	if err != nil {
		return Place{}, "", err
	}
	return out, key, nil
}

func (s Store) List(ctx context.Context, p access.Identity, after string, limit int) (Page, string, error) {
	issuer, subject, err := caller(p)
	if err != nil {
		return Page{}, "", err
	}
	if limit < 1 || limit > MaxPage || after != "" && !idPattern.MatchString(after) {
		return Page{}, "", ErrInput
	}
	var out Page
	var key string
	const owned = `r.kind='place' AND r.owner_issuer=$6 AND r.owner_subject=$7 AND EXISTS(SELECT FROM spatial.saved_places s WHERE s.id=r.id AND s.state='active')`
	err = s.authority.PageWhere(ctx, p, after, limit, owned, []any{issuer, subject}, func(ctx context.Context, tx pgx.Tx, resources []access.Resource) error {
		// An empty page reads as "you saved nothing": true for an account the
		// ledger has not seen, false for a blocked one, which is refused. The page
		// transaction holds the row lock.
		var active bool
		if err := tx.QueryRow(ctx, `SELECT active FROM spatial.actor_authorities WHERE issuer=$1 AND subject=$2`, issuer, subject).Scan(&active); errors.Is(err, pgx.ErrNoRows) {
			active = len(resources) == 0
		} else if err != nil {
			return access.ErrUnavailable
		}
		if !active {
			return access.ErrDenied
		}
		ids := make([]string, len(resources))
		for i, r := range resources {
			ids[i] = r.ID
		}
		rows, err := tx.Query(ctx, `SELECT `+columns+` FROM spatial.saved_places WHERE id=ANY($1::uuid[]) AND state='active' ORDER BY id`, ids)
		if err != nil {
			return access.ErrUnavailable
		}
		defer rows.Close()
		found := map[string]Place{}
		for rows.Next() {
			var place Place
			if scan(rows, &place) != nil {
				return access.ErrUnavailable
			}
			found[place.ID] = place
		}
		if rows.Err() != nil {
			return access.ErrUnavailable
		}
		out = Page{Items: []Place{}}
		versions := [][]any{}
		for _, r := range resources {
			place, ok := found[r.ID]
			if !ok {
				continue // Archived while this page waited for its lock.
			}
			place.Revision = r.Revision
			out.Items = append(out.Items, place)
			versions = append(versions, []any{r.ID, r.Revision, r.Epoch})
		}
		if len(resources) == limit {
			out.NextAfter = resources[limit-1].ID
		}
		key = digest("saved-places-page-v1", issuer, subject, after, limit, versions)
		return nil
	})
	if err != nil {
		return Page{}, "", err
	}
	return out, key, nil
}
