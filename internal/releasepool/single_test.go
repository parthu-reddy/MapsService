package releasepool

import (
	"context"
	"errors"
	"net/http"
	"testing"

	"mapsservice.local/maps/internal/releases"
)

func TestSingleServesItsOwnSetWhileItIsReadable(t *testing.T) {
	var fault error
	r := Single{releases.Snapshot{SHA256: "a", Revision: 1}, func(context.Context) error { return fault }}
	if s, err := r.Current(t.Context()); err != nil || s.SHA256 != "a" {
		t.Fatal(s, err)
	}
	if s, err := r.Lookup(t.Context(), "a"); err != nil || s.Revision != 1 {
		t.Fatal(s, err)
	}
	if s, err := r.Lookup(t.Context(), "b"); !errors.Is(err, ErrUnavailable) || s.SHA256 != "" {
		t.Fatal("another set was found", s, err)
	}
	fault = errors.New("gone")
	if s, err := r.Lookup(t.Context(), "a"); !errors.Is(err, fault) || s.SHA256 != "" {
		t.Fatal("an unreadable set was served", s, err)
	}
}

func TestBufferKeepsOneWholeAnswerWithinItsLimit(t *testing.T) {
	b := &Buffer{Limit: 4}
	b.Header().Set("X", "y")
	b.WriteHeader(http.StatusEarlyHints) // not the answer yet
	b.WriteHeader(http.StatusTeapot)
	b.WriteHeader(http.StatusOK)
	if n, err := b.Write([]byte("full")); n != 4 || err != nil || b.Status != http.StatusTeapot || b.Header().Get("X") != "y" {
		t.Fatal(n, err, b.Status)
	}
	if n, err := b.Write([]byte("!")); n != 0 || !errors.Is(err, ErrUnavailable) || !b.Overflow || b.Body.String() != "full" {
		t.Fatal(n, err, b.Body.String())
	}
	b = &Buffer{Limit: 4}
	if _, _ = b.Write([]byte("ab")); b.Status != http.StatusOK {
		t.Fatal("an answer without a status is a 200", b.Status)
	}
	if _, _ = b.Write([]byte("too long")); !b.Overflow {
		t.Fatal("overflow unseen")
	}
	if n, _ := b.Write([]byte("c")); n != 0 {
		t.Fatal("an answer with a hole in it")
	}
}
