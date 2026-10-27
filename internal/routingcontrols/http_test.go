package routingcontrols

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

type commandPrincipal string

func (p commandPrincipal) Authority() (string, string, bool, time.Time) {
	return "urn:fixture", string(p), true, time.Now().Add(time.Hour)
}

type commandProbe struct {
	calls       int
	op, id, key string
	revision    int64
	actor       access.Identity
	err         error
}

func (p *commandProbe) result(ctx context.Context, a access.Identity, op, id, key string, rev int64) (access.Receipt, error) {
	p.calls++
	p.actor, p.op, p.id, p.key, p.revision = a, op, id, key, rev
	if d, ok := ctx.Deadline(); !ok || time.Until(d) > 2*time.Second {
		panic("unbounded command")
	}
	return access.Receipt{ResourceID: controlID, Revision: 7}, p.err
}
func (p *commandProbe) Propose(c context.Context, a access.Identity, k string, r Rule) (access.Receipt, error) {
	return p.result(c, a, "propose", "", k, 0)
}
func (p *commandProbe) Revise(c context.Context, a access.Identity, id, k string, v int64, r Rule) (access.Receipt, error) {
	return p.result(c, a, "revise", id, k, v)
}
func (p *commandProbe) Approve(c context.Context, a access.Identity, id, k string, v int64) (access.Receipt, error) {
	return p.result(c, a, "approve", id, k, v)
}
func (p *commandProbe) Withdraw(c context.Context, a access.Identity, id, k string, v int64) (access.Receipt, error) {
	return p.result(c, a, "withdraw", id, k, v)
}

const controlID = "10000000-0000-4000-8000-000000000001"

// Transport admission is distinct from store effects: malformed requests must
// never enter a transaction and browser fields must not choose a principal.
func TestControlCommandTransportAdmissionAndPinnedPreconditions(t *testing.T) {
	raw, _ := json.Marshal(base())
	rule := string(raw)
	root := "/api/v1/routing-controls"
	for _, tc := range []struct {
		name, method, path, body, tag, key, media string
		status                                    int
		op                                        string
	}{
		{"propose", "POST", root, rule, "", "control-command-01", "application/json", 200, "propose"},
		{"revise", "PUT", root + "/" + controlID, rule, ControlETag(controlID, 3), "control-command-01", "application/json", 200, "revise"},
		{"approve", "POST", root + "/" + controlID + "/approve", `{}`, ControlETag(controlID, 3), "control-command-01", "application/json", 200, "approve"},
		{"withdraw", "POST", root + "/" + controlID + "/withdraw", `{}`, ControlETag(controlID, 3), "control-command-01", "application/json", 200, "withdraw"},
		{"missing", "PUT", root + "/" + controlID, rule, "", "control-command-01", "application/json", 428, ""},
		{"weak", "PUT", root + "/" + controlID, rule, "W/" + ControlETag(controlID, 3), "control-command-01", "application/json", 412, ""},
		{"other-resource", "PUT", root + "/" + controlID, rule, ControlETag("20000000-0000-4000-8000-000000000002", 3), "control-command-01", "application/json", 412, ""},
		{"null", "PUT", root + "/" + controlID, rule, "null", "control-command-01", "application/json", 412, ""},
		{"list", "PUT", root + "/" + controlID, rule, ControlETag(controlID, 3) + ", " + ControlETag(controlID, 4), "control-command-01", "application/json", 412, ""},
		{"leading-zero", "PUT", root + "/" + controlID, rule, `"control:` + controlID + `:03"`, "control-command-01", "application/json", 412, ""},
		{"short-key", "POST", root, rule, "", "short", "application/json", 400, ""},
		{"unknown", "POST", root, rule[:len(rule)-1] + `,"actor":"publisher"}`, "", "control-command-01", "application/json", 400, ""},
		{"duplicate", "POST", root, `{"kind":"x","kind":"x"}`, "", "control-command-01", "application/json", 400, ""},
		{"decision-payload", "POST", root + "/" + controlID + "/approve", `{"actor":"publisher"}`, ControlETag(controlID, 3), "control-command-01", "application/json", 400, ""},
		{"query", "POST", root + "?actor=publisher", rule, "", "control-command-01", "application/json", 400, ""},
		{"path", "POST", root + "/bad/approve", `{}`, "", "control-command-01", "application/json", 404, ""},
		{"method", "GET", root, rule, "", "control-command-01", "application/json", 405, ""},
		{"media", "POST", root, rule, "", "control-command-01", "text/plain", 415, ""},
		{"body", "POST", root, strings.Repeat(" ", MaxBytes+1), "", "control-command-01", "application/json", 413, ""},
	} {
		t.Run(tc.name, func(t *testing.T) {
			p := &commandProbe{}
			a := commandPrincipal("current-a")
			h := CandidateHandler(p, func(*http.Request) access.Identity { return a })
			q := httptest.NewRequest(tc.method, tc.path, strings.NewReader(tc.body))
			q.Header.Set("Content-Type", tc.media)
			q.Header.Set("If-Match", tc.tag)
			q.Header.Set("Idempotency-Key", tc.key)
			q.Header.Set("X-Actor", "forged-publisher")
			w := httptest.NewRecorder()
			h.ServeHTTP(w, q)
			if w.Code != tc.status {
				t.Fatalf("status %d: %s", w.Code, w.Body.String())
			}
			if tc.op == "" {
				if p.calls != 0 {
					t.Fatal("invalid request reached store")
				}
			} else if p.calls != 1 || p.op != tc.op || p.actor != a || p.key != tc.key || tc.op != "propose" && (p.id != controlID || p.revision != 3) || w.Header().Get("ETag") != ControlETag(controlID, 7) {
				t.Fatal("command identity/precondition", p)
			}
			if w.Header().Get("Cache-Control") != "private, no-store" {
				t.Fatal("private response cached")
			}
		})
	}
	// Exact decimal factor bounds are checked before float rounding. Syntax and
	// non-JSON numbers remain400; finite out-of-range coefficients are422.
	r := base()
	r.Kind = "road_preference"
	r.Polygon = nil
	r.Section = controlID
	r.SectionRevision = 1
	r.Factor = 1
	raw, _ = json.Marshal(r)
	for _, tc := range []struct {
		number string
		status int
	}{{"0", 422}, {"-1", 422}, {"0.09999999999999999999", 422}, {"100.00000000000000001", 422}, {"NaN", 400}, {"Infinity", 400}, {"0.1", 200}, {"100", 200}} {
		p := &commandProbe{}
		body := strings.Replace(string(raw), `"factor":1}`, `"factor":`+tc.number+`}`, 1)
		q := httptest.NewRequest("POST", root, strings.NewReader(body))
		q.Header.Set("Content-Type", "application/json")
		q.Header.Set("Idempotency-Key", "control-command-01")
		w := httptest.NewRecorder()
		CandidateHandler(p, func(*http.Request) access.Identity { return commandPrincipal("a") }).ServeHTTP(w, q)
		if w.Code != tc.status || (tc.status != 200 && p.calls != 0) {
			t.Fatal("factor", tc.number, w.Code, w.Body.String())
		}
	}
}
func TestControlCommandFailuresAreTypedCorrelatedAndPrivate(t *testing.T) {
	for _, tc := range []struct {
		err    error
		status int
		code   string
	}{{ErrConflict, 409, "CONTROL_CONFLICT"}, {ErrSelfApproval, 403, "CONTROL_SELF_APPROVAL_FORBIDDEN"}, {access.ErrStale, 412, "STALE_REVISION"}, {access.ErrIdempotencyConflict, 409, "IDEMPOTENCY_CONFLICT"}, {access.ErrNotFound, 404, "NOT_FOUND"}, {ErrGraph, 409, "CONTROL_GRAPH_INCOMPATIBLE"}, {ErrAuthority, 503, "CONTROL_UNAVAILABLE"}, {context.DeadlineExceeded, 504, "CONTROL_TIMEOUT"}, {context.Canceled, 499, "REQUEST_CANCELLED"}, {errors.New("private-geometry-canary"), 503, "CONTROL_UNAVAILABLE"}} {
		p := &commandProbe{err: tc.err}
		var logs bytes.Buffer
		telemetry := httpapi.NewTelemetry("routing", &logs)
		h := telemetry.Wrap(CandidateHandler(p, func(*http.Request) access.Identity { return commandPrincipal("a") }))
		q := httptest.NewRequest("POST", "/api/v1/routing-controls/"+controlID+"/approve", strings.NewReader(`{}`))
		q.Header.Set("Content-Type", "application/json")
		q.Header.Set("Idempotency-Key", "control-command-01")
		q.Header.Set("If-Match", ControlETag(controlID, 1))
		w := httptest.NewRecorder()
		h.ServeHTTP(w, q)
		if w.Code != tc.status || !strings.Contains(w.Body.String(), tc.code) || strings.Contains(logs.String()+w.Body.String(), "private-geometry-canary") {
			t.Fatal("typed private failure", w.Code, w.Body.String())
		}
		if tc.status >= 500 || tc.status == 499 {
			if !strings.Contains(logs.String(), `"stage":"routing_control_mutation"`) || !strings.Contains(logs.String(), `"request_id":"`+w.Header().Get("X-Request-ID")+`"`) || !strings.Contains(logs.String(), `"duration_seconds":`) {
				t.Fatal("uncorrelated failure")
			}
		}
	}
	raw, _ := json.Marshal(base())
	q := httptest.NewRequest("POST", "/api/v1/routing-controls", bytes.NewReader(raw))
	q.Header.Set("Content-Type", "application/json")
	q.Header.Set("Idempotency-Key", "control-command-01")
	w := httptest.NewRecorder()
	p := &commandProbe{}
	CandidateHandler(p, nil).ServeHTTP(w, q)
	if w.Code != 401 || p.calls != 0 {
		t.Fatal("anonymous command reached store")
	}
}
