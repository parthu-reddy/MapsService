package areas

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"regexp"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
)

type Store struct{ Authority access.Store }

var keyPattern = regexp.MustCompile(`^[A-Za-z0-9_-]{16,128}$`)

// CreateDraft persists one immutable unvalidated snapshot. There is no public
// adapter or publish operation here. Authority comes from the existing trusted
// identity interface; this method cannot provision or approve an account.
func (s Store) CreateDraft(ctx context.Context, p access.Identity, key string, d Document) (access.Receipt, error) {
	if !keyPattern.MatchString(key) {
		return access.Receipt{}, issue(400, "MALFORMED_REQUEST")
	}
	// Validate even the zero value. The caller cannot edit private document
	// bytes, and canonicalization yields stable object-order/whitespace retries.
	valid, err := Decode(bytes.NewReader(d.raw))
	if err != nil {
		return access.Receipt{}, err
	}
	if p == nil {
		return access.Receipt{}, access.ErrUnauthenticated
	}
	issuer, subject, _, _ := p.Authority()
	identity, _ := json.Marshal([]string{issuer, subject, "area:create-draft:v1", key})
	idHash := sha256.Sum256(identity)
	idHash[6] = (idHash[6] & 15) | 0x80
	idHash[8] = (idHash[8] & 63) | 0x80
	id := fmt.Sprintf("%x-%x-%x-%x-%x", idHash[:4], idHash[4:6], idHash[6:8], idHash[8:10], idHash[10:16])
	keyHash := sha256.Sum256([]byte("area:create-draft:v1\x00" + key))
	bodyHash := sha256.Sum256(valid.raw)
	return s.Authority.Mutate(ctx, p, access.Mutation{Key: hex.EncodeToString(keyHash[:]), Action: "create", ID: id, Kind: "area", Body: valid.raw}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != "area" || r.Visibility != "private" || r.Publication != "draft" || r.Revision != 1 {
			return access.ErrDenied
		}
		if _, err := tx.Exec(ctx, `INSERT INTO spatial.area_records(id) VALUES($1)`, r.ID); err != nil {
			return access.ErrUnavailable
		}
		_, err := tx.Exec(ctx, `INSERT INTO spatial.area_revisions(area_id,revision,document,document_sha256,author_issuer,author_subject) VALUES($1,1,$2::jsonb,$3,$4,$5)`, r.ID, string(valid.raw), hex.EncodeToString(bodyHash[:]), r.OwnerIssuer, r.OwnerSubject)
		if err != nil {
			return access.ErrUnavailable
		}
		return nil
	})
}
