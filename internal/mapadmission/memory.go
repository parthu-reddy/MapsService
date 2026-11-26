package mapadmission

import (
	"context"
	"errors"
	"sync"
	"time"
)

// MemoryLimiter is a fixed-window Limiter for one process. It is correct only
// when a single instance serves the clients; replicas need a shared Limiter.
type MemoryLimiter struct {
	window     time.Duration
	maxBuckets int
	now        func() time.Time
	mu         sync.Mutex
	buckets    map[string]memoryBucket
}

type memoryBucket struct {
	start time.Time
	used  int
}

var ErrBuckets = errors.New("admission bucket capacity exhausted")

func NewMemoryLimiter(window time.Duration, maxBuckets int) (*MemoryLimiter, error) {
	if window <= 0 || window > 24*time.Hour || maxBuckets < 1 || maxBuckets > 1<<20 {
		return nil, ErrPolicy
	}
	return &MemoryLimiter{window: window, maxBuckets: maxBuckets, now: time.Now, buckets: map[string]memoryBucket{}}, nil
}

func (m *MemoryLimiter) Admit(_ context.Context, name string, limit int) (int, error) {
	if limit < 1 {
		return 0, ErrPolicy
	}
	now := m.now()
	m.mu.Lock()
	defer m.mu.Unlock()
	b, ok := m.buckets[name]
	if !ok || !now.Before(b.start.Add(m.window)) {
		for k, v := range m.buckets {
			if !now.Before(v.start.Add(m.window)) {
				delete(m.buckets, k)
			}
		}
		if len(m.buckets) >= m.maxBuckets {
			// Bounded memory: a flood of new clients is refused, never admitted unmetered.
			return int(m.window.Seconds()) + 1, nil
		}
		b = memoryBucket{start: now}
	}
	if b.used >= limit {
		return int(time.Until(b.start.Add(m.window)).Seconds()) + 1, nil
	}
	b.used++
	m.buckets[name] = b
	return 0, nil
}
