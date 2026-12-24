// Package securityjournal is the edge's independently durable record of
// acknowledged security-reducing mutations (revokes and withdrawals). It lives
// on storage outside the database volume, so a database restore cannot lose it
// together with the changes it records. After a restore the recovery
// reconciler replays it before any protected response is served
// (docs/development/RECOVERY-SECURITY-FENCE.md).
//
// Each process appends to its own file, <dir>/<instance>.jsonl. Every line is
// HMAC-SHA256 authenticated with a key held outside the journal volume and
// chained to the previous line, and every file begins with a genesis line, so
// tampering, reordering, a foreign line, a missing file prefix or a wrong key
// fails the whole load. A truncated tail is not detectable from the file
// alone: the volume must be replicated off the database host.
package securityjournal

import (
	"bufio"
	"bytes"
	"context"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strings"
	"sync"
	"time"

	"mapsservice.local/maps/internal/access"
)

var (
	ErrConfiguration = errors.New("invalid security journal configuration")
	ErrIntegrity     = errors.New("security journal integrity check failed")
	ErrUnavailable   = errors.New("security journal unavailable")
)

const (
	maxLine    = 64 << 10
	maxEntries = 100000
	keyBytes   = 32
)

var instancePattern = regexp.MustCompile(`^[a-z0-9][a-z0-9_.-]{0,62}$`)

// Line is one authenticated journal record. Kind "genesis" opens a file and
// carries no entry; kind "mutation" carries one acknowledged change. Kind "gap"
// says that history before it is lost and an administrator's approval (its
// SHA-256) stands in for it; kind "reapproved" says one scope was verified under
// that approval.
type Line struct {
	Schema     int               `json:"schema_version"`
	Instance   string            `json:"instance"`
	Sequence   int64             `json:"sequence"`
	Previous   string            `json:"previous_sha256"`
	Kind       string            `json:"kind"`
	RecordedAt time.Time         `json:"recorded_at"`
	Entry      *access.Journaled `json:"entry,omitempty"`
	Approval   string            `json:"approval_sha256,omitempty"`
	Scope      string            `json:"scope,omitempty"`
	MAC        string            `json:"mac"`
}

func (l Line) body() []byte {
	l.MAC = ""
	raw, _ := json.Marshal(l)
	return raw
}

func mac(key, body []byte) string {
	h := hmac.New(sha256.New, key)
	h.Write(body)
	return hex.EncodeToString(h.Sum(nil))
}

func digest(raw []byte) string { s := sha256.Sum256(raw); return hex.EncodeToString(s[:]) }

// ReadKey loads the 32-byte HMAC key from a private regular file.
func ReadKey(path string) ([]byte, error) {
	info, err := os.Stat(path)
	if err != nil || !info.Mode().IsRegular() || info.Mode().Perm()&0o077 != 0 || info.Size() != keyBytes {
		return nil, ErrConfiguration
	}
	key, err := os.ReadFile(path)
	if err != nil || len(key) != keyBytes {
		return nil, ErrConfiguration
	}
	return key, nil
}

// Writer appends to one instance's file. It is safe for concurrent use.
type Writer struct {
	mu       sync.Mutex
	file     *os.File
	key      []byte
	instance string
	sequence int64
	previous string
	now      func() time.Time
}

// Open verifies the instance's existing file (if any) and continues its chain;
// a new file is created with a durable genesis line.
func Open(dir, instance string, key []byte) (*Writer, error) {
	if !instancePattern.MatchString(instance) || len(key) != keyBytes {
		return nil, ErrConfiguration
	}
	info, err := os.Stat(dir)
	if err != nil || !info.IsDir() {
		return nil, ErrConfiguration
	}
	path := filepath.Join(dir, instance+".jsonl")
	w := &Writer{key: append([]byte(nil), key...), instance: instance, now: time.Now}
	if raw, err := os.ReadFile(path); err == nil {
		lines, err := verify(raw, key, instance)
		if err != nil {
			return nil, err
		}
		last := lines[len(lines)-1]
		w.sequence, w.previous = last.Sequence, digest(last.body())
	} else if !errors.Is(err, os.ErrNotExist) {
		return nil, ErrUnavailable
	}
	f, err := os.OpenFile(path, os.O_WRONLY|os.O_APPEND|os.O_CREATE, 0o600)
	if err != nil {
		return nil, ErrUnavailable
	}
	w.file = f
	if w.sequence == 0 {
		if err := w.append(Line{Kind: "genesis"}); err != nil {
			f.Close()
			return nil, err
		}
		if err := syncDir(dir); err != nil {
			f.Close()
			return nil, err
		}
	}
	return w, nil
}

func syncDir(dir string) error {
	d, err := os.Open(dir)
	if err != nil {
		return ErrUnavailable
	}
	defer d.Close()
	if d.Sync() != nil {
		return ErrUnavailable
	}
	return nil
}

func (w *Writer) append(line Line) error {
	line.Schema, line.Instance, line.Sequence, line.Previous, line.RecordedAt = 1, w.instance, w.sequence+1, w.previous, w.now().UTC()
	body := line.body()
	line.MAC = mac(w.key, body)
	raw, err := json.Marshal(line)
	if err != nil || len(raw) >= maxLine {
		return ErrUnavailable
	}
	if _, err := w.file.Write(append(raw, '\n')); err != nil {
		return ErrUnavailable
	}
	if w.file.Sync() != nil {
		return ErrUnavailable
	}
	w.sequence, w.previous = line.Sequence, digest(body)
	return nil
}

// Record implements access.SecurityJournal: the entry is on stable storage
// when it returns nil.
func (w *Writer) Record(ctx context.Context, e access.Journaled) error {
	if ctx.Err() != nil {
		return ctx.Err()
	}
	w.mu.Lock()
	defer w.mu.Unlock()
	if w.file == nil {
		return ErrUnavailable
	}
	return w.append(Line{Kind: "mutation", Entry: &e})
}

// Gap durably records that history before this point is lost, before the first
// change made under the named approval.
func (w *Writer) Gap(approval string) error { return w.mark(Line{Kind: "gap", Approval: approval}) }

// Reapproved durably records that one scope was verified under the approval.
func (w *Writer) Reapproved(approval, scope string) error {
	return w.mark(Line{Kind: "reapproved", Approval: approval, Scope: scope})
}

func (w *Writer) mark(line Line) error {
	w.mu.Lock()
	defer w.mu.Unlock()
	if w.file == nil {
		return ErrUnavailable
	}
	return w.append(line)
}

func (w *Writer) Close() error {
	w.mu.Lock()
	defer w.mu.Unlock()
	if w.file == nil {
		return nil
	}
	err := w.file.Close()
	w.file = nil
	return err
}

func (l Line) wellFormed() bool {
	switch l.Kind {
	case "genesis":
		return l.Entry == nil && l.Approval == "" && l.Scope == ""
	case "mutation":
		return l.Entry != nil && l.Approval == "" && l.Scope == ""
	case "gap":
		return l.Entry == nil && l.Approval != "" && l.Scope == ""
	case "reapproved":
		return l.Entry == nil && l.Approval != "" && l.Scope != ""
	}
	return false
}

func verify(raw, key []byte, instance string) ([]Line, error) {
	lines := []Line{}
	scanner := bufio.NewScanner(bytes.NewReader(raw))
	scanner.Buffer(make([]byte, 0, 4096), maxLine)
	previous := ""
	for scanner.Scan() {
		var line Line
		d := json.NewDecoder(bytes.NewReader(scanner.Bytes()))
		d.DisallowUnknownFields()
		if d.Decode(&line) != nil || d.Decode(&struct{}{}) != io.EOF {
			return nil, ErrIntegrity
		}
		body := line.body()
		want := mac(key, body)
		first := len(lines) == 0
		if line.Schema != 1 || line.Instance != instance || line.Sequence != int64(len(lines)+1) || line.Previous != previous ||
			!hmac.Equal([]byte(line.MAC), []byte(want)) || first != (line.Kind == "genesis") || !line.wellFormed() {
			return nil, ErrIntegrity
		}
		previous = digest(body)
		lines = append(lines, line)
		if len(lines) > maxEntries {
			return nil, ErrIntegrity
		}
	}
	// A file without a trailing newline or with an unreadable line is a torn or
	// tampered write; neither is evidence of a complete history.
	if scanner.Err() != nil || len(lines) == 0 || len(raw) > 0 && raw[len(raw)-1] != '\n' {
		return nil, ErrIntegrity
	}
	return lines, nil
}

// History is every instance's verified journal.
type History struct {
	// Since is the earliest genesis: the journal covers acknowledged changes
	// from this instant on.
	Since   time.Time
	Entries []Line
	// gaps are the approvals that stand in for lost history; reapproved are the
	// scopes verified under each.
	gaps       map[string]bool
	reapproved map[[2]string]bool
	// Files maps each instance to the SHA-256 of its verified file.
	Files map[string]string
}

// Unproven reports whether history was lost and this scope has not been verified
// under the approval that stands in for it. Changes made since the loss do not
// prove the scope: they only make the journal look recent.
func (h History) Unproven(scope string) bool {
	for approval := range h.gaps {
		if !h.reapproved[[2]string{approval, scope}] {
			return true
		}
	}
	return false
}

// Load verifies every instance file under dir. Any unreadable, foreign or
// unauthenticated file fails the whole load: a partial history is not proof.
func Load(dir string, key []byte) (History, error) {
	if len(key) != keyBytes {
		return History{}, ErrConfiguration
	}
	names, err := os.ReadDir(dir)
	if err != nil {
		return History{}, ErrUnavailable
	}
	h := History{Files: map[string]string{}, gaps: map[string]bool{}, reapproved: map[[2]string]bool{}}
	for _, n := range names {
		name := n.Name()
		instance, ok := strings.CutSuffix(name, ".jsonl")
		if !ok || !instancePattern.MatchString(instance) || !n.Type().IsRegular() {
			return History{}, ErrIntegrity
		}
		raw, err := os.ReadFile(filepath.Join(dir, name))
		if err != nil {
			return History{}, ErrUnavailable
		}
		lines, err := verify(raw, key, instance)
		if err != nil {
			return History{}, err
		}
		h.Files[instance] = digest(raw)
		if h.Since.IsZero() || lines[0].RecordedAt.Before(h.Since) {
			h.Since = lines[0].RecordedAt
		}
		for _, line := range lines[1:] {
			switch line.Kind {
			case "gap":
				h.gaps[line.Approval] = true
			case "reapproved":
				h.reapproved[[2]string{line.Approval, line.Scope}] = true
			default:
				h.Entries = append(h.Entries, line)
			}
		}
	}
	if len(h.Files) == 0 {
		return History{}, ErrUnavailable
	}
	sort.SliceStable(h.Entries, func(i, j int) bool { return h.Entries[i].RecordedAt.Before(h.Entries[j].RecordedAt) })
	return h, nil
}
