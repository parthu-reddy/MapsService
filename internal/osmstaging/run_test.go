package osmstaging

import (
	"context"
	"encoding/json"
	"errors"
	"testing"

	"github.com/jackc/pgx/v5/pgconn"
)

func TestBudgetAndSafeFailures(t *testing.T) {
	b := Budget{Version, 2000000, 512 << 20, 2 << 30, 300}
	raw, _ := json.Marshal(b)
	if _, e := LoadBudget(raw); e != nil {
		t.Fatal(e)
	}
	for _, mutate := range []func(*Budget){func(b *Budget) { b.Rows++ }, func(b *Budget) { b.InputBytes++ }, func(b *Budget) { b.StorageBytes++ }, func(b *Budget) { b.TimeoutSeconds++ }, func(b *Budget) { b.Rows = 0 }} {
		x := b
		mutate(&x)
		raw, _ := json.Marshal(x)
		if _, e := LoadBudget(raw); e == nil {
			t.Fatal("budget accepted")
		}
	}
	for _, raw := range []string{`{}`, `{"version":"unknown"}`, string(raw) + `{}`, `{"unknown":1}`, string(raw[:len(raw)-1]) + `,"rows":1}`} {
		if _, e := LoadBudget([]byte(raw)); e == nil {
			t.Fatal("invalid policy")
		}
	}
	for _, tc := range []struct {
		e           error
		cause, code string
	}{
		{context.Canceled, "canceled", "CANCELLED"}, {context.DeadlineExceeded, "deadline_exceeded", "DEADLINE_EXCEEDED"},
		{&pgconn.PgError{Code: "53100", Message: "secret geometry"}, "disk_full", "STAGING_UNAVAILABLE"},
		{&pgconn.PgError{Code: "55P03", Message: "secret SQL"}, "lock_timeout", "STAGING_UNAVAILABLE"},
		{errors.New("secret DSN"), "dependency_unavailable", "STAGING_UNAVAILABLE"},
	} {
		cause, code := SafeCause(tc.e)
		if cause != tc.cause || code != tc.code {
			t.Fatal("unsafe cause", cause, code)
		}
	}
}
