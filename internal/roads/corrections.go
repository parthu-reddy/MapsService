package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"math"
	"slices"
	"strconv"
	"strings"
	"unicode/utf8"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/geodesy"
	"mapsservice.local/maps/internal/platform/httpapi"
	"time"
)

func reviewReason(reason string) bool {
	return utf8.ValidString(reason) && len(reason) <= 1024 && strings.TrimSpace(reason) != "" && !strings.ContainsRune(reason, 0)
}

func reviewedMapping(old, proposed Selection) bool {
	if proposed.State() != "matched" || proposed.RoadID() != old.RoadID() || proposed.doc.Request.Scope != old.doc.Request.Scope || proposed.doc.Request.Direction != old.doc.Request.Direction {
		return false
	}
	for i := range 2 {
		if geodesy.Metres(old.doc.Request.Anchors[i], proposed.doc.Request.Anchors[i]) > AnchorToleranceMetres {
			return false
		}
	}
	// Compare every clipped polyline segment in both directions. Endpoint chords
	// omit bends and can approve a shortcut or an interior realignment.
	source, target := reviewTrace(old), reviewTrace(proposed)
	for _, pair := range [][2][]reviewSegment{{source, target}, {target, source}} {
		for _, segment := range pair[0] {
			if !reviewSegmentCovered(segment, pair[1]) {
				return false
			}
		}
	}

	return true
}

// reviewTrace clips at arc-length fractions using the same metric/interpolation
// as pointAt, retaining only vertices strictly inside the selected interval.
type reviewSegment struct {
	a, b Point
	edge Edge
}

func reviewTrace(s Selection) []reviewSegment {
	var out []reviewSegment
	for _, b := range s.doc.Bindings {
		shape := b.Edge.Shape
		if len(shape) == 0 {
			shape = b.Edge.Geometry[:]
		}
		total := 0.0
		for i := 1; i < len(shape); i++ {
			total += geodesy.Metres(shape[i-1], shape[i])
		}
		lo, hi := float64(min(b.From, b.To))/FractionScale*total, float64(max(b.From, b.To))/FractionScale*total
		points := []Point{pointAt(b.Edge, min(b.From, b.To))}
		at := 0.0
		for i := 1; i < len(shape)-1; i++ {
			at += geodesy.Metres(shape[i-1], shape[i])
			if at > lo && at < hi {
				points = append(points, shape[i])
			}
		}
		points = append(points, pointAt(b.Edge, max(b.From, b.To)))
		if b.From > b.To {
			slices.Reverse(points)
		}
		for i := 1; i < len(points); i++ {
			out = append(out, reviewSegment{points[i-1], points[i], b.Edge})
		}
	}
	return out
}

// A spherical distance is bounded above by the corresponding unscaled
// latitude/longitude Euclidean length. Its two-metre tubes are conservative at
// high latitudes: uncertain near misses require review, never wider admission.
// Each source segment must be continuously covered, not merely its vertices.
func reviewSegmentCovered(source reviewSegment, targets []reviewSegment) bool {
	const radius = AnchorToleranceMetres * 180 / (math.Pi * geodesy.EarthRadius)
	dx, dy := source.b[0]-source.a[0], source.b[1]-source.a[1]
	n := dx*dx + dy*dy
	intervals := [][2]float64{}
	for _, target := range targets {
		if source.edge.Carriageway != target.edge.Carriageway || source.edge.Level != target.edge.Level || source.edge.Forward != target.edge.Forward {
			continue
		}
		if n == 0 {
			tx, ty := target.b[0]-target.a[0], target.b[1]-target.a[1]
			f := 0.0
			if m := tx*tx + ty*ty; m > 0 {
				f = max(0, min(1, ((source.a[0]-target.a[0])*tx+(source.a[1]-target.a[1])*ty)/m))
			}
			if math.Hypot(source.a[0]-target.a[0]-f*tx, source.a[1]-target.a[1]-f*ty) <= radius {
				return true
			}
			continue
		}
		// Oppositely traversed geometry cannot silently reverse a reviewed scope.
		if dx*(target.b[0]-target.a[0])+dy*(target.b[1]-target.a[1]) <= 0 {
			continue
		}
		project := func(p Point) (float64, float64) {
			f := ((p[0]-source.a[0])*dx + (p[1]-source.a[1])*dy) / n
			return f, math.Hypot(p[0]-source.a[0]-f*dx, p[1]-source.a[1]-f*dy)
		}
		from, d1 := project(target.a)
		to, d2 := project(target.b)
		off := max(d1, d2)
		if off > radius {
			continue
		}
		padding := math.Sqrt(max(0, radius*radius-off*off) / n)
		intervals = append(intervals, [2]float64{min(from, to) - padding, max(from, to) + padding})
	}
	slices.SortFunc(intervals, func(a, b [2]float64) int {
		if a[0] < b[0] {
			return -1
		}
		if a[0] > b[0] {
			return 1
		}
		return 0
	})
	reached := 0.0
	for _, interval := range intervals {
		if interval[0] > reached {
			break
		}
		reached = max(reached, interval[1])
		if reached >= 1 {
			return true
		}
	}
	return false
}

// loadSelection restores the historical catalog, never interpreting old edge
// numbers in a newer graph. The caller holds the section authority lock.
func loadSelection(ctx context.Context, tx pgx.Tx, section string, revision int64) (Selection, error) {
	var raw, cat []byte
	var dh, ch string
	if e := tx.QueryRow(ctx, `SELECT v.canonical_document,v.document_sha256,c.canonical_document,c.catalog_sha256 FROM routing.road_section_revisions v JOIN routing.road_graph_catalogs c ON (c.graph_release,c.profile_release,c.catalog_sha256)=(v.graph_release,v.profile_release,v.catalog_sha256) WHERE v.section_id=$1 AND v.revision=$2`, section, revision).Scan(&raw, &dh, &cat, &ch); e != nil {
		return Selection{}, access.ErrNotFound
	}
	if digest.Hex(raw) != dh || digest.Hex(cat) != ch {
		return Selection{}, access.ErrUnavailable
	}
	var doc CatalogDocument
	if json.Unmarshal(cat, &doc) != nil {
		return Selection{}, access.ErrUnavailable
	}
	c, e := NewCatalog(doc)
	if e != nil || c.hash != ch {
		return Selection{}, access.ErrUnavailable
	}
	return c.restore(raw)
}

// ReviewRebinding is a synchronous domain review, not a release-switching job.
// Every graph change needs this explicit current-editor decision and reason.
// Quarantine appends the old scope as review-required, suppressing enrichment
// on both graphs. Accepted mappings keep identity but never migrate records or
// publication implicitly. Large realignments require a new explicit selection.
func (s Store) ReviewRebinding(ctx context.Context, p access.Identity, section, key string, expected int64, decision, reason string, candidate *Request) (out access.Receipt, err error) {
	defer roadMetadataOperation(ctx, httpapi.RoadMetadataReview, time.Now(), &err)
	if !uuid.MatchString(section) || !reviewReason(reason) || (decision != "accept" && decision != "quarantine") || decision == "accept" && candidate == nil {
		return access.Receipt{}, ErrInput
	}
	var proposed Selection
	var e error
	if candidate != nil {
		proposed, e = s.catalog.Resolve(*candidate)
		if e != nil {
			return access.Receipt{}, e
		}
	}
	_, k, e := command(p, "roads:review-rebinding:v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	body, _ := json.Marshal([]any{decision, reason, json.RawMessage(s.catalog.JSON()), candidate})
	return s.authority.Mutate(ctx, p, access.Mutation{Key: k, Action: "edit", ID: section, Expected: expected, Body: body}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if e := s.checkCatalog(ctx, tx); e != nil {
			return e
		}
		old, e := loadSelection(ctx, tx, section, expected)
		if e != nil {
			return e
		}
		if e := related(ctx, tx, p, old.RoadID(), "edit"); e != nil {
			return e
		}
		if old.doc.Graph == s.catalog.doc.Graph && old.doc.Profile == s.catalog.doc.Profile {
			return ErrInput
		}
		next := proposed
		if decision == "accept" {
			if !reviewedMapping(old, proposed) {
				return ErrReview
			}
		} else {
			var cd CatalogDocument
			var raw []byte
			if e := tx.QueryRow(ctx, `SELECT canonical_document FROM routing.road_graph_catalogs WHERE graph_release=$1 AND profile_release=$2 AND catalog_sha256=$3`, old.doc.Graph, old.doc.Profile, old.doc.CatalogSHA256).Scan(&raw); e != nil || json.Unmarshal(raw, &cd) != nil {
				return access.ErrUnavailable
			}
			c, e := NewCatalog(cd)
			if e != nil {
				return e
			}
			req := old.doc.Request
			req.Method = "noisy_trace"
			next, e = c.Resolve(req)
			if e != nil {
				return e
			}
		}
		if e := s.insert(ctx, tx, p, r, next); e != nil {
			return e
		}
		var proposal any
		if candidate != nil {
			proposal = proposed.JSON()
		}
		if _, e := tx.Exec(ctx, `INSERT INTO routing.road_rebinding_reviews(section_id,revision,source_revision,target_graph,target_profile,target_catalog_sha256,decision,reason,candidate) VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9)`, section, r.Revision, expected, s.catalog.doc.Graph, s.catalog.doc.Profile, s.catalog.hash, decision, reason, proposal); e != nil {
			return access.ErrUnavailable
		}
		_, e = tx.Exec(ctx, `UPDATE routing.road_sections SET current_revision=$2 WHERE id=$1`, section, r.Revision)
		if e != nil {
			return access.ErrUnavailable
		}
		return nil
	})
}

// CorrectMetadataBinding keeps record identity/content and creates a private
// draft on the explicitly reviewed current section. Publication is separate.
func (s Store) CorrectMetadataBinding(ctx context.Context, p access.Identity, id, key string, expected, target int64, reason string) (out access.Receipt, err error) {
	defer roadMetadataOperation(ctx, httpapi.RoadMetadataCorrection, time.Now(), &err)
	if !uuid.MatchString(id) || target < 1 || !reviewReason(reason) {
		return access.Receipt{}, ErrInput
	}
	_, k, e := command(p, "roads:metadata-binding-correction:v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	body, _ := json.Marshal([]any{target, reason})
	var sid string
	var previous int64
	var corrected metadata.Document
	guard := func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if expected <= 0 {
			return access.ErrPreconditionRequired
		}
		if expected > r.Revision {
			return access.ErrStale
		}
		started := time.Now()
		var raw []byte
		var hash string
		// The original immutable revision is also the source on receipt replay.
		// Loading the current head would reinterpret a successful correction as a
		// no-op (or validate a later editor's unrelated content/template).
		if e := tx.QueryRow(ctx, `SELECT section_id::text,section_revision,canonical_document,document_sha256 FROM routing.metadata_revisions WHERE record_id=$1 AND revision=$2`, id, expected).Scan(&sid, &previous, &raw, &hash); e != nil {
			if errors.Is(e, pgx.ErrNoRows) {
				return access.ErrNotFound
			}
			return roadMetadataFailure(ctx, httpapi.RoadMetadataRead, started, e)
		}
		if digest.Hex(raw) != hash {
			return roadMetadataFailure(ctx, httpapi.RoadMetadataIntegrity, started, access.ErrUnavailable)
		}
		if target == previous {
			return ErrReview
		}
		if e := s.currentMetadataSection(ctx, tx, p, sid, target, "edit"); e != nil {
			if errors.Is(e, access.ErrStale) || errors.Is(e, ErrGraph) {
				return ErrReview
			}
			return e
		}
		var reviewed bool
		if e := tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM routing.road_rebinding_reviews WHERE section_id=$1 AND revision=$2 AND decision='accept')`, sid, target).Scan(&reviewed); e != nil {
			return roadMetadataFailure(ctx, httpapi.RoadMetadataReview, started, e)
		}
		if !reviewed {
			return ErrReview
		}
		var fields map[string]json.RawMessage
		if json.Unmarshal(raw, &fields) != nil {
			return roadMetadataFailure(ctx, httpapi.RoadMetadataIntegrity, started, access.ErrUnavailable)
		}
		fields["subject_revision"], _ = json.Marshal(strconv.FormatInt(target, 10))
		raw, e = json.Marshal(fields)
		if e != nil {
			return access.ErrUnavailable
		}
		d, e := metadata.DecodeRecord(bytes.NewReader(raw))
		if e != nil {
			return e
		}
		if e = validateRoadTemplate(ctx, tx, p, d); e != nil {
			return e
		}
		corrected = d
		return nil
	}
	return s.authority.Mutate(ctx, p, access.Mutation{Key: k, Action: "edit", ID: id, Expected: expected, Body: body, Guard: guard}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		started := time.Now()
		if _, e = tx.Exec(ctx, `UPDATE routing.resource_authorities SET visibility='private',publication='draft' WHERE id=$1`, id); e != nil {
			return roadMetadataFailure(ctx, httpapi.RoadMetadataCorrection, started, e)
		}
		if e = insertMetadata(ctx, tx, p, r, sid, target, corrected.JSON(), "draft"); e != nil {
			return e
		}
		_, e = tx.Exec(ctx, `INSERT INTO routing.metadata_binding_corrections(record_id,revision,previous_section_revision,reason) VALUES($1,$2,$3,$4)`, id, r.Revision, previous, reason)
		if e != nil {
			return roadMetadataFailure(ctx, httpapi.RoadMetadataCorrection, started, e)
		}
		return nil
	})
}
