package delivery

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"net/http"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

var errRate = errors.New("machine quota exceeded")

type jobIdentity struct {
	issuer, subject string
	mfa             bool
	expires         time.Time
}

func (p jobIdentity) Authority() (string, string, bool, time.Time) {
	return p.issuer, p.subject, p.mfa, p.expires
}

type job struct {
	id, resource, state string
	actor               jobIdentity
	result              []byte
	resultType          string
	epoch               int64
}

func (h *Handler) loadJob(ctx context.Context, id string) (job, error) {
	tx, err := h.Store.DB.Begin(ctx)
	if err != nil {
		return job{}, access.ErrUnavailable
	}
	defer tx.Rollback(ctx)
	j := job{id: id}
	err = tx.QueryRow(ctx, `SELECT resource_id::text,issuer,subject,mfa,expires_at FROM spatial.delivery_jobs WHERE id=$1`, id).Scan(&j.resource, &j.actor.issuer, &j.actor.subject, &j.actor.mfa, &j.actor.expires)
	if errors.Is(err, pgx.ErrNoRows) {
		return j, access.ErrNotFound
	}
	if err != nil {
		return j, access.ErrUnavailable
	}
	return j, nil
}
func (h *Handler) enqueue(w http.ResponseWriter, r *http.Request, p access.Identity, id string) {
	if !httpapi.Method(w, r, "POST") || httpapi.RejectQuery(w, r) {
		return
	}
	if p == nil {
		fail(w, r, access.ErrUnauthenticated)
		return
	}
	issuer, subject, mfa, expires := p.Authority()
	if subject == "" {
		fail(w, r, access.ErrUnauthenticated)
		return
	}
	if !httpapi.EmptyBody(r) {
		malformed(w, r)
		return
	}
	if h.AuthorizeMutation == nil || !h.AuthorizeMutation(r) {
		fail(w, r, access.ErrDenied)
		return
	}
	if h.CurrentPersonJobs {
		expires = time.Now().Add(15 * time.Minute)
	}
	jid, err := randomID()
	if err != nil {
		fail(w, r, access.ErrUnavailable)
		return
	}
	err = h.Store.Apply(r.Context(), p, "export", id, 0, func(ctx context.Context, tx pgx.Tx, res access.Resource) error {
		_, e := tx.Exec(ctx, `INSERT INTO spatial.delivery_jobs(id,resource_id,issuer,subject,mfa,expires_at) VALUES($1,$2,$3,$4,$5,$6)`, jid, id, issuer, subject, mfa, expires)
		return e
	})
	if err != nil {
		fail(w, r, err)
		return
	}
	httpapi.JSON(w, 202, map[string]string{"id": jid, "state": "queued"})
}

func (h *Handler) listJobs(w http.ResponseWriter, r *http.Request, p access.Identity) {
	if !httpapi.Method(w, r, "GET") || httpapi.RejectQuery(w, r) {
		return
	}
	if p == nil {
		fail(w, r, access.ErrUnauthenticated)
		return
	}
	issuer, subject, _, expires := p.Authority()
	if issuer == "" || subject == "" || !time.Now().Before(expires) {
		fail(w, r, access.ErrUnauthenticated)
		return
	}
	tx, err := h.Store.DB.Begin(r.Context())
	if err != nil {
		fail(w, r, access.ErrUnavailable)
		return
	}
	defer tx.Rollback(r.Context())
	rows, err := tx.Query(r.Context(), `SELECT id, resource_id::text, state, COALESCE(result_type,''), result_epoch, expires_at FROM spatial.delivery_jobs WHERE issuer=$1 AND subject=$2 ORDER BY id DESC LIMIT 50`, issuer, subject)
	if err != nil {
		fail(w, r, access.ErrUnavailable)
		return
	}
	type rawCandidate struct {
		jid, resID, state, resType string
		epoch                      *int64
		deadline                   time.Time
	}
	var candidates []rawCandidate
	for rows.Next() {
		var c rawCandidate
		if err := rows.Scan(&c.jid, &c.resID, &c.state, &c.resType, &c.epoch, &c.deadline); err != nil {
			rows.Close()
			fail(w, r, access.ErrUnavailable)
			return
		}
		candidates = append(candidates, c)
	}
	rows.Close()
	_ = tx.Rollback(r.Context())

	type jobSummary struct {
		ID         string `json:"id"`
		ResourceID string `json:"resource_id"`
		State      string `json:"state"`
	}
	jobs := make([]jobSummary, 0)
	for _, c := range candidates {
		if h.CurrentPersonJobs && !time.Now().Before(c.deadline) {
			continue
		}
		resID := c.resID
		jid := c.jid
		state := c.state
		epoch := c.epoch
		authErr := h.Store.Apply(r.Context(), p, "export", resID, 0, func(ctx context.Context, tx pgx.Tx, res access.Resource) error {
			currentResult := state == "complete" && epoch != nil && *epoch == res.Epoch
			if h.CurrentPersonJobs && state == "complete" && !currentResult {
				state = "queued"
			}
			jobs = append(jobs, jobSummary{
				ID:         jid,
				ResourceID: resID,
				State:      state,
			})
			return nil
		})
		if authErr != nil {
			continue
		}
	}
	raw, _ := json.Marshal(jobs)
	send(w, r, Payload{"application/json", raw}, nil)
}

func (h *Handler) job(w http.ResponseWriter, r *http.Request, p access.Identity) {
	if h.CurrentPersonJobs && strings.HasSuffix(r.URL.Path, "/execute") {
		h.personExecute(w, r, p)
		return
	}
	if !httpapi.Method(w, r, "GET") || httpapi.RejectQuery(w, r) {
		return
	}
	parts := strings.Split(strings.TrimPrefix(r.URL.Path, "/api/v1/resource-jobs/"), "/")
	if len(parts) < 1 || len(parts) > 2 || !uuid.MatchString(parts[0]) || len(parts) == 2 && parts[1] != "download" {
		fail(w, r, access.ErrNotFound)
		return
	}
	j, err := h.loadJob(r.Context(), parts[0])
	if err != nil {
		fail(w, r, err)
		return
	}
	var issuer, subject string
	if p != nil {
		issuer, subject, _, _ = p.Authority()
	}
	if subject == "" || issuer != j.actor.issuer || subject != j.actor.subject {
		fail(w, r, access.ErrNotFound)
		return
	}
	if h.CurrentPersonJobs && !time.Now().Before(j.actor.expires) {
		fail(w, r, access.ErrNotFound)
		return
	}
	var out Payload
	err = h.Store.Apply(r.Context(), p, "export", j.resource, 0, func(ctx context.Context, tx pgx.Tx, res access.Resource) error {
		var epoch *int64
		var deadline time.Time
		e := tx.QueryRow(ctx, `SELECT state,result,COALESCE(result_type,''),result_epoch,expires_at FROM spatial.delivery_jobs WHERE id=$1 AND issuer=$2 AND subject=$3 FOR SHARE`, j.id, issuer, subject).Scan(&j.state, &j.result, &j.resultType, &epoch, &deadline)
		if errors.Is(e, pgx.ErrNoRows) {
			return access.ErrNotFound
		}
		if e != nil {
			return access.ErrUnavailable
		}
		if h.CurrentPersonJobs && !time.Now().Before(deadline) {
			return access.ErrNotFound
		}
		currentResult := j.state == "complete" && epoch != nil && *epoch == res.Epoch
		if len(parts) == 2 {
			if !currentResult {
				return access.ErrNotFound
			}
			out = Payload{j.resultType, j.result}
		} else {
			state := j.state
			if h.CurrentPersonJobs && state == "complete" && !currentResult {
				// The requester can execute again under the current resource epoch.
				state = "queued"
			}
			raw, _ := json.Marshal(map[string]string{"id": j.id, "state": state})
			out = Payload{"application/json", raw}
		}
		return nil
	})
	send(w, r, out, err)
}

// execute authenticates the original server-captured user again against current
// actor/grants, not the worker's scope. Stored identity expiry bounds delegation.
func (h *Handler) execute(ctx context.Context, id string) error {
	j, err := h.loadJob(ctx, id)
	if err != nil {
		return err
	}
	return h.Store.Apply(ctx, j.actor, "export", j.resource, 0, func(ctx context.Context, tx pgx.Tx, res access.Resource) error {
		var epoch *int64
		if e := tx.QueryRow(ctx, `SELECT state,result_epoch FROM spatial.delivery_jobs WHERE id=$1 FOR UPDATE`, j.id).Scan(&j.state, &epoch); e != nil {
			return access.ErrUnavailable
		}
		if j.state == "complete" && epoch != nil && *epoch == res.Epoch {
			return nil
		}
		out, e := h.Domain.Project(ctx, tx, res, View{Name: "export"})
		if e != nil {
			return e
		}
		if !safe(out) {
			return access.ErrUnavailable
		}
		_, e = tx.Exec(ctx, `UPDATE spatial.delivery_jobs SET state='complete',result=$2,result_type=$3,result_epoch=$4 WHERE id=$1`, j.id, out.Data, out.Type, res.Epoch)
		return e
	})
}
func (h *Handler) machine(w http.ResponseWriter, r *http.Request) {
	if !httpapi.Method(w, r, "POST") || httpapi.RejectQuery(w, r) {
		return
	}
	parts := strings.Split(strings.TrimPrefix(r.URL.Path, "/api/v1/machine/resource-jobs/"), "/")
	if len(parts) != 2 || !uuid.MatchString(parts[0]) || parts[1] != "execute" {
		fail(w, r, access.ErrNotFound)
		return
	}
	if r.Header.Get("Cookie") != "" || r.ContentLength != 0 {
		fail(w, r, access.ErrUnauthenticated)
		return
	}
	auth := r.Header.Values("Authorization")
	if len(auth) != 1 || !strings.HasPrefix(auth[0], "Bearer ") || len(auth[0]) != 7+64 {
		fail(w, r, access.ErrUnauthenticated)
		return
	}
	raw, e := hex.DecodeString(strings.TrimPrefix(auth[0], "Bearer "))
	if e != nil || len(raw) != 32 {
		fail(w, r, access.ErrUnauthenticated)
		return
	}
	err := h.withMachine(r.Context(), auth[0][7:], func() error { return h.execute(r.Context(), parts[0]) })
	if err != nil {
		fail(w, r, err)
		return
	}
	httpapi.JSON(w, 200, map[string]string{"state": "complete"})
}
func (h *Handler) withMachine(ctx context.Context, token string, work func() error) error {
	sum := sha256.Sum256([]byte(token))
	hash := hex.EncodeToString(sum[:])
	tx, err := h.Store.DB.Begin(ctx)
	if err != nil {
		return access.ErrUnavailable
	}
	defer tx.Rollback(ctx)
	if _, err = tx.Exec(ctx, `SET LOCAL lock_timeout='3s'; SET LOCAL statement_timeout='5s'; SET LOCAL idle_in_transaction_session_timeout='10s'`); err != nil {
		return access.ErrUnavailable
	}
	var client, scope string
	var expires time.Time
	var revoked bool
	err = tx.QueryRow(ctx, `SELECT client_id::text,scope,expires_at,revoked FROM spatial.machine_credentials WHERE token_sha256=$1 FOR SHARE`, hash).Scan(&client, &scope, &expires, &revoked)
	if errors.Is(err, pgx.ErrNoRows) {
		return access.ErrUnauthenticated
	}
	if err != nil {
		return access.ErrUnavailable
	}
	if revoked || scope != "jobs:execute" || !time.Now().Before(expires) {
		return access.ErrUnauthenticated
	}
	var active bool
	var window time.Time
	var used, limit int
	err = tx.QueryRow(ctx, `SELECT active,window_start,used,requests_per_minute FROM spatial.machine_clients WHERE id=$1 FOR UPDATE`, client).Scan(&active, &window, &used, &limit)
	if err != nil {
		return access.ErrUnavailable
	}
	if !active {
		return access.ErrUnauthenticated
	}
	if !time.Now().Before(window.Add(time.Minute)) {
		window = time.Now()
		used = 0
	}
	if used >= limit {
		return errRate
	}
	if _, err = tx.Exec(ctx, `UPDATE spatial.machine_clients SET window_start=$2,used=$3 WHERE id=$1`, client, window, used+1); err != nil {
		return access.ErrUnavailable
	}
	result := work()
	if !time.Now().Before(expires) {
		return access.ErrUnauthenticated
	}
	if tx.Commit(ctx) != nil {
		return access.ErrUnavailable
	}
	return result
}
