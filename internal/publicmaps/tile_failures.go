package publicmaps

import (
	"context"
	"errors"
	"log/slog"
	"net"
	"sync"
	"time"
)

// tileCause is why a tile read failed, a finite set (TELEMETRY.md). It is the whole error: no address or free text.
type tileCause int

const (
	causeMartinUnreachable tileCause = iota
	causeMartinStatus
	causeUnexpectedEncoding
	causeTooLarge
	causeReadFailed
	causeNotGzip
	causeEmptyAnswer
	causeDeadline
	tileCauses
)

var tileCauseNames = [tileCauses]string{"martin_unreachable", "martin_status", "unexpected_encoding", "too_large", "read_failed",
	"not_gzip", "empty_answer", "deadline"}

func (c tileCause) Error() string { return "tile unavailable: " + tileCauseNames[c] }

// timedOut replaces a transport or read error's cause with deadline when a time limit ended it.
func timedOut(err error, otherwise tileCause) tileCause {
	var timeout net.Error
	if errors.Is(err, context.DeadlineExceeded) || errors.As(err, &timeout) && timeout.Timeout() {
		return causeDeadline
	}
	return otherwise
}

// tileFailures writes at most one record for each shedLogInterval: the first failure after a quiet interval at once,
// later ones summed and written by the next tile after the interval.
type tileFailures struct {
	now func() time.Time
	log *slog.Logger

	mu                   sync.Mutex
	written, since       time.Time
	counts               [tileCauses]int64
	pending              int64
	slowest              time.Duration
	firstFailedRequestID string
}

func newTileFailures(now func() time.Time, log *slog.Logger) *tileFailures {
	return &tileFailures{now: now, log: log}
}

// observe takes the outcome of every tile read. A client that left is not a failure.
func (f *tileFailures) observe(ctx context.Context, err error, started time.Time, requestID string) {
	f.mu.Lock()
	defer f.mu.Unlock()
	now := f.now()
	var cause tileCause
	if errors.As(err, &cause) && !errors.Is(ctx.Err(), context.Canceled) {
		if f.pending == 0 {
			f.since = now
		}
		f.pending++
		f.counts[cause]++
		f.slowest = max(f.slowest, now.Sub(started))
		if f.firstFailedRequestID == "" && requestIDPattern.MatchString(requestID) {
			f.firstFailedRequestID = requestID
		}
	}
	if f.pending == 0 || now.Sub(f.written) < shedLogInterval {
		return
	}
	fields := []any{"operation", "public_tile", "stage", "read", "error_kind", "tile_unavailable"}
	for i, n := range f.counts {
		fields = append(fields, "failed_"+tileCauseNames[i], n)
	}
	fields = append(fields, "window_ms", now.Sub(f.since).Milliseconds(), "slowest_elapsed_ms", f.slowest.Milliseconds(),
		"first_failed_request_id", f.firstFailedRequestID)
	f.log.Warn("public tile read failed", fields...)
	f.written, f.counts, f.pending, f.slowest, f.firstFailedRequestID = now, [tileCauses]int64{}, 0, 0, ""
}
