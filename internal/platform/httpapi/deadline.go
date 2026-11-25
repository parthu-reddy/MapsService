package httpapi

import (
	"context"
	"io"
	"net/http"
	"sync"
	"time"
)

// MovingDeadline is a request context whose deadline is set once, when the
// request's processing starts, rather than when the request arrives. A client
// paces its upload, so a budget for the server's own work must not count it.
// Deadline() reports the earlier of the parent's deadline and its own once set;
// Done and Err behave as a deadline (context.DeadlineExceeded), so handlers that
// map an expired deadline to 504 keep doing so. A cancelled parent is seen by Err
// at once, not only after context.AfterFunc's goroutine runs.
type MovingDeadline struct {
	context.Context
	mu      sync.Mutex
	done    chan struct{}
	err     error
	timer   *time.Timer
	at      time.Time
	started bool
}

// NewMovingDeadline bounds the context by first from now; first <= 0 sets no
// bound until Start (the parent, and the upload's own progress rule, bound it).
func NewMovingDeadline(parent context.Context, first time.Duration) (*MovingDeadline, context.CancelFunc) {
	d := &MovingDeadline{Context: parent, done: make(chan struct{})}
	if first > 0 {
		// Held while the timer is stored: a short duration can fire, and end
		// reads d.timer, before AfterFunc returns.
		d.mu.Lock()
		d.at = time.Now().Add(first)
		d.timer = time.AfterFunc(first, func() { d.end(context.DeadlineExceeded) })
		d.mu.Unlock()
	}
	stop := context.AfterFunc(parent, func() { d.end(parent.Err()) })
	return d, func() {
		stop()
		d.end(context.Canceled)
	}
}

func (d *MovingDeadline) end(err error) {
	d.mu.Lock()
	defer d.mu.Unlock()
	d.endLocked(err)
}

func (d *MovingDeadline) endLocked(err error) {
	if d.err == nil {
		d.err = err
		if d.timer != nil {
			d.timer.Stop()
		}
		close(d.done)
	}
}

// Start sets the deadline to budget from now. Only the first call counts.
func (d *MovingDeadline) Start(budget time.Duration) {
	d.mu.Lock()
	defer d.mu.Unlock()
	if d.err != nil || d.started {
		return
	}
	d.started = true
	d.at = time.Now().Add(budget)
	if d.timer == nil {
		d.timer = time.AfterFunc(budget, func() { d.end(context.DeadlineExceeded) })
		return
	}
	d.timer.Reset(budget)
}

func (d *MovingDeadline) Deadline() (time.Time, bool) {
	parent, ok := d.Context.Deadline()
	d.mu.Lock()
	defer d.mu.Unlock()
	if !d.at.IsZero() && (!ok || d.at.Before(parent)) {
		return d.at, true
	}
	return parent, ok
}

func (d *MovingDeadline) Done() <-chan struct{} { return d.done }

func (d *MovingDeadline) Err() error {
	d.mu.Lock()
	defer d.mu.Unlock()
	if d.err == nil {
		if err := d.Context.Err(); err != nil {
			d.endLocked(err)
		}
	}
	return d.err
}

// ProcessingBudget gives a handler budget for its own work: from the end of the
// request body (its first read error, io.EOF included, or Close), or from now
// for a bodyless request. The upload itself is bounded by the edge's progress
// rule (identity.progressBody) and the server's read timeout, never by budget.
// Use it in place of context.WithTimeout(r.Context(), budget) in any handler
// that reads its body after taking the timeout.
func ProcessingBudget(r *http.Request, budget time.Duration) (*http.Request, context.CancelFunc) {
	if r.Body == nil || r.Body == http.NoBody || r.ContentLength == 0 {
		ctx, cancel := context.WithTimeout(r.Context(), budget)
		return r.WithContext(ctx), cancel
	}
	d, cancel := NewMovingDeadline(r.Context(), 0)
	r = r.WithContext(d)
	r.Body = &budgetBody{ReadCloser: r.Body, start: func() { d.Start(budget) }}
	return r, cancel
}

type budgetBody struct {
	io.ReadCloser
	start func()
}

func (b *budgetBody) Read(p []byte) (int, error) {
	n, err := b.ReadCloser.Read(p)
	if err != nil {
		b.start()
	}
	return n, err
}

func (b *budgetBody) Close() error {
	b.start()
	return b.ReadCloser.Close()
}
