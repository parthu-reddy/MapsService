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
	initiatingRelay     string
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
	return readJob(ctx, tx, id)
}

func readJob(ctx context.Context, tx pgx.Tx, id string) (job, error) {
	j := job{id: id}
	err := tx.QueryRow(ctx, `SELECT resource_id::text,issuer,subject,mfa,expires_at,COALESCE(initiating_relay,'') FROM spatial.delivery_jobs WHERE id=$1`, id).Scan(&j.resource, &j.actor.issuer, &j.actor.subject, &j.actor.mfa, &j.actor.expires, &j.initiatingRelay)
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
	var relay *string
	if h.InitiatingRelay != nil {
		ref := h.InitiatingRelay(r)
		if ref == "" {
			fail(w, r, access.ErrUnavailable)
			return
		}
		relay = &ref
	}
	jid, err := randomID()
	if err != nil {
		fail(w, r, access.ErrUnavailable)
		return
	}
	started := time.Now()
	err = h.inspectJobResource(r.Context(), p, id, func(ctx context.Context, tx pgx.Tx, res access.Resource) error {
		// Queue only what the domain can export now. An authorized resource of a kind
		// with no export projection (a published metadata record) would otherwise wait
		// in the queue as a job that no execution can ever complete.
		if _, err := h.Domain.Project(ctx, tx, res, View{Name: "export"}); err != nil {
			return err
		}
		if _, err := tx.Exec(ctx, `INSERT INTO spatial.delivery_jobs(id,resource_id,issuer,subject,mfa,expires_at,initiating_relay) VALUES($1,$2,$3,$4,$5,$6,$7)`, jid, id, issuer, subject, mfa, expires, relay); err != nil {
			return err
		}
		return recordJobEvent(ctx, tx, jid, issuer, subject, res, "queued")
	})
	if err != nil {
		if !errors.Is(err, access.ErrNotFound) && !errors.Is(err, access.ErrDenied) && !errors.Is(err, access.ErrUnauthenticated) {
			httpapi.DependencyFailure(r.Context(), httpapi.DeliveryJobEnqueue, started, err)
		}
		fail(w, r, err)
		return
	}
	httpapi.JSON(w, 202, map[string]string{"id": jid, "state": "queued"})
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
	err = h.inspectJobResource(r.Context(), p, j.resource, func(ctx context.Context, tx pgx.Tx, res access.Resource) error {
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
			if h.CurrentPersonJobs {
				state = currentJobState(state, epoch, res.Epoch)
			}
			raw, _ := json.Marshal(map[string]string{"id": j.id, "state": state})
			out = Payload{"application/json", raw}
		}
		return nil
	})
	if h.CurrentPersonJobs {
		err = jobVisibilityError(err)
	}
	send(w, r, out, err)
}

// A current job check happens after looking up its ID. Keep authorization
// failures indistinguishable from an unknown ID, even after actor deactivation.
func jobVisibilityError(err error) error {
	if errors.Is(err, access.ErrDenied) || errors.Is(err, access.ErrUnauthenticated) {
		return access.ErrNotFound
	}
	return err
}

func (h *Handler) inspectJobResource(ctx context.Context, p access.Identity, id string, effect access.Effect) error {
	if h.CurrentPersonJobs {
		return h.Store.InspectExport(ctx, p, id, effect)
	}
	return h.Store.Apply(ctx, p, "export", id, 0, effect)
}

// execute rechecks the initiating actor. The savepoint keeps job and audit
// writes inside the outer machine-authority and quota transaction.
func (h *Handler) execute(ctx context.Context, machineTx pgx.Tx, id string) error {
	j, err := readJob(ctx, machineTx, id)
	if err != nil {
		return err
	}
	store := access.Store{DB: machineTx}
	return store.InspectExport(ctx, j.actor, j.resource, func(ctx context.Context, tx pgx.Tx, res access.Resource) error {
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
		if _, e = tx.Exec(ctx, `UPDATE spatial.delivery_jobs SET state='complete',result=$2,result_type=$3,result_epoch=$4 WHERE id=$1`, j.id, out.Data, out.Type, res.Epoch); e != nil {
			return e
		}
		return recordJobEvent(ctx, tx, j.id, j.actor.issuer, j.actor.subject, res, "completed")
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
	if len(r.Header.Values("Cookie")) != 0 || !httpapi.EmptyBody(r) ||
		h.CurrentPersonJobs && (len(r.Header.Values("Origin")) != 0 || len(r.Header.Values("X-CSRF-Token")) != 0) {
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
	started := time.Now()
	var err error
	token := auth[0][7:]
	if h.CurrentPersonJobs {
		err = h.executeDelegated(r.Context(), token, parts[0])
	} else {
		err = h.withMachine(r.Context(), token, func(tx pgx.Tx, _ string) error {
			return h.execute(r.Context(), tx, parts[0])
		})
	}
	if err != nil {
		if !errors.Is(err, access.ErrNotFound) && !errors.Is(err, access.ErrDenied) && !errors.Is(err, access.ErrUnauthenticated) && !errors.Is(err, errRate) {
			httpapi.DependencyFailure(r.Context(), httpapi.DeliveryJobExecute, started, err)
		}
		fail(w, r, err)
		return
	}
	httpapi.JSON(w, 200, map[string]string{"state": "complete"})
}

// machineCredential locks the current scoped worker credential without logging
// its value. Quota reservations and final execution both use this check.
func machineCredential(ctx context.Context, tx pgx.Tx, token string) (string, time.Time, error) {
	sum := sha256.Sum256([]byte(token))
	hash := hex.EncodeToString(sum[:])
	var client, scope string
	var expires time.Time
	var revoked bool
	err := tx.QueryRow(ctx, `SELECT client_id::text,scope,expires_at,revoked FROM spatial.machine_credentials WHERE token_sha256=$1 FOR SHARE`, hash).Scan(&client, &scope, &expires, &revoked)
	if errors.Is(err, pgx.ErrNoRows) {
		return "", time.Time{}, access.ErrUnauthenticated
	}
	if err != nil {
		return "", time.Time{}, access.ErrUnavailable
	}
	if revoked || scope != "jobs:execute" || !time.Now().Before(expires) {
		return "", time.Time{}, access.ErrUnauthenticated
	}
	return client, expires, nil
}

func (h *Handler) withMachine(ctx context.Context, token string, work func(pgx.Tx, string) error) error {
	tx, err := h.Store.DB.Begin(ctx)
	if err != nil {
		return access.ErrUnavailable
	}
	defer tx.Rollback(ctx)
	if _, err = tx.Exec(ctx, `SET LOCAL lock_timeout='3s'; SET LOCAL statement_timeout='5s'; SET LOCAL idle_in_transaction_session_timeout='10s'`); err != nil {
		return access.ErrUnavailable
	}
	client, expires, err := machineCredential(ctx, tx, token)
	if err != nil {
		return err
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
	result := work(tx, client)
	if !time.Now().Before(expires) {
		return access.ErrUnauthenticated
	}
	if tx.Commit(ctx) != nil {
		return access.ErrUnavailable
	}
	return result
}
