package admission

import (
	"sync/atomic"
	"time"

	"go.uber.org/zap"
)

// Tile time records (MapTileLatency Phase 1, TELEMETRY.md "Tile hop times"): the tiles class writes one record for each
// 10 s window that answered a tile, with the time from arrival, queue wait included, until the next handler returned.
// Refused requests are not timed; the shed summary counts them. No path, address or header value is held.
const timingInterval = 10 * time.Second

type timing struct {
	windowStart atomic.Int64
	admitted    latencies
}

func newTiming(now time.Time) *timing {
	t := &timing{}
	t.windowStart.Store(now.UnixNano())
	return t
}

// flush writes the record of a finished window. It runs on the next request after the window, before that request is
// timed, and a window that answered nothing writes nothing.
func (t *timing) flush(now time.Time, log *zap.Logger) {
	start, n := t.windowStart.Load(), now.UnixNano()
	if n-start < int64(timingInterval) || !t.windowStart.CompareAndSwap(start, n) {
		return
	}
	q := t.admitted.take()
	if q.count == 0 {
		return
	}
	log.Info("proxy tile time", zap.String("operation", "proxy_tile_time"), zap.String("stage", "admission"),
		zap.Int64("count", q.count), zap.Int64("p50_ms", q.p50), zap.Int64("p95_ms", q.p95), zap.Int64("max_ms", q.max),
		zap.Int64("window_ms", (n-start)/int64(time.Millisecond)))
}

// latencies is one window of durations in fixed 1 ms buckets: bucket i holds those in (i-1, i] ms and the last one
// everything longer. Recording is two atomic operations, so a request costs no lock and no allocation.
type latencies struct {
	bucket [latencyBuckets + 1]atomic.Int64
	max    atomic.Int64
}

const latencyBuckets = 2000

func milliseconds(d time.Duration) int64 { return int64((d + time.Millisecond - 1) / time.Millisecond) }

func (l *latencies) add(d time.Duration) {
	l.bucket[min(max(milliseconds(d), 0), latencyBuckets)].Add(1)
	raise(&l.max, int64(d))
}

// quantiles are nearest-rank values in whole milliseconds, rounded up to the bucket's edge. max is the longest duration.
type quantiles struct{ count, p50, p95, max int64 }

// take reads the window and empties it. A duration recorded while it runs lands in this window or the next.
func (l *latencies) take() quantiles {
	var held [latencyBuckets + 1]int64
	var q quantiles
	for i := range held {
		held[i] = l.bucket[i].Swap(0)
		q.count += held[i]
	}
	q.max = milliseconds(time.Duration(l.max.Swap(0)))
	rank := func(percent int64) int64 {
		want, seen := (q.count*percent+99)/100, int64(0)
		for i, n := range held[:latencyBuckets] {
			if seen += n; seen >= want {
				return int64(i)
			}
		}
		return q.max
	}
	if q.count > 0 {
		q.p50, q.p95 = rank(50), rank(95)
	}
	return q
}
