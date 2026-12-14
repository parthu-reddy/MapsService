package areas

import (
	"context"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

// Publish reviews the complete saved area document. Separate metadata records
// keep their own publication and current resource-level permissions.
func (s Repository) Publish(ctx context.Context, p access.Identity, id string, expected int64, key string) (access.Receipt, error) {
	return s.publication(ctx, p, id, expected, key, "publish")
}
func (s Repository) Withdraw(ctx context.Context, p access.Identity, id string, expected int64, key string) (access.Receipt, error) {
	return s.publication(ctx, p, id, expected, key, "withdraw")
}
func (s Repository) publication(parent context.Context, p access.Identity, id string, expected int64, key, operation string) (access.Receipt, error) {
	if !coverageUUID.MatchString(id) {
		return access.Receipt{}, issue(400, "MALFORMED_REQUEST")
	}
	k, err := operationKey(operation, key)
	if err != nil {
		return access.Receipt{}, err
	}
	ctx, cancel := context.WithTimeout(parent, 5*time.Second)
	defer cancel()
	started := time.Now()
	unavailable := func(err error) error {
		httpapi.DependencyFailure(ctx, httpapi.AreaPublicationWrite, started, err)
		return access.ErrUnavailable
	}
	receipt, err := s.Authority.Mutate(ctx, p, access.Mutation{ID: id, Kind: "area", Key: k, Action: operation, Expected: expected, Body: []byte(operation)}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != "area" {
			return access.ErrNotFound
		}
		var prior int64
		var lifecycle string
		if err := tx.QueryRow(ctx, `SELECT current_revision,lifecycle FROM spatial.area_records WHERE id=$1`, id).Scan(&prior, &lifecycle); err != nil {
			return unavailable(err)
		}
		old, err := loadSnapshot(ctx, tx, id, prior)
		if err != nil {
			return err
		}
		if lifecycle != "active" || old.Summary == nil {
			return issue(422, "AREA_PUBLICATION_UNAVAILABLE")
		}
		var reviewed bool
		if err = tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM spatial.area_publication_reviews WHERE area_id=$1 AND publication_revision=$2)`, id, prior).Scan(&reviewed); err != nil {
			return unavailable(err)
		}
		var content int64
		var authorIssuer, authorSubject, contentHash string
		if operation == "publish" {
			if reviewed && old.Operation == "publish" {
				return issue(409, "AREA_ALREADY_PUBLISHED")
			}
			if s.Validator == nil || old.Summary.Policy != validationPolicy || old.Summary.CoverageSnapshot != s.Validator.snapshot || old.Summary.SourceRelease != s.Validator.release || old.Summary.CoverageRelease != s.Validator.coverageRelease {
				return issue(409, "AREA_COVERAGE_CHANGED")
			}
			if err = tx.QueryRow(ctx, `SELECT revision,author_issuer,author_subject,document_sha256 FROM spatial.area_revisions WHERE area_id=$1 AND operation IN ('create','replace') ORDER BY revision DESC LIMIT 1`, id).Scan(&content, &authorIssuer, &authorSubject, &contentHash); err != nil {
				return unavailable(err)
			}
			issuer, subject, _, _ := p.Authority()
			if issuer == authorIssuer && subject == authorSubject {
				return issue(403, "DISTINCT_PUBLISHER_REQUIRED")
			}
			if contentHash != old.DocumentSHA256 {
				return issue(409, "AREA_CONTENT_CHANGED")
			}
			// Reuse the authority transaction and frozen current coverage. The immutable
			// validation binding already proves topology/metrics; do not check out a
			// second validator connection or repeat repair/topology work.
			var minX, minY, maxX, maxY float64
			if err = tx.QueryRow(ctx, `SELECT public.ST_XMin(canonical),public.ST_YMin(canonical),public.ST_XMax(canonical),public.ST_YMax(canonical) FROM spatial.area_revisions WHERE area_id=$1 AND revision=$2 AND geometry_state='validated'`, id, prior).Scan(&minX, &minY, &maxX, &maxY); err != nil {
				return unavailable(err)
			}
			ids, hashes := s.Validator.candidates(minX, minY, maxX, maxY)
			var cellsSame, covered bool
			if err = tx.QueryRow(ctx, `WITH g AS (SELECT canonical g FROM spatial.area_revisions WHERE area_id=$1 AND revision=$5 AND geometry_state='validated'), `+cellCoverage+` SELECT u.same,coalesce(public.ST_Covers(u.cov,g.g),false) FROM g,u`, id, s.Validator.release, ids, hashes, prior).Scan(&cellsSame, &covered); err != nil {
				return unavailable(err)
			}
			if !cellsSame {
				return unavailable(nil)
			}
			if !covered {
				return issue(422, "OUT_OF_COVERAGE")
			}
		} else if !reviewed || old.Operation != "publish" {
			return issue(409, "AREA_NOT_PUBLISHED")
		}
		issuer, subject, mfa, _ := p.Authority()
		if _, err = tx.Exec(ctx, `INSERT INTO spatial.area_revisions(area_id,revision,document,document_sha256,geometry_state,author_issuer,author_subject,canonical,canonical_document,geometry_summary,lifecycle,operation) SELECT area_id,$3,document,document_sha256,geometry_state,$4,$5,canonical,canonical_document,geometry_summary,'active',$6 FROM spatial.area_revisions WHERE area_id=$1 AND revision=$2`, id, prior, r.Revision, issuer, subject, operation); err != nil {
			return unavailable(err)
		}
		if operation == "publish" {
			if _, err = tx.Exec(ctx, `INSERT INTO spatial.area_publication_reviews(area_id,publication_revision,content_revision,document_sha256,reviewer_issuer,reviewer_subject,mfa_verified,reason_code) VALUES($1,$2,$3,$4,$5,$6,$7,'explicit_complete_area_publication')`, id, r.Revision, content, contentHash, issuer, subject, mfa); err != nil {
				return unavailable(err)
			}
		}
		if _, err = tx.Exec(ctx, `UPDATE spatial.area_records SET current_revision=$2 WHERE id=$1`, id, r.Revision); err != nil {
			return unavailable(err)
		}
		return nil
	})
	return receipt, revisionError(err)
}

// CanonicalSnapshotIn is for trusted composition after the caller has acquired
// the current area authority lock on tx. It does not authorize a request itself.
func CanonicalSnapshotIn(ctx context.Context, tx pgx.Tx, id string, revision int64) (Snapshot, error) {
	return loadSnapshot(ctx, tx, id, revision)
}
