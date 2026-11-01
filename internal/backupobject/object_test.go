package backupobject

import (
	"bytes"
	"io"
	"testing"
)

func TestAuthenticatedObjectBoundariesAndContext(t *testing.T) {
	key := bytes.Repeat([]byte{17}, 32)
	for _, size := range []int{0, 1, Chunk - 1, Chunk, Chunk + 1} {
		plain := bytes.Repeat([]byte{91}, size)
		var sealed, opened bytes.Buffer
		if Seal(bytes.NewReader(plain), &sealed, key, "base-a") != nil || Open(bytes.NewReader(sealed.Bytes()), &opened, key, "base-a") != nil || !bytes.Equal(plain, opened.Bytes()) {
			t.Fatal("round trip", size)
		}
		if bytes.Contains(sealed.Bytes(), bytes.Repeat([]byte{91}, 64)) {
			t.Fatal("plaintext escaped")
		}
		if Open(bytes.NewReader(sealed.Bytes()), io.Discard, key, "base-b") == nil {
			t.Fatal("context substitution")
		}
		if Open(bytes.NewReader(sealed.Bytes()), io.Discard, bytes.Repeat([]byte{18}, 32), "base-a") == nil {
			t.Fatal("wrong key")
		}
	}
}

func TestTamperTruncationAppendAndReorderingRefused(t *testing.T) {
	key := bytes.Repeat([]byte{19}, 32)
	var sealed bytes.Buffer
	if Seal(bytes.NewReader(bytes.Repeat([]byte{7}, Chunk+3)), &sealed, key, "wal-a") != nil {
		t.Fatal("seal")
	}
	raw := sealed.Bytes()
	for _, cut := range []int{0, 23, 24, 29, len(raw) - 1, len(raw) - 33} {
		if Open(bytes.NewReader(raw[:cut]), io.Discard, key, "wal-a") == nil {
			t.Fatal("truncation", cut)
		}
	}
	for _, at := range []int{0, 8, 24, 28, 29, 100, len(raw) - 1} {
		b := bytes.Clone(raw)
		b[at] ^= 1
		if Open(bytes.NewReader(b), io.Discard, key, "wal-a") == nil {
			t.Fatal("tamper", at)
		}
	}
	if Open(bytes.NewReader(append(bytes.Clone(raw), 0)), io.Discard, key, "wal-a") == nil {
		t.Fatal("trailing data")
	}
	// Wire contract: 24-byte header; each frame has 5 framing bytes + plaintext + 28 GCM bytes.
	firstEnd := 24 + 5 + Chunk + 28
	secondEnd := firstEnd + 5 + 3 + 28
	b := append(bytes.Clone(raw[:24]), raw[firstEnd:secondEnd]...)
	b = append(b, raw[24:firstEnd]...)
	b = append(b, raw[secondEnd:]...)
	if Open(bytes.NewReader(b), io.Discard, key, "wal-a") == nil {
		t.Fatal("reordering")
	}
}

type zeroReader struct{}

func (zeroReader) Read(b []byte) (int, error) { clear(b); return len(b), nil }
func TestObjectBudgetAndInvalidKeys(t *testing.T) {
	if Seal(io.LimitReader(zeroReader{}, MaxObject+1), io.Discard, bytes.Repeat([]byte{2}, 32), "base") == nil {
		t.Fatal("unbounded object")
	}
	for _, key := range [][]byte{nil, make([]byte, 16), make([]byte, 33)} {
		if Seal(bytes.NewReader(nil), io.Discard, key, "base") == nil {
			t.Fatal("key budget")
		}
	}
}
