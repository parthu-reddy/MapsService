//go:build integration

package catalogue

import (
	"context"
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"sync/atomic"
	"testing"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/enginejobs"
	"mapsservice.local/maps/internal/platform/digest"
)

func nativeWorkerDispatch(t *testing.T, ctx context.Context, s Store, pool *pgxpool.Pool, a, p principal, next func() string, create func(string) Receipt) {
	t.Helper()
	cfg := pool.Config()
	cfg.MaxConns = 2
	locks, e := pgxpool.NewWithConfig(ctx, cfg)
	if e != nil {
		t.Fatal(e)
	}
	defer locks.Close()
	candidate := create("worker-dispatch")
	job, e := s.Enqueue(ctx, a, next(), candidate.CandidateID, "build", 1)
	if e != nil {
		t.Fatal(e)
	}
	v, e := s.Preview(ctx, a, candidate.CandidateID)
	if e != nil {
		t.Fatal(e)
	}
	work := Work{CandidateID: candidate.CandidateID, JobID: job.JobID, Generation: 1, BundleSHA256: v.SHA256, PlanSHA256: digest.Hex([]byte("owned-execution-plan"))}
	var calls atomic.Int32
	entered := make(chan struct{}, 1)
	worker := Worker{Store: s, Locks: locks, Execute: func(ctx context.Context, j Job, v Preview) (WorkOutput, error) {
		calls.Add(1)
		entered <- struct{}{}
		<-ctx.Done()
		return WorkOutput{}, ctx.Err()
	}}
	finished := make(chan error, 1)
	go func() { _, err := worker.Dispatch(ctx, a, work); finished <- err }()
	select {
	case <-entered:
	case <-time.After(3 * time.Second):
		t.Fatal("worker not entered")
	}
	if _, e = worker.Dispatch(ctx, a, work); !errors.Is(e, ErrState) || calls.Load() != 1 {
		t.Fatal("duplicate dispatcher entered", e, calls.Load())
	}
	if _, e = s.StepJob(ctx, p, next(), work.CandidateID, work.JobID, Step{Action: "cancel", Generation: 1}); e != nil {
		t.Fatal(e)
	}
	select {
	case e = <-finished:
		if !errors.Is(e, ErrState) {
			t.Fatal("cancel did not fence", e)
		}
	case <-time.After(3 * time.Second):
		t.Fatal("cancel left executor running")
	}
	if _, e = s.StepJob(ctx, a, next(), work.CandidateID, work.JobID, Step{Action: "restart", Generation: 1}); e != nil {
		t.Fatal(e)
	}
	work.Generation = 2
	worker.Execute = func(_ context.Context, j Job, v Preview) (WorkOutput, error) {
		if j.Generation != 2 || v.SHA256 != work.BundleSHA256 {
			t.Fatal("work pin changed")
		}
		return WorkOutput{PlanSHA256: work.PlanSHA256, EvidenceSHA256: digest.Hex([]byte("owned-sealed-output"))}, nil
	}
	first, e := worker.Dispatch(ctx, a, work)
	if e != nil {
		t.Fatal("fresh generation", e)
	}
	second, e := worker.Dispatch(ctx, a, work)
	if e != nil || first != second {
		t.Fatal("completed redelivery", e, first, second)
	}
	changed := work
	changed.PlanSHA256 = digest.Hex([]byte("other-recipe"))
	if _, e = worker.Dispatch(ctx, a, changed); !errors.Is(e, access.ErrIdempotencyConflict) {
		t.Fatal("changed recipe replay accepted", e)
	}
	changed = work
	changed.BundleSHA256 = digest.Hex([]byte("other-bundle"))
	if _, e = worker.Dispatch(ctx, a, changed); !errors.Is(e, ErrGate) {
		t.Fatal("changed bundle accepted", e)
	}
	if _, e = worker.Dispatch(ctx, p, work); !errors.Is(e, access.ErrDenied) {
		t.Fatal("publisher replaced original delegation", e)
	}
	worker.Locks = pool
	if _, e = worker.Dispatch(ctx, a, work); !errors.Is(e, ErrInput) {
		t.Fatal("single pool could deadlock", e)
	}
}

func nativeEngineDispatch(t *testing.T, ctx context.Context, s Store, pool *pgxpool.Pool, a principal, next func() string, create func(string) Receipt) {
	t.Helper()
	var fixture struct {
		Policy   json.RawMessage `json:"policy"`
		Release  string          `json:"release"`
		Prepared string          `json:"prepared_sha256"`
		Source   string          `json:"source_sha256"`
	}
	raw, e := os.ReadFile("/engine-proof/plan.json")
	if e != nil || json.Unmarshal(raw, &fixture) != nil {
		t.Fatal("engine plan fixture missing", e)
	}
	candidate := create("worker-native-engine")
	job, e := s.Enqueue(ctx, a, next(), candidate.CandidateID, "build", 1)
	if e != nil {
		t.Fatal(e)
	}
	v, e := s.Preview(ctx, a, candidate.CandidateID)
	if e != nil {
		t.Fatal(e)
	}
	plan := EnginePlan{Config: enginejobs.Config{Prepared: "/engine-prepared", Output: "/engine-output", Release: fixture.Release, Policy: fixture.Policy}, BundleSHA256: v.SHA256, SourceID: "base", SourceRelease: "worker-native-engine", PreparedSHA256: fixture.Prepared, SourceSHA256: fixture.Source}
	pin, e := plan.SHA256()
	if e != nil {
		t.Fatal(e)
	}
	locks, e := pgxpool.NewWithConfig(ctx, pool.Config())
	if e != nil {
		t.Fatal(e)
	}
	defer locks.Close()
	worker := Worker{Store: s, Locks: locks, Execute: plan.Execute}
	work := Work{CandidateID: candidate.CandidateID, JobID: job.JobID, Generation: 1, BundleSHA256: v.SHA256, PlanSHA256: pin}
	first, e := worker.Dispatch(ctx, a, work)
	if e != nil {
		t.Fatal("native catalogue dispatch", e)
	}
	build := filepath.Join(plan.Config.Output, fixture.Release, "build.json")
	before, e := os.ReadFile(build)
	if e != nil {
		t.Fatal(e)
	}
	second, e := worker.Dispatch(ctx, a, work)
	if e != nil || first != second {
		t.Fatal("native completed retry", e)
	}
	after, e := os.ReadFile(build)
	if e != nil || string(before) != string(after) {
		t.Fatal("native retry rewrote completed seal", e)
	}
	var seal struct {
		Attempt   int  `json:"attempt"`
		Published bool `json:"published"`
		Admitted  bool `json:"production_admitted"`
		Artifacts map[string]struct {
			SHA string `json:"sha256"`
		} `json:"artifacts"`
	}
	if json.Unmarshal(after, &seal) != nil || seal.Attempt != 1 || seal.Published || seal.Admitted || len(seal.Artifacts) == 0 {
		t.Fatal("invalid inactive native seal")
	}
	v, e = s.Preview(ctx, a, candidate.CandidateID)
	if e != nil || v.State != "candidate" || v.PendingJobs != 0 || v.Review != nil {
		t.Fatal("worker admitted/published candidate", e)
	}
	bad := plan
	bad.SourceSHA256 = digest.Hex([]byte("other-source"))
	if _, e = bad.Execute(ctx, Job{ID: work.JobID, Kind: "build", Generation: 1}, v); !errors.Is(e, ErrGate) {
		t.Fatal("source substitution", e)
	}
	t.Logf("actual native catalogue build/retry seal_sha256=%s plan_sha256=%s", digest.Hex(after), pin)
}

func nativeEngineWorkerRecovery(t *testing.T, ctx context.Context, s Store, pool *pgxpool.Pool, a principal) {
	t.Helper()
	var fixture struct {
		Policy   json.RawMessage `json:"policy"`
		Release  string          `json:"release"`
		Prepared string          `json:"prepared_sha256"`
		Source   string          `json:"source_sha256"`
	}
	raw, e := os.ReadFile("/engine-proof/plan.json")
	if e != nil || json.Unmarshal(raw, &fixture) != nil {
		t.Fatal(e)
	}
	var work Work
	if e = pool.QueryRow(ctx, `SELECT j.candidate_id::text,j.id::text,j.generation,c.bundle_sha256 FROM platform.catalogue_jobs j JOIN platform.layer_catalogue c ON c.id=j.candidate_id WHERE convert_from(c.document,'UTF8')::jsonb->'sources'->0->>'release'='worker-native-engine'`).Scan(&work.CandidateID, &work.JobID, &work.Generation, &work.BundleSHA256); e != nil {
		t.Fatal("durable engine job missing", e)
	}
	plan := EnginePlan{Config: enginejobs.Config{Prepared: "/engine-prepared", Output: "/engine-output", Release: fixture.Release, Policy: fixture.Policy}, BundleSHA256: work.BundleSHA256, SourceID: "base", SourceRelease: "worker-native-engine", PreparedSHA256: fixture.Prepared, SourceSHA256: fixture.Source}
	work.PlanSHA256, e = plan.SHA256()
	if e != nil {
		t.Fatal(e)
	}
	locks, e := pgxpool.NewWithConfig(ctx, pool.Config())
	if e != nil {
		t.Fatal(e)
	}
	defer locks.Close()
	var before, after int
	if e = pool.QueryRow(ctx, `SELECT count(*) FROM platform.catalogue_events`).Scan(&before); e != nil {
		t.Fatal(e)
	}
	build := filepath.Join(plan.Config.Output, fixture.Release, "build.json")
	seal, e := os.ReadFile(build)
	if e != nil {
		t.Fatal(e)
	}
	if _, e = (Worker{Store: s, Locks: locks, Execute: plan.Execute}).Dispatch(ctx, a, work); e != nil {
		t.Fatal("worker process/database restart", e)
	}
	if e = pool.QueryRow(ctx, `SELECT count(*) FROM platform.catalogue_events`).Scan(&after); e != nil || before != after {
		t.Fatal("restart duplicated effects", e)
	}
	current, e := os.ReadFile(build)
	if e != nil || string(seal) != string(current) {
		t.Fatal("restart changed native seal")
	}
	t.Logf("actual native worker after database/process restart seal_sha256=%s", digest.Hex(current))
}
