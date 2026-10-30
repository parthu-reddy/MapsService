package nativelease

import (
	"context"
	"errors"
	"os"
	"path/filepath"
	"testing"
)

func TestBulkRetirementPreflightsAllLocksAndRecoversPartialDeletion(t *testing.T) {
	s, dir, first := fixture(t)
	second := filepath.Join(filepath.Dir(first), "G2.graph")
	if os.WriteFile(second, []byte("owned second graph"), 0600) != nil {
		t.Fatal("second fixture")
	}
	ctx := context.Background()
	reader, err := s.Acquire(ctx, second)
	if err != nil {
		t.Fatal(err)
	}
	called := false
	if err = s.RetireMany(ctx, []string{first, second}, func(context.Context) error { called = true; return nil }); !errors.Is(err, ErrBusy) || called {
		t.Fatal("partial lock set reached action", err)
	}
	// Also detects leaked acquired descriptors after an unrelated later lock fails.
	lease, err := s.Acquire(ctx, first)
	if err != nil {
		t.Fatal("failed selection changed first fence", err)
	}
	lease.Close()
	reader.Close()
	refused := errors.New("owned partial action")
	if err = s.RetireMany(ctx, []string{first, second}, func(context.Context) error {
		if e := os.Remove(first); e != nil {
			return e
		}
		return refused
	}); !errors.Is(err, ErrAction) || !errors.Is(err, refused) {
		t.Fatal("lost partial failure", err)
	}
	if s.CheckFenced(ctx, first) != nil {
		t.Fatal("missing deleted file lost durable fence")
	}
	if _, err = s.Acquire(ctx, second); !errors.Is(err, ErrRetired) {
		t.Fatal("partial deletion reopened remaining reader", err)
	}
	s.Close()
	next, err := Open(dir)
	if err != nil {
		t.Fatal(err)
	}
	defer next.Close()
	if err = next.RetireMany(ctx, []string{second}, func(context.Context) error { return os.Remove(second) }); err != nil {
		t.Fatal("explicit partial retry", err)
	}
	if next.CheckFenced(ctx, first) != nil || next.CheckFenced(ctx, second) != nil {
		t.Fatal("completed deletion lost persistent file fences")
	}
}

func TestExclusiveDryProbeDoesNotRetireAndMissingIsNotProof(t *testing.T) {
	s, _, file := fixture(t)
	ctx := context.Background()
	if err := s.ProbeExclusive(ctx, []string{file}, func() error { return nil }); err != nil {
		t.Fatal(err)
	}
	lease, err := s.Acquire(ctx, file)
	if err != nil {
		t.Fatal("dry-run wrote retirement", err)
	}
	lease.Close()
	if err = s.CheckFenced(ctx, filepath.Join(filepath.Dir(file), "never-owned")); !errors.Is(err, ErrIntegrity) {
		t.Fatal("unknown missing file accepted", err)
	}
	if err = s.RetireMany(ctx, []string{file, file}, func(context.Context) error { t.Error("duplicate file action"); return nil }); !errors.Is(err, ErrIntegrity) {
		t.Fatal(err)
	}
}
