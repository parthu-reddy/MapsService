package discovery

import (
	"context"
	"encoding/json"
	"os"
	"sort"
	"strings"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/searchindex"
)

const EnglishPolicy = "english-source-one-edit-v1"
const englishCandidates = 128

// EnglishIndex is an immutable, operator-built source dictionary for the tiny
// inactive candidate. It cannot be supplied or changed through HTTP. It does
// not provide prefix autocomplete or infer translations/verified addresses.
type EnglishIndex struct {
	source, prepared, index string
	exact                   map[string][]string
	deletions               map[string][]englishTerm
}
type englishTerm struct{ text, id string }

func englishText(s string) string {
	s = strings.ToLower(s)
	var b strings.Builder
	for _, c := range s {
		switch {
		case c >= 'a' && c <= 'z', c >= '0' && c <= '9', c == '-', c == '\'':
			b.WriteRune(c)
		case c == ' ', c == ',':
			b.WriteByte(' ')
		default:
			return ""
		}
	}
	s = strings.Join(strings.Fields(b.String()), " ")
	if len(s) > QueryBytes {
		return ""
	}
	return s
}
func deletionKeys(s string) []string {
	set := map[string]bool{s: true}
	for i := range len(s) {
		set[s[:i]+s[i+1:]] = true
	}
	keys := make([]string, 0, len(set))
	for k := range set {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	return keys
}
func fuzzyName(s string) bool {
	if len(s) < 5 {
		return false
	}
	for _, c := range s {
		if c >= '0' && c <= '9' {
			return false
		}
	}
	return true
}
func oneEdit(a, b string) bool {
	if len(a) > len(b) {
		a, b = b, a
	}
	if len(b)-len(a) > 1 || a == b {
		return false
	}
	i, j, edits := 0, 0, 0
	for i < len(a) && j < len(b) {
		if a[i] == b[j] {
			i++
			j++
			continue
		}
		edits++
		if edits > 1 {
			return false
		}
		if len(a) == len(b) {
			i++
		}
		j++
	}
	return edits+len(b)-j == 1
}

func NewEnglishIndex(ctx context.Context, input *ingestion.OSM, root *os.Root) (*EnglishIndex, error) {
	if input == nil || root == nil || !input.Source.Synthetic || len(input.Public) > 1000 {
		return nil, problem(422, "INVALID_ENGLISH_INDEX")
	}
	raw, err := json.Marshal(input.Public)
	manifest, e := searchindex.Verify(ctx, root)
	if err != nil || e != nil || digest.Hex(raw) != input.PreparedSHA || digest.Hex(input.XML) != input.Source.SHA256 || manifest.Files["source.osm"] != input.Source.SHA256 || manifest.Files["osm-config.json"] != input.ConfigSHA {
		return nil, problem(409, "SOURCE_CONTEXT_MISMATCH")
	}
	x := &EnglishIndex{input.Source.SHA256, input.PreparedSHA, manifest.Release, map[string][]string{}, map[string][]englishTerm{}}
	aliases, keyBytes := 0, 0
	for _, f := range input.Public {
		if e := ctx.Err(); e != nil {
			return nil, e
		}
		names := map[string]bool{}
		if f.Name != nil {
			names[englishText(*f.Name)] = true
		}
		for k, v := range f.Names {
			if strings.EqualFold(k, "name:en") || strings.EqualFold(k, "name:en-IN") {
				names[englishText(v)] = true
			}
		}
		terms := map[string]bool{}
		for name := range names {
			if name == "" {
				continue
			}
			terms[name] = true
			if state := englishText(f.Address["addr:state"]); state != "" {
				terms[name+" "+state] = true
			}
		}
		if house, street := englishText(f.Address["addr:housenumber"]), englishText(f.Address["addr:street"]); house != "" && street != "" {
			terms[house+" "+street] = false // Addresses are exact-only: never correct a house number.
		}
		ordered := make([]string, 0, len(terms))
		for term := range terms {
			ordered = append(ordered, term)
		}
		sort.Strings(ordered)
		for _, term := range ordered {
			if len(term) > QueryBytes {
				continue
			}
			aliases++
			if aliases > 4000 {
				return nil, problem(422, "TOO_COMPLEX")
			}
			x.exact[term] = append(x.exact[term], f.ID)
			if terms[term] && fuzzyName(term) {
				for _, key := range deletionKeys(term) {
					keyBytes += len(key) + len(term) + len(f.ID)
					if keyBytes > 64<<20 {
						return nil, problem(422, "TOO_COMPLEX")
					}
					x.deletions[key] = append(x.deletions[key], englishTerm{term, f.ID})
				}
			}
		}
	}
	return x, nil
}

func (x *EnglishIndex) candidates(q string) (map[string]int, error) {
	ranks := map[string]int{}
	for _, id := range x.exact[q] {
		ranks[id] = 0
	}
	if fuzzyName(q) {
		for _, key := range deletionKeys(q) {
			for _, term := range x.deletions[key] {
				if _, exact := ranks[term.id]; !exact && oneEdit(q, term.text) {
					ranks[term.id] = 2
				}
				if len(ranks) > englishCandidates {
					return nil, problem(422, "SEARCH_REFINEMENT_REQUIRED")
				}
			}
		}
	}
	if len(ranks) > englishCandidates {
		return nil, problem(422, "SEARCH_REFINEMENT_REQUIRED")
	}
	return ranks, nil
}

func (s *Store) english(ctx context.Context, x *EnglishIndex, page Page, q string, limit int) (any, error) {
	q = englishText(q)
	if q == "" {
		if len(page.Features) > limit {
			page.Features = page.Features[:limit]
		}
		return page, nil
	}
	if x.source != page.Release.SourceSHA || x.prepared != page.Release.PreparedSHA || x.index != page.Release.Index {
		return nil, problem(409, "SOURCE_CONTEXT_MISMATCH")
	}
	ranks, e := x.candidates(q)
	if e != nil {
		return nil, e
	}
	ids := make([]string, 0, len(ranks))
	for id := range ranks {
		ids = append(ids, id)
	}
	sort.Strings(ids)
	return s.read(ctx, func(ctx context.Context, tx pgx.Tx, r Release) (any, error) {
		if r.ID != page.Release.ID || r.Index != x.index || r.SourceSHA != x.source || r.PreparedSHA != x.prepared {
			return nil, problem(409, "SOURCE_CONTEXT_MISMATCH")
		}
		found := map[string]bool{}
		for _, f := range page.Features {
			found[f.ID] = true
		}
		for _, id := range ids {
			if found[id] {
				continue
			}
			f, e := scan(tx.QueryRow(ctx, `SELECT `+projection+` FROM spatial.discovery_features f JOIN spatial.discovery_releases r ON r.id=f.release_id WHERE f.release_id=$1 AND f.feature_id=$2`, r.ID, id), false)
			if e != nil {
				return nil, problem(503, "SEARCH_UNAVAILABLE")
			}
			if f.Supported {
				page.Features = append(page.Features, f)
				found[id] = true
			}
		}
		priority := func(f Feature) int {
			if p, ok := ranks[f.ID]; ok {
				return p
			}
			return 1
		}
		sort.SliceStable(page.Features, func(i, j int) bool {
			a, b := priority(page.Features[i]), priority(page.Features[j])
			if a != b {
				return a < b
			}
			if a == 1 {
				return false
			} // Preserve native ordering for unmatched candidates.
			return page.Features[i].ID < page.Features[j].ID
		})
		if len(page.Features) > limit {
			page.Features = page.Features[:limit]
		}
		page.RankingPolicy = EnglishPolicy
		return page, nil
	})
}
