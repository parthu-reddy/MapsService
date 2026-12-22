package publicmaps

import (
	"log/slog"
	"sync/atomic"
	"time"
)

// Tile time records (MapTileLatency Phase 1, TELEMETRY.md "Tile hop times"): one record for each 10 s window that
// answered a tile, with two times. The whole handler runs from arrival, queue wait included, until the answer is written.
// The upstream time is the Martin read alone. Refused tiles are not timed. No tile address or header value is held.
const timingInterval = 10 * time.Second

type tileTimes struct {
	now             func() time.Time
	log             *slog.Logger
	windowStart     atomic.Int64
	whole, upstream latencies
}

func newTileTimes(now func() time.Time, log *slog.Logger) *tileTimes {
	t := &tileTimes{now: now, log: log}
	t.windowStart.Store(now().UnixNano())
	return t
}

// flush writes the record of a finished window. It runs on the next tile after the window, before that tile is timed,
// and a window that read and answered nothing writes nothing.
func (t *tileTimes) flush(now time.Time) {
	start, n := t.windowStart.Load(), now.UnixNano()
	if n-start < int64(timingInterval) || !t.windowStart.CompareAndSwap(start, n) {
		return
	}
	whole, upstream := t.whole.take(), t.upstream.take()
	if whole.count == 0 && upstream.count == 0 {
		return
	}
	t.log.Info("public tile time", "operation", "public_tile", "stage", "timing",
		"count", whole.count, "p50_ms", whole.p50, "p95_ms", whole.p95, "max_ms", whole.max,
		"upstream_count", upstream.count, "upstream_p50_ms", upstream.p50, "upstream_p95_ms", upstream.p95,
		"upstream_max_ms", upstream.max, "window_ms", (n-start)/int64(time.Millisecond))
}

// arrived reads the clock for one tile and closes a finished window.
func (t *tileTimes) arrived() time.Time {
	now := t.now()
	t.flush(now)
	return now
}

// answered records a tile's whole time; defer it once the tile is admitted.
func (t *tileTimes) answered(arrived time.Time) { t.whole.add(t.now().Sub(arrived)) }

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
