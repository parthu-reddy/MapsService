package routinggraph

import (
	"context"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

func TestPoolProtocolFailuresCancellationAndPinnedContext(t *testing.T) {
	var mode atomic.Int32
	engine := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		_, _ = io.Copy(io.Discard, r.Body)
		switch mode.Load() {
		case 1:
			w.WriteHeader(503)
			return
		case 2:
			http.Redirect(w, r, "http://127.0.0.1:1", 302)
			return
		case 3:
			_, _ = w.Write([]byte(strings.Repeat("x", MetadataLimit+1)))
			return
		case 4:
			select {
			case <-r.Context().Done():
			case <-time.After(time.Second):
			}
			return
		}
		if r.URL.Path == "/status" {
			_, _ = w.Write([]byte(`{"version":"3.9.1","has_tiles":true}`))
			return
		}
		_, _ = w.Write([]byte(`{"trip":{"status":0,"units":"kilometers","summary":{"length":1.735,"time":210},"legs":[{"shape":"_` + "`" + `svW_{y~rC?_g^"}]}}`))
	}))
	defer engine.Close()
	b := structural(t)
	_, e := Seal(context.Background(), b)
	if e != nil {
		t.Fatal(e)
	}
	p, e := New(context.Background(), b, engine.URL)
	if e != nil {
		t.Fatal(e)
	}
	defer p.Close()
	lease, _ := p.Pin("")
	forged := lease
	forged.ProfileRelease = "invented"
	if _, e = forged.Check(context.Background()); e != ErrStale {
		t.Fatal("forged profile", e)
	}
	if _, e = p.Pin("sha256:" + strings.Repeat("a", 64)); !errors.Is(e, ErrStale) {
		t.Fatal(e)
	}
	for _, m := range []int32{0, 1, 2, 3, 4, 0} {
		mode.Store(m)
		ctx, cancel := context.WithTimeout(context.Background(), 100*time.Millisecond)
		proof, e := lease.Check(ctx)
		cancel()
		if (e == nil) != (m == 0) {
			t.Fatalf("mode %d: %+v %v", m, proof, e)
		}
	}
	mode.Store(4)
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, e = lease.Check(ctx); e == nil {
		t.Fatal("cancelled")
	}
	mode.Store(0)
	if proof, e := lease.Check(context.Background()); e != nil || proof.GraphRelease != lease.GraphRelease {
		t.Fatal(proof, e)
	}
	_ = b.WriteFile("tiles/2/000/592/870.gph", []byte("tampered"), 0600)
	if _, e = lease.Check(context.Background()); e == nil {
		t.Fatal("cached success hid corrupt graph")
	}
}
