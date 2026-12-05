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
	entered, unblock := make(chan struct{}, 1), make(chan struct{})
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
		case 5:
			select {
			case entered <- struct{}{}:
			default:
			}
			select {
			case <-unblock:
			case <-r.Context().Done():
				return
			}
		}
		if r.URL.Path == "/status" {
			_, _ = w.Write([]byte(`{"version":"`+EngineVersion+`","has_tiles":true}`))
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
	t.Run("MeasuredAdmissionQueueCancellationAndRecovery", func(t *testing.T) {
		mode.Store(5)
		active := make(chan error, 1)
		go func() { _, e := lease.Check(context.Background()); active <- e }()
		select {
		case <-entered:
		case <-time.After(time.Second):
			t.Fatal("active request did not enter engine")
		}
		before := p.QueueSnapshot()
		if before.Capacity != 1 || before.InFlight != 1 || before.PendingChecks != 0 {
			t.Fatal(before)
		}
		ctx, cancel := context.WithCancel(context.Background())
		defer cancel()
		queued := make(chan error, 1)
		go func() { _, e := lease.Check(ctx); queued <- e }()
		deadline := time.Now().Add(time.Second)
		for p.QueueSnapshot().PendingChecks != 1 && time.Now().Before(deadline) {
			time.Sleep(time.Millisecond)
		}
		pending := p.QueueSnapshot()
		if pending.InFlight != 1 || pending.PendingChecks != 1 {
			t.Fatal(pending)
		}
		cancel()
		if e := <-queued; e != ErrUnavailable {
			t.Fatal(e)
		}
		if after := p.QueueSnapshot(); after.PendingChecks != 0 || after.InFlight != 1 {
			t.Fatal("cancelled waiter leaked", after)
		}
		mode.Store(0)
		close(unblock)
		if e := <-active; e != nil {
			t.Fatal(e)
		}
		if after := p.QueueSnapshot(); after.PendingChecks != 0 || after.InFlight != 0 {
			t.Fatal("admission did not drain", after)
		}
	})
	_ = b.WriteFile("tiles/2/000/592/870.gph", []byte("tampered"), 0600)
	if _, e = lease.Check(context.Background()); e == nil {
		t.Fatal("cached success hid corrupt graph")
	}
}
