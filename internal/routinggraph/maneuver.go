package routinggraph

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"log/slog"
	"slices"
	"strings"
	"time"

	"mapsservice.local/maps/internal/platform/httpapi"
)

//go:generate go run generate_maneuver_types.go

const (
	streetNameLimit     = 4
	streetNameBytes     = 256
	roundaboutExitLimit = 99
	viaLimit            = 2
)

// RouteSummary names the streets that cover the longest distance of a route.
type RouteSummary struct {
	Via []string `json:"via"`
}

// maneuverType maps an engine value to its word. An unknown value is "continue".
func maneuverType(value int64) (string, bool) {
	if word, ok := maneuverTypes[value]; ok {
		return word, true
	}
	return "continue", false
}

// streetNames drops blank, repeated and oversized names, then keeps the first four.
func streetNames(names []string) []string {
	out := make([]string, 0, min(len(names), streetNameLimit))
	for _, name := range names {
		if len(out) == streetNameLimit {
			break
		}
		if strings.TrimSpace(name) == "" || len(name) > streetNameBytes || slices.Contains(out, name) {
			continue
		}
		out = append(out, name)
	}
	return out
}

func exitCount(n int) int {
	if n < 1 || n > roundaboutExitLimit {
		return 0
	}
	return n
}

// routeVia sums distance under each maneuver's first street name and returns
// the longest two; ties keep travel order.
func routeVia(legs []Leg) []string {
	var names []string
	total := map[string]float64{}
	for _, leg := range legs {
		for _, m := range leg.Maneuvers {
			if len(m.StreetNames) == 0 {
				continue
			}
			name := m.StreetNames[0]
			if _, ok := total[name]; !ok {
				names = append(names, name)
			}
			total[name] += m.Distance
		}
	}
	names = slices.DeleteFunc(names, func(name string) bool { return total[name] <= 0 })
	slices.SortStableFunc(names, func(a, b string) int {
		switch {
		case total[a] > total[b]:
			return -1
		case total[a] < total[b]:
			return 1
		}
		return 0
	})
	return append(make([]string, 0, viaLimit), names[:min(len(names), viaLimit)]...)
}

// sayable reports whether each text for speech is short enough to be spoken before
// a turn. The engine leaves some out.
func sayable(texts ...string) bool {
	return !slices.ContainsFunc(texts, func(text string) bool { return len(text) > 512 })
}

// DetailsValid reports whether the maneuver details and summary are ones the
// parser can produce.
func (r Route) DetailsValid() bool {
	known := map[string]bool{}
	for _, word := range maneuverTypes {
		known[word] = true
	}
	for _, leg := range r.Legs {
		for _, m := range leg.Maneuvers {
			if !known[m.Type] || m.StreetNames == nil || !slices.Equal(m.StreetNames, streetNames(m.StreetNames)) || m.RoundaboutExitCount != exitCount(m.RoundaboutExitCount) || !sayable(m.SayAhead, m.SayNow, m.SayAfter) {
				return false
			}
		}
	}
	return r.Summary.Via != nil && slices.Equal(r.Summary.Via, routeVia(r.Legs))
}

// logUnknownManeuvers records one line per parsed route answer, with counts and
// the engine number only.
func logUnknownManeuvers(ctx context.Context, count int, first int64, started time.Time) {
	logger, id := httpapi.RequestDiagnostics(ctx)
	if id == "" {
		var b [16]byte
		_, _ = rand.Read(b[:])
		logger, id = slog.Default(), hex.EncodeToString(b[:])
	}
	logger.Warn("unknown route maneuver type", "operation", "route_answer", "stage", "maneuver_type", "error_kind", "unknown_maneuver_type", "request_id", id, "maneuvers", count, "engine_type", first, "duration_seconds", time.Since(started).Seconds())
}
