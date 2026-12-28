package routingcontrols

import (
	"bytes"
	"context"
	"encoding/json"
	"sort"
	"time"

	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/roads"
)

// Support and Legality are trusted engine-release evidence, never browser input.
// Unknown restrictions fail closed. Physical limits combine with vehicle height
// before an edge preference can reach the engine (including initial edges).
type Support struct{ Vehicle, Polygon, Preference, Partial bool }
type Legality struct {
	Allowed       bool
	MaximumHeight float64
}
type Compiler struct {
	catalog     *roads.Catalog
	doc         roads.CatalogDocument
	support     Support
	legal       map[string]Legality
	fingerprint string
}

func (c *Compiler) Fingerprint() string {
	if c == nil {
		return ""
	}
	return c.fingerprint
}

func NewCompiler(c *roads.Catalog, s Support, legal map[string]Legality) (*Compiler, error) {
	if c == nil {
		return nil, ErrGraph
	}
	out := &Compiler{catalog: c, support: s, legal: map[string]Legality{}}
	if json.Unmarshal(c.JSON(), &out.doc) != nil {
		return nil, ErrGraph
	}
	for k, v := range legal {
		if !finite(v.MaximumHeight) || v.MaximumHeight < 0 {
			return nil, ErrInput
		}
		out.legal[k] = v
	}
	evidence, _ := json.Marshal(struct {
		Catalog  string
		Support  Support
		Legality map[string]Legality
	}{c.Hash(), s, out.legal})
	out.fingerprint = digest.Hex(evidence)
	return out, nil
}

type Factor struct {
	Edge   string  `json:"edge_id"`
	From   int     `json:"from_ppm"`
	To     int     `json:"to_ppm"`
	Factor float64 `json:"factor"`
}
type Payload struct {
	Height   float64   `json:"height_metres,omitempty"`
	Polygons [][]Point `json:"exclude_polygons,omitempty"`
	Factors  []Factor  `json:"cost_factor_edges,omitempty"`
}
type Revision struct {
	ID       string `json:"id"`
	Revision int64  `json:"revision"`
}
type Policy struct {
	Graph             string     `json:"graph_release"`
	ProfileRelease    string     `json:"profile_release"`
	CompilerHash      string     `json:"compiler_sha256"`
	CatalogHash       string     `json:"catalog_sha256"`
	Profile           string     `json:"profile"`
	Epoch             int64      `json:"control_epoch"`
	Departure         string     `json:"depart_at"`
	TemporalSemantics string     `json:"temporal_semantics"`
	Revisions         []Revision `json:"control_revisions"`
	Payload           Payload    `json:"payload"`
	PayloadHash       string     `json:"payload_sha256"`
}

// Accepted is opaque and immutable. Only Compile can construct it; consumers
// receive copies. It pins one accepted context across expiry and withdrawal.
type Accepted struct {
	raw []byte
	key string
}

func (a Accepted) JSON() []byte     { return bytes.Clone(a.raw) }
func (a Accepted) CacheKey() string { return a.key }
func (a Accepted) Policy() Policy   { var p Policy; _ = json.Unmarshal(a.raw, &p); return p }

// RouteCacheKey binds every route input (including visibility and waypoints)
// plus this exact accepted policy. Callers cannot cache on epoch alone.
func (a Accepted) RouteCacheKey(canonicalRequest []byte) string {
	return digest.Hex(append([]byte(a.key+"\x00"), canonicalRequest...))
}

type selected struct {
	rule  Rule
	ref   Revision
	spans []roads.Span
}

func (c *Compiler) one(ctx context.Context, r Rule, spans []roads.Span) (Payload, error) {
	if e := ctx.Err(); e != nil {
		return Payload{}, e
	}
	r, _, e := r.canonical()
	if e != nil {
		return Payload{}, e
	}
	if c == nil || r.Graph != c.doc.Graph || r.ProfileRelease != c.doc.Profile {
		return Payload{}, ErrGraph
	}
	p := Payload{}
	switch r.Kind {
	case "vehicle_constraints":
		if !c.support.Vehicle {
			return p, ErrUnsupported
		}
		p.Height = r.Height
	case "polygon_exclusion":
		if !c.support.Polygon {
			return p, ErrUnsupported
		}
		p.Polygons = [][]Point{r.Polygon}
	case "road_preference":
		if !c.support.Preference || len(spans) == 0 {
			return p, ErrUnsupported
		}
		if len(spans) > 128 {
			return p, ErrLimit
		}
		for _, s := range spans {
			if s.From == s.To {
				return p, ErrUnsupported
			}
			if (s.From != 0 && s.From != roads.FractionScale || s.To != 0 && s.To != roads.FractionScale) && !c.support.Partial {
				return p, ErrUnsupported
			}
			found := false
			for _, edge := range c.doc.Edges {
				if edge.ID == s.EdgeID {
					found = true
					if s.From < 0 || s.To < 0 || s.From > roads.FractionScale || s.To > roads.FractionScale || edge.Forward != (s.From < s.To) {
						return p, ErrGraph
					}
					break
				}
			}
			if !found {
				return p, ErrGraph
			}
			p.Factors = append(p.Factors, Factor{s.EdgeID, s.From, s.To, r.Factor})
		}
	}
	return p, nil
}
func (c *Compiler) combine(ctx context.Context, rows []selected, p string) (Payload, error) {
	if len(rows) > MaxRules {
		return Payload{}, ErrLimit
	}
	out := Payload{}
	for _, row := range rows {
		one, e := c.one(ctx, row.rule, row.spans)
		if e != nil {
			return out, e
		}
		if one.Height > 0 {
			if out.Height > 0 {
				return out, ErrConflict
			}
			out.Height = one.Height
		}
		out.Polygons = append(out.Polygons, one.Polygons...)
		for _, f := range one.Factors {
			for _, old := range out.Factors {
				if f.Edge == old.Edge && max(min(f.From, f.To), min(old.From, old.To)) < min(max(f.From, f.To), max(old.From, old.To)) {
					return out, ErrConflict
				}
			}
			out.Factors = append(out.Factors, f)
		}
		if len(out.Factors) > 128 {
			return out, ErrLimit
		}
	}
	height := out.Height
	if height == 0 {
		if p == "truck" {
			height = 4.11
		} else if p == "car" {
			height = 1.9
		}
	}
	for _, f := range out.Factors {
		rule, ok := c.legal[p+":"+f.Edge]
		if !ok {
			return out, ErrUnsupported
		}
		if !rule.Allowed || rule.MaximumHeight > 0 && height > rule.MaximumHeight {
			return out, ErrConflict
		}
	}
	sort.Slice(out.Factors, func(i, j int) bool {
		a, b := out.Factors[i], out.Factors[j]
		if a.Edge != b.Edge {
			return a.Edge < b.Edge
		}
		return a.From < b.From
	})
	return out, nil
}
func pin(c *Compiler, rows []selected, p string, epoch int64, departure time.Time, payload Payload) Accepted {
	refs := []Revision{}
	for _, r := range rows {
		refs = append(refs, r.ref)
	}
	b, _ := json.Marshal(payload)
	policy := Policy{Graph: c.doc.Graph, ProfileRelease: c.doc.Profile, CompilerHash: c.fingerprint, CatalogHash: c.catalog.Hash(), Profile: p, Epoch: epoch, Departure: departure.UTC().Format(time.RFC3339Nano), TemporalSemantics: "approval_at_acceptance;validity_at_departure;no_per_edge_time", Revisions: refs, Payload: payload, PayloadHash: digest.Hex(b)}
	b, _ = json.Marshal(policy)
	return Accepted{b, digest.Hex(b)}
}
