package mapadmission

import (
	"context"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"

	"mapsservice.local/maps/internal/access"
)

func admitOne(t testing.TB) func() {
	p := policy()
	limiter, err := NewMemoryLimiter(time.Second, 64) // a window that ends before a benchmark has used up its budget
	if err != nil {
		t.Fatal(err)
	}
	p.Limiter = limiter
	for _, op := range operations {
		p.Budgets[op] = Budget{Network: 1000000, Anonymous: 1000000, Scoped: 1000000}
	}
	who := ready()
	next := http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) { w.WriteHeader(204) })
	h, err := New(next, p, func(context.Context, *http.Request, Operation) (access.Identity, error) { return who, nil })
	if err != nil {
		t.Fatal(err)
	}
	return func() {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("POST", "/api/v1/routes/directions", http.NoBody))
		if w.Code != 204 {
			t.Fatal(w.Code)
		}
	}
}

func BenchmarkAdmission(b *testing.B) {
	for admit := admitOne(b); b.Loop(); {
		admit()
	}
}

// Unlike time, the number of allocations does not depend on the machine. The limit is about 15 % above today's. The test's own request and recorder are part of it.
func TestAdmissionKeepsItsAllocations(t *testing.T) {
	if n := testing.AllocsPerRun(100, admitOne(t)); n > 35 {
		t.Fatalf("%.0f allocations", n)
	}
}
