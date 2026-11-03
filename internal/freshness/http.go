// Package freshness projects source clocks and existing durable job results.
// It owns no scheduler, import engine, source admission or publication authority.
package freshness

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"html/template"
	"log/slog"
	"net/http"
	"regexp"
	"strings"
	"time"

	"mapsservice.local/maps/internal/jobs"
)

var ErrUnavailable = errors.New("FRESHNESS_UNAVAILABLE")
var hash = regexp.MustCompile(`^[a-f0-9]{64}$`)

type Clocks struct {
	Source            string     `json:"source"`
	SourceSHA256      string     `json:"source_sha256"`
	SourceEffective   *time.Time `json:"source_effective_at"`
	SourcePublished   *time.Time `json:"source_publication_at"`
	Acquired          time.Time  `json:"acquired_at"`
	Activated         time.Time  `json:"activated_at"`
	StaleAfterSeconds int64      `json:"stale_after_seconds"`
}
type Snapshot struct {
	Clocks
	Observed           time.Time  `json:"observed_at"`
	SourceAgeSeconds   *int64     `json:"source_age_seconds"`
	SourceAgeState     string     `json:"source_age_state"`
	LastSuccess        *time.Time `json:"last_success_at"`
	LatestAttempt      *time.Time `json:"latest_attempt_at"`
	LatestStatus       string     `json:"latest_attempt_status"`
	ProductionAdmitted bool       `json:"production_admitted"`
}
type Store struct {
	Clocks Clocks
	Jobs   func(context.Context) ([]jobs.State, error)
	Now    func() time.Time
	Logger *slog.Logger
}

func validTime(t time.Time) bool {
	_, offset := t.Zone()
	return !t.IsZero() && offset == 0 && t.Year() >= 2000 && t.Year() <= 2200
}
func (s Store) Read(ctx context.Context) (Snapshot, error) {
	c := s.Clocks
	if c.Source == "" || len(c.Source) > 200 || strings.ContainsAny(c.Source, "\r\n") || !hash.MatchString(c.SourceSHA256) || !validTime(c.Acquired) || !validTime(c.Activated) || c.StaleAfterSeconds < 1 || c.StaleAfterSeconds > 366*86400 || s.Jobs == nil {
		return Snapshot{}, ErrUnavailable
	}
	for _, t := range []*time.Time{c.SourceEffective, c.SourcePublished} {
		if t != nil && !validTime(*t) {
			return Snapshot{}, ErrUnavailable
		}
	}
	now := time.Now().UTC()
	if s.Now != nil {
		now = s.Now().UTC()
	}
	if !validTime(now) {
		return Snapshot{}, ErrUnavailable
	}
	for _, t := range []*time.Time{c.SourceEffective, c.SourcePublished, &c.Acquired, &c.Activated} {
		if t != nil && t.After(now) {
			return Snapshot{}, ErrUnavailable
		}
	}
	out := Snapshot{Clocks: c, Observed: now, SourceAgeState: "unknown", LatestStatus: "none"}
	if c.SourceEffective != nil {
		age := int64(now.Sub(*c.SourceEffective).Seconds())
		out.SourceAgeSeconds = &age
		out.SourceAgeState = "current"
		if age > c.StaleAfterSeconds {
			out.SourceAgeState = "stale"
		}
	}
	states, err := s.Jobs(ctx)
	if err != nil || len(states) > jobs.MaxJobs || ctx.Err() != nil {
		return Snapshot{}, ErrUnavailable
	}
	for _, state := range states {
		if state.SourceSHA != c.SourceSHA256 {
			continue
		}
		stamp, err := time.Parse(time.RFC3339Nano, state.UpdatedAt)
		if err != nil || !validTime(stamp) || stamp.After(now) {
			return Snapshot{}, ErrUnavailable
		}
		status := state.Status
		switch status {
		case "running", "paused", "failed", "cancelled", "interrupted", "succeeded", "cleaned":
		default:
			return Snapshot{}, ErrUnavailable
		}
		if out.LatestAttempt == nil || stamp.After(*out.LatestAttempt) {
			v := stamp
			out.LatestAttempt = &v
			out.LatestStatus = status
		}
		// Only an actually successful persisted terminal checkpoint may advance this
		// clock. A later acquisition/attempt/failure is never a freshness substitute.
		if status == "succeeded" && (out.LastSuccess == nil || stamp.After(*out.LastSuccess)) {
			v := stamp
			out.LastSuccess = &v
		}
	}
	return out, nil
}

var dashboard = template.Must(template.New("freshness").Funcs(template.FuncMap{"clock": func(t *time.Time) string {
	if t == nil {
		return "Unknown"
	}
	return t.UTC().Format(time.RFC3339Nano)
}}).Parse(dashboardSource))

const dashboardSource = `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Source freshness</title><body><main><h1>Source freshness</h1><p>{{.Source}}</p><p role="status">Source age: {{.SourceAgeState}}</p><table><caption>Independent source and update clocks (UTC)</caption><tbody><tr><th>Source effective time</th><td>{{clock .SourceEffective}}</td></tr><tr><th>Source publication time</th><td>{{clock .SourcePublished}}</td></tr><tr><th>Acquisition time</th><td>{{.Acquired.Format "2006-01-02T15:04:05Z07:00"}}</td></tr><tr><th>Activation time</th><td>{{.Activated.Format "2006-01-02T15:04:05Z07:00"}}</td></tr><tr><th>Last successful scheduled update</th><td>{{clock .LastSuccess}}</td></tr><tr><th>Latest scheduled attempt</th><td>{{clock .LatestAttempt}} · {{.LatestStatus}}</td></tr></tbody></table><p>Source age uses source effective time. Recent acquisition or activation does not establish recent source content. Unknown source time remains unknown.</p><p>Engineering source clocks do not grant source admission or production readiness.</p></main></body></html>`

func (s Store) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	started := time.Now()
	var entropy [16]byte
	_, _ = rand.Read(entropy[:])
	id := hex.EncodeToString(entropy[:])
	w.Header().Set("X-Request-ID", id)
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	w.Header().Set("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'; base-uri 'none'")
	if r.Method != "GET" && r.Method != "HEAD" {
		w.Header().Set("Allow", "GET, HEAD")
		http.Error(w, "Read-only freshness", 405)
		return
	}
	if r.URL.RawQuery != "" || r.URL.RawPath != "" || r.URL.ForceQuery || r.ContentLength > 0 || r.URL.Path != "/freshness" && r.URL.Path != "/api/freshness" {
		http.NotFound(w, r)
		return
	}
	ctx, cancel := context.WithTimeout(r.Context(), time.Second)
	defer cancel()
	snapshot, err := s.Read(ctx)
	if err != nil {
		logger := s.Logger
		if logger == nil {
			logger = slog.Default()
		}
		logger.Error("freshness_failed", "operation", "source_freshness", "stage", "durable_checkpoint_read", "request_id", id, "duration_seconds", time.Since(started).Seconds(), "error_kind", "source_unavailable")
		http.Error(w, "Source freshness unavailable", 503)
		return
	}
	if r.URL.Path == "/api/freshness" {
		w.Header().Set("Content-Type", "application/json")
		if r.Method == "GET" {
			_ = json.NewEncoder(w).Encode(snapshot)
		}
		return
	}
	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	if r.Method == "GET" {
		_ = dashboard.Execute(w, snapshot)
	}
}
