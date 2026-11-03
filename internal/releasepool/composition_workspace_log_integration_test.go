//go:build integration

package releasepool_test

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

type workspaceIngressEvent struct {
	Authorization bool   `json:"authorization_present"`
	Cookie        bool   `json:"cookie_present"`
	Event         string `json:"event"`
	Public        bool   `json:"public"`
	Script        bool   `json:"script"`
}

// Only the owned test observer uses this queue. It changes neither public work
// admission nor response data. A lost event always fails the fixture.
type workspaceIngressLog struct {
	mu                                     sync.Mutex
	queue                                  chan workspaceIngressEvent
	done                                   chan struct{}
	closed                                 bool
	received, accepted                     uint64
	written, failures                      atomic.Uint64
	maxWriteNS, maxEnqueueNS, maxBackendNS atomic.Int64
}

func maxIngressTime(value *atomic.Int64, d time.Duration) {
	n := int64(d)
	for before := value.Load(); n > before; before = value.Load() {
		if value.CompareAndSwap(before, n) {
			return
		}
	}
}
func newWorkspaceIngressLog(writer io.Writer, capacity int) *workspaceIngressLog {
	l := &workspaceIngressLog{queue: make(chan workspaceIngressEvent, capacity), done: make(chan struct{})}
	go func() {
		defer close(l.done)
		encoder := json.NewEncoder(writer)
		for row := range l.queue {
			start := time.Now()
			err := encoder.Encode(row)
			maxIngressTime(&l.maxWriteNS, time.Since(start))
			if err != nil {
				l.failures.Add(1)
			} else {
				l.written.Add(1)
			}
		}
	}()
	return l
}
func (l *workspaceIngressLog) record(row workspaceIngressEvent) (uint64, bool) {
	start := time.Now()
	l.mu.Lock()
	defer l.mu.Unlock()
	defer func() { maxIngressTime(&l.maxEnqueueNS, time.Since(start)) }()
	l.received++
	if l.closed {
		return l.received, false
	}
	select {
	case l.queue <- row:
		l.accepted++
		return l.received, true
	default:
		return l.received, false
	}
}
func (l *workspaceIngressLog) snapshot() map[string]any {
	l.mu.Lock()
	defer l.mu.Unlock()
	return map[string]any{"received": l.received, "accepted": l.accepted, "written": l.written.Load(), "write_failures": l.failures.Load(), "queued": len(l.queue), "capacity": cap(l.queue), "max_enqueue_ms": float64(l.maxEnqueueNS.Load()) / 1e6, "max_write_ms": float64(l.maxWriteNS.Load()) / 1e6, "max_backend_ms": float64(l.maxBackendNS.Load()) / 1e6}
}

// Timing maxima reset per sampled interval; lifetime counts never reset.
func (l *workspaceIngressLog) sample() map[string]any {
	result := l.snapshot()
	result["max_enqueue_ms"] = float64(l.maxEnqueueNS.Swap(0)) / 1e6
	result["max_write_ms"] = float64(l.maxWriteNS.Swap(0)) / 1e6
	result["max_backend_ms"] = float64(l.maxBackendNS.Swap(0)) / 1e6
	return result
}
func (l *workspaceIngressLog) finish(ctx context.Context) bool {
	l.mu.Lock()
	if !l.closed {
		l.closed = true
		close(l.queue)
	}
	l.mu.Unlock()
	select {
	case <-l.done:
	case <-ctx.Done():
		return false
	}
	l.mu.Lock()
	defer l.mu.Unlock()
	return l.failures.Load() == 0 && l.received == l.accepted && l.written.Load() == l.received
}

type blockedIngressWriter struct {
	entered chan struct{}
	release chan struct{}
	once    sync.Once
	data    bytes.Buffer
}

func (w *blockedIngressWriter) Write(p []byte) (int, error) {
	w.once.Do(func() { close(w.entered) })
	<-w.release
	return w.data.Write(p)
}

type failedIngressWriter struct{}

func (failedIngressWriter) Write([]byte) (int, error) { return 0, io.ErrClosedPipe }
func TestWorkspaceIngressLoggingPreservesBoundedEventsWithoutRequestIO(t *testing.T) {
	w := &blockedIngressWriter{entered: make(chan struct{}), release: make(chan struct{})}
	l := newWorkspaceIngressLog(w, 2)
	row := workspaceIngressEvent{Event: "workspace_ingress", Public: true}
	if n, ok := l.record(row); n != 1 || !ok {
		t.Fatal("first event refused")
	}
	<-w.entered
	completed := make(chan bool, 1)
	go func() { _, ok := l.record(row); completed <- ok }()
	select {
	case ok := <-completed:
		if !ok {
			t.Fatal("bounded queue refused")
		}
	case <-time.After(time.Second):
		close(w.release)
		t.Fatal("request blocked on recorder IO")
	}
	if _, ok := l.record(row); !ok {
		close(w.release)
		t.Fatal("queue boundary refused")
	}
	if _, ok := l.record(row); ok {
		close(w.release)
		t.Fatal("unbounded recorder")
	}
	close(w.release)
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	if l.finish(ctx) {
		t.Fatal("lost ingress event silently passed")
	}
	var got []workspaceIngressEvent
	decoder := json.NewDecoder(&w.data)
	for decoder.More() {
		var r workspaceIngressEvent
		if err := decoder.Decode(&r); err != nil {
			t.Fatal(err)
		}
		got = append(got, r)
	}
	if len(got) != 3 || l.written.Load() != 3 {
		t.Fatal("accepted events lost", len(got))
	}
	for _, r := range got {
		if r != row {
			t.Fatal("privacy fields changed")
		}
	}
	if _, ok := l.record(row); ok {
		t.Fatal("closed recorder accepted")
	}
}
func TestWorkspaceIngressWriterFailureCannotPass(t *testing.T) {
	l := newWorkspaceIngressLog(failedIngressWriter{}, 2)
	l.record(workspaceIngressEvent{Event: "workspace_ingress"})
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	if l.finish(ctx) || l.failures.Load() != 1 {
		t.Fatal("write failure passed")
	}
}
func TestWorkspaceIngressDrainIsBoundedAndRecoversWriter(t *testing.T) {
	w := &blockedIngressWriter{entered: make(chan struct{}), release: make(chan struct{})}
	l := newWorkspaceIngressLog(w, 2)
	l.record(workspaceIngressEvent{Event: "workspace_ingress"})
	<-w.entered
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Millisecond)
	defer cancel()
	if l.finish(ctx) {
		close(w.release)
		t.Fatal("blocked drain passed")
	}
	close(w.release)
	select {
	case <-l.done:
	case <-time.After(time.Second):
		t.Fatal("owned writer not reaped")
	}
	if !l.finish(context.Background()) {
		t.Fatal("exact event did not drain")
	}
}

func TestWorkspaceIngressCompleteRecordingPreservesEveryPrivacyField(t *testing.T) {
	var buffer bytes.Buffer
	l := newWorkspaceIngressLog(&buffer, 4)
	rows := []workspaceIngressEvent{{Event: "workspace_ingress", Public: true}, {Event: "workspace_ingress", Authorization: true, Cookie: true, Script: true}}
	for _, row := range rows {
		if _, ok := l.record(row); !ok {
			t.Fatal("bounded event refused")
		}
	}
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	if !l.finish(ctx) {
		t.Fatal("complete records failed")
	}
	decoder := json.NewDecoder(&buffer)
	for _, want := range rows {
		var got workspaceIngressEvent
		if err := decoder.Decode(&got); err != nil || got != want {
			t.Fatal("privacy witness changed", got, err)
		}
	}
	first := l.sample()
	second := l.sample()
	for _, sample := range []map[string]any{first, second} {
		if sample["received"] != uint64(2) || sample["accepted"] != uint64(2) || sample["written"] != uint64(2) {
			t.Fatal("sample reset lifetime evidence", sample)
		}
	}
	if second["max_write_ms"] != float64(0) || second["max_enqueue_ms"] != float64(0) {
		t.Fatal("interval maxima not reset")
	}
}
