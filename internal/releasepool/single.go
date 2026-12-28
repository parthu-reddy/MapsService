package releasepool

import (
	"bytes"
	"context"
	"net/http"

	"mapsservice.local/maps/internal/releases"
)

// Single is the registry of a process that serves one immutable set. Check says whether that set can still be read.
type Single struct {
	Snapshot releases.Snapshot
	Check    func(context.Context) error
}

func (r Single) Current(ctx context.Context) (releases.Snapshot, error) {
	if e := r.Check(ctx); e != nil {
		return releases.Snapshot{}, e
	}
	return r.Snapshot, nil
}

func (r Single) Lookup(ctx context.Context, hash string) (releases.Snapshot, error) {
	if hash != r.Snapshot.SHA256 {
		return releases.Snapshot{}, ErrUnavailable
	}
	return r.Current(ctx)
}

// Buffer holds a whole answer of at most Limit bytes, so that it can be checked before any of it is sent. After an
// overflow it takes nothing more, and Status is what the handler had said until then.
type Buffer struct {
	Body          bytes.Buffer
	Status, Limit int
	Overflow      bool
	header        http.Header
}

func (b *Buffer) Header() http.Header {
	if b.header == nil {
		b.header = http.Header{}
	}
	return b.header
}

func (b *Buffer) WriteHeader(status int) {
	if b.Status == 0 && status >= 200 {
		b.Status = status
	}
}

func (b *Buffer) Write(raw []byte) (int, error) {
	if b.Overflow || len(raw) > b.Limit-b.Body.Len() {
		b.Overflow = true
		return 0, ErrUnavailable
	}
	b.WriteHeader(http.StatusOK)
	return b.Body.Write(raw)
}
