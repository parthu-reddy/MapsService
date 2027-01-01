package identity

import (
	"context"
	"errors"
	"io"
	"mapsservice.local/maps/internal/access"
	"net/http"
	"time"

	"mapsservice.local/maps/internal/platform/httpapi"
)

// A request body is bounded by progress, not by a fixed total. ApiGateway
// applies the same rule before the edge (MapsGatewayFilter), so either hop
// answers 408 UPLOAD_TIMEOUT for the same client.
const (
	// uploadIdle is the longest gap without body bytes.
	uploadIdle = 2 * time.Second
	// uploadFloor is the slowest average upload rate kept after uploadIdle; a
	// 10 MB area body may therefore take about 78 s, a 64 KiB note about 2.5 s.
	uploadFloor = 128 << 10
	// uploadBackstop bounds a body that is never read to its end: the largest
	// domain body (10,000,000 bytes) at uploadFloor, plus uploadIdle.
	uploadBackstop = uploadIdle + 10_000_000*time.Second/uploadFloor
	// maxUploads bounds concurrent uploads per edge. An upload holds no identity
	// slot, so slow clients cannot exhaust identity admission.
	maxUploads = 32
	// identityRejoin is how long a finished upload waits for an identity slot.
	identityRejoin = 500 * time.Millisecond
)

// ErrUploadTooSlow is what a domain reads after the edge has answered 408 for it.
var ErrUploadTooSlow = errors.New("request upload too slow")

// identitySlot is the request's place in JavaAdapter.admitted. It is given up
// while the body uploads and taken back before the request continues.
type identitySlot struct {
	admitted chan struct{}
	held     bool
}

func (s *identitySlot) release() {
	if s.held {
		s.held = false
		<-s.admitted
	}
}

func (s *identitySlot) rejoin(ctx context.Context) bool {
	if s.held {
		return true
	}
	wait := time.NewTimer(identityRejoin)
	defer wait.Stop()
	select {
	case s.admitted <- struct{}{}:
		s.held = true
		return true
	case <-wait.C:
	case <-ctx.Done():
	}
	return false
}

// progressBody enforces the upload rule and moves the request between its
// upload and processing phases. The first read gives up the identity slot and
// takes an upload slot; the end of the body (EOF or any error) returns the
// upload slot, rejoins identity admission and starts the processing deadline.
// When the edge itself refuses, it answers through the response it owns, so
// every domain gets the same 408 or 429 whatever it does with the read error.
type progressBody struct {
	io.ReadCloser
	adapter  *JavaAdapter
	response *javaResponse
	control  *http.ResponseController
	deadline *httpapi.MovingDeadline
	slot     *identitySlot
	limit    time.Duration // of the processing, from the end of the body
	ctx      context.Context

	started  time.Time
	bytes    int64
	uploaded bool
	finished bool
	err      error
}

func (b *progressBody) Read(p []byte) (int, error) {
	if b.finished {
		if b.err != nil {
			return 0, b.err
		}
		return 0, io.EOF
	}
	if !b.uploaded {
		b.uploaded = true
		b.started = time.Now()
		select {
		case b.adapter.uploads <- struct{}{}:
		default:
			return 0, b.finish(access.ErrOverloaded, true)
		}
		b.slot.release()
		_ = b.control.SetReadDeadline(b.started.Add(uploadIdle))
	}
	n, err := b.ReadCloser.Read(p)
	now := time.Now()
	b.bytes += int64(n)
	if err == nil || errors.Is(err, io.EOF) && n > 0 {
		if elapsed := now.Sub(b.started); elapsed > uploadIdle && b.bytes < int64((elapsed-uploadIdle).Seconds()*uploadFloor) {
			return 0, b.finish(ErrUploadTooSlow, false)
		}
		if n > 0 {
			_ = b.control.SetReadDeadline(now.Add(uploadIdle))
		}
		if err == nil {
			return n, nil
		}
	}
	var timeout interface{ Timeout() bool }
	if errors.As(err, &timeout) && timeout.Timeout() {
		return n, b.finish(ErrUploadTooSlow, false)
	}
	return n, b.finish(err, false)
}

// finish ends the upload phase once. err is io.EOF for a complete body.
func (b *progressBody) finish(err error, beforeUpload bool) error {
	b.finished, b.err = true, err
	if errors.Is(err, io.EOF) {
		b.err = nil
	}
	if !beforeUpload {
		<-b.adapter.uploads
	}
	// The body is done: no read deadline applies to the processing phase, and
	// the write budget restarts with it (the server's WriteTimeout ran from the
	// request headers).
	_ = b.control.SetReadDeadline(time.Time{})
	_ = b.control.SetWriteDeadline(time.Now().Add(b.limit + writeMargin))
	b.deadline.Start(b.limit)
	stage, cause := "body", "completed"
	switch {
	case errors.Is(err, ErrUploadTooSlow):
		cause = "too_slow"
		b.response.claim(func(w http.ResponseWriter) {
			httpapi.JSON(w, http.StatusRequestTimeout, map[string]string{"code": "UPLOAD_TIMEOUT"})
		})
	case errors.Is(err, access.ErrOverloaded):
		stage, cause = "admission", "overloaded"
		b.response.claim(func(w http.ResponseWriter) { b.adapter.fail(w, access.ErrOverloaded) })
	default:
		if !errors.Is(err, io.EOF) {
			// The client or a hop ended the body early; the domain answers.
			cause = "aborted"
		}
		if !b.slot.rejoin(b.ctx) {
			stage, cause = "identity_rejoin", "overloaded"
			b.err = access.ErrOverloaded
			b.response.claim(func(w http.ResponseWriter) { b.adapter.fail(w, access.ErrOverloaded) })
		}
	}
	// One event per upload: its phase end, measured from the first read.
	javaDiagnostic(b.ctx, "upload", stage, cause, b.started)
	if b.err == nil {
		return io.EOF
	}
	return b.err
}

// abandon returns the upload slot of a body the handler stopped reading before
// its end (a size limit above this reader, or a domain refusal).
func (b *progressBody) abandon() {
	if b.uploaded && !b.finished {
		b.finished = true
		<-b.adapter.uploads
	}
}

// writeMargin leaves time to write a response after the processing deadline.
const writeMargin = 2 * time.Second
