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
// fails the whole load. The shared <dir>/register.jsonl (register.go) names
// every instance's file, so a missing file shows too. A truncated tail is not
// detectable from the files alone: the volume must be replicated off the
// database host.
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
	"syscall"
	"time"

	"mapsservice.local/maps/internal/access"
)

var (
	ErrConfiguration = errors.New("invalid security journal configuration")
	ErrIntegrity     = errors.New("security journal integrity check failed")
	ErrUnavailable   = errors.New("security journal unavailable")
	ErrSpent         = errors.New("recovery approval is older than the last loss of history")
)

const (
	maxLine    = 64 << 10
	maxEntries = 100000
	keyBytes   = 32
)

var instancePattern = regexp.MustCompile(`^[a-z0-9][a-z0-9_.-]{0,62}$`)

// Ledger names one exact state of a permission ledger: its events so far.
type Ledger struct {
	Events int64  `json:"events"`
	SHA256 string `json:"sha256"`
}

// Line is one authenticated record. Kind "genesis" opens a file; an instance's
// file then holds only "mutation" lines, one acknowledged change each. The other
// kinds are the register's: "member" names an instance's file; "gap" says that
// history before it is incomplete, that an administrator's approval (its
// SHA-256) of these ledgers stands in for it, and which files count from there;
// "reapproved" says one scope was verified under that approval, and when by the
// database's clock.
type Line struct {
	Schema     int               `json:"schema_version"`
	Instance   string            `json:"instance"`
	Sequence   int64             `json:"sequence"`
	Previous   string            `json:"previous_sha256"`
	Kind       string            `json:"kind"`
	RecordedAt time.Time         `json:"recorded_at"`
	Entry      *access.Journaled `json:"entry,omitempty"`
	Members    []string          `json:"members,omitempty"`
	Approval   string            `json:"approval_sha256,omitempty"`
	Ledgers    map[string]Ledger `json:"ledgers,omitempty"`
	Scope      string            `json:"scope,omitempty"`
	OpenedAt   *time.Time        `json:"opened_at,omitempty"`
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
	dir      string
	file     *os.File
	key      []byte
	instance string
	sequence int64
	previous string
	now      func() time.Time
}

// Open verifies the instance's existing file (if any) and continues its chain;
// a new file is created with a durable genesis line. The register names the file
// before Open returns.
func Open(dir, instance string, key []byte) (*Writer, error) {
	if !instancePattern.MatchString(instance) || instance == register || len(key) != keyBytes {
		return nil, ErrConfiguration
	}
	info, err := os.Stat(dir)
	if err != nil || !info.IsDir() {
		return nil, ErrConfiguration
	}
	w, err := open(dir, instance, key)
	if err != nil {
		return nil, err
	}
	if err := w.enrol(); err != nil {
		w.file.Close()
		return nil, err
	}
	return w, nil
}

func open(dir, instance string, key []byte) (*Writer, error) {
	path := filepath.Join(dir, instance+".jsonl")
	w := &Writer{dir: dir, key: append([]byte(nil), key...), instance: instance, now: time.Now}
	raw, err := os.ReadFile(path)
	if err != nil && !errors.Is(err, os.ErrNotExist) {
		return nil, ErrUnavailable
	}
	if err == nil && (instance != register || len(raw) > 0) {
		lines, err := verify(raw, key, instance)
		if err != nil {
			return nil, err
		}
		last := lines[len(lines)-1]
		w.sequence, w.previous = last.Sequence, digest(last.body())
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
	if err := w.enrol(); err != nil {
		return err
	}
	return w.append(Line{Kind: "mutation", Entry: &e})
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
	carries := func(entry, members, approval, ledgers, scope bool) bool {
		return entry == (l.Entry != nil) && members == (len(l.Members) > 0) && approval == (l.Approval != "") &&
			ledgers == (len(l.Ledgers) > 0) && scope == (l.Scope != "") && scope == (l.OpenedAt != nil)
	}
	if l.Kind == "genesis" {
		return carries(false, false, false, false, false)
	}
	if l.Instance != register {
		return l.Kind == "mutation" && carries(true, false, false, false, false)
	}
	switch l.Kind {
	case "member":
		return carries(false, true, false, false, false)
	case "gap":
		return carries(false, true, true, true, false)
	case "reapproved":
		return carries(false, false, true, false, true)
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

// History is every instance's verified journal, read together with the register.
type History struct {
	registered
	Entries []Line
	// Files maps each instance to the SHA-256 of its verified file.
	Files map[string]string
	// Missing are the files the register names and the directory does not have.
	Missing []string
}

// Unproven reports whether history is incomplete for this scope: a file is
// missing, or a loss is on record and the scope has not been verified under the
// approval that stands in for it.
func (h History) Unproven(scope string) bool {
	return len(h.Missing) > 0 || h.Approval != "" && h.Opened(h.Approval, scope).IsZero()
}

// Load verifies the register and every instance's file under dir. Any
// unreadable, foreign or unauthenticated file fails the whole load: a partial
// history is not proof.
func Load(dir string, key []byte) (History, error) {
	if len(key) != keyBytes {
		return History{}, ErrConfiguration
	}
	held, err := lock(dir, os.O_RDONLY, syscall.LOCK_SH)
	if err != nil {
		return History{}, err
	}
	defer held.Close()
	return load(dir, key)
}

// load is Load for a caller that holds the register's lock.
func load(dir string, key []byte) (History, error) {
	names, err := os.ReadDir(dir)
	if err != nil {
		return History{}, ErrUnavailable
	}
	h := History{Files: map[string]string{}}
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
		if instance == register {
			if h.registered, err = read(lines); err != nil {
				return History{}, err
			}
			continue
		}
		h.Files[instance] = digest(raw)
		h.Entries = append(h.Entries, lines[1:]...)
	}
	for instance := range h.members {
		if h.Files[instance] == "" {
			h.Missing = append(h.Missing, instance)
		}
	}
	sort.Strings(h.Missing)
	sort.SliceStable(h.Entries, func(i, j int) bool { return h.Entries[i].RecordedAt.Before(h.Entries[j].RecordedAt) })
	return h, nil
}
