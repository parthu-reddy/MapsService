package releasepool

import (
	"context"
	"sync"
	"time"
)

const MaxPreflightActive = 2
const MaxPreflightPending = 256
const MaxPreflightWait = time.Second

type preflightGate struct{ pending, active chan struct{} }

func newPreflightGate() *preflightGate {
	return &preflightGate{pending: make(chan struct{}, MaxPreflightPending), active: make(chan struct{}, MaxPreflightActive)}
}
func (g *preflightGate) acquire(ctx context.Context) (func(), bool) {
	if ctx.Err() != nil {
		return nil, false
	}
	select {
	case g.pending <- struct{}{}:
	default:
		return nil, false
	}
	deadline := time.Now().Add(MaxPreflightWait)
	timer := time.NewTimer(MaxPreflightWait)
	defer timer.Stop()
	select {
	case g.active <- struct{}{}:
		if ctx.Err() != nil || !time.Now().Before(deadline) {
			<-g.active
			<-g.pending
			return nil, false
		}
		var once sync.Once
		return func() { once.Do(func() { <-g.active; <-g.pending }) }, true
	case <-ctx.Done():
		<-g.pending
		return nil, false
	case <-timer.C:
		<-g.pending
		return nil, false
	}
}
