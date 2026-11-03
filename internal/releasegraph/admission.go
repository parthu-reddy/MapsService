package releasegraph

import (
	"context"
	"sync"
	"time"
)

// One request may execute; the host selects a bounded waiting population. A small arrival jitter must not
// overlap a route's final capability check with the next native operation.
// The worker's own single-operation gate is unchanged, as are parent deadlines.
// Independent analysis workers are not serialized behind this ordinary gate.
type operationGate struct {
	admitted, active chan struct{}
	wait             time.Duration
}

func newOperationGate(wait time.Duration, total int) *operationGate {
	return &operationGate{make(chan struct{}, total), make(chan struct{}, 1), wait}
}
func (g *operationGate) acquire(ctx context.Context) (func(), bool) {
	if ctx.Err() != nil {
		return nil, false
	}
	select {
	case g.admitted <- struct{}{}:
	default:
		return nil, false
	}
	deadline := time.Now().Add(g.wait)
	timer := time.NewTimer(g.wait)
	defer timer.Stop()
	select {
	case g.active <- struct{}{}:
		if ctx.Err() != nil || !time.Now().Before(deadline) {
			<-g.active
			<-g.admitted
			return nil, false
		}
		var once sync.Once
		return func() { once.Do(func() { <-g.active; <-g.admitted }) }, true
	case <-ctx.Done():
		<-g.admitted
		return nil, false
	case <-timer.C:
		<-g.admitted
		return nil, false
	}
}
