// Package securityjournal is the edge's independently durable record of
// acknowledged security-reducing mutations (revokes and withdrawals). It lives
// on storage outside the database volume, so a database restore cannot lose it
// together with the changes it records. After a restore the recovery
// reconciler replays it before any protected response is served
// (docs/development/RECOVERY-SECURITY-FENCE.md).
//
// A process writes its changes to a file of its own, <dir>/<instance>-<random>.jsonl,
// begun at its first change and never opened again by a later start. Every line is
// HMAC-SHA256 authenticated with a key held outside the journal volume and
// chained to the previous line, so tampering, reordering, a foreign line, a
// missing file prefix or a wrong key fails the whole load.
//
// The shared <dir>/register.jsonl (register.go) holds the position each file has
// reached. A file that does not reach it, and a register that is behind its files,
// are both lost history, whatever started since. Only when both are cut back
// together do the files not show it: the volume must be replicated off the
// database host.
package securityjournal

import (
	"bufio"
	"bytes"
	"cmp"
	"context"
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"maps"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"strings"
	"sync"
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

// filePattern is an instance name and what a start adds to it.
var filePattern = regexp.MustCompile(`^[a-z0-9][a-z0-9_.-]{0,95}$`)

// Ledger names one exact state of a permission ledger: its events so far.
type Ledger struct {
	Events int64  `json:"events"`
	SHA256 string `json:"sha256"`
}

// Position is how far a file goes: its last line's number and code.
type Position struct {
	Sequence int64  `json:"sequence"`
	MAC      string `json:"mac"`
}

// Line is one authenticated record. Kind "genesis" opens a file, and in a
// process's file it names the register the file belongs to; such a file then holds
// only "mutation" lines, one acknowledged change each. The other kinds are the
// register's: "position" says how far a file goes; "loss" says that a file is not
// what the register held of it, and how far it goes now, if it is there; "gap" says
// that an administrator's approval (its SHA-256) of these ledgers stands in for all
// history before it; "reapproved" says one scope was verified under that approval,
// and when by the database's clock.
type Line struct {
	Schema     int               `json:"schema_version"`
	Instance   string            `json:"instance"`
	Sequence   int64             `json:"sequence"`
	Previous   string            `json:"previous_sha256"`
	Kind       string            `json:"kind"`
	RecordedAt time.Time         `json:"recorded_at"`
	Register   string            `json:"register,omitempty"`
	Entry      *access.Journaled `json:"entry,omitempty"`
	File       string            `json:"file,omitempty"`
	Position   *Position         `json:"position,omitempty"`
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

// chain is one file being appended to.
type chain struct {
	file     *os.File
	name     string
	key      []byte
	at       Position
	previous string
}

func (c *chain) append(line Line) (Line, error) {
	line.Schema, line.Instance, line.Sequence, line.Previous, line.RecordedAt = 1, c.name, c.at.Sequence+1, c.previous, time.Now().UTC()
	body := line.body()
	line.MAC = mac(c.key, body)
	raw, err := json.Marshal(line)
	if err != nil || len(raw) >= maxLine {
		return line, ErrUnavailable
	}
	if _, err := c.file.Write(append(raw, '\n')); err != nil {
		return line, ErrUnavailable
	}
	if c.file.Sync() != nil {
		return line, ErrUnavailable
	}
	c.at, c.previous = Position{line.Sequence, line.MAC}, digest(body)
	return line, nil
}

// Writer records one process's changes. It is safe for concurrent use.
type Writer struct {
	mu       sync.Mutex
	dir      string
	key      []byte
	instance string
	own      *chain
	closed   bool
}

// Open begins the journal if there is none. It creates no file for this process:
// one that changed nothing leaves nothing that could be lost.
func Open(dir, instance string, key []byte) (*Writer, error) {
	if !instancePattern.MatchString(instance) || len(key) != keyBytes {
		return nil, ErrConfiguration
	}
	info, err := os.Stat(dir)
	if err != nil || !info.IsDir() {
		return nil, ErrConfiguration
	}
	w := &Writer{dir: dir, key: append([]byte(nil), key...), instance: instance}
	if err := registering(dir, key, os.O_CREATE, func(*book) error { return nil }); err != nil {
		return nil, err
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

// Record implements access.SecurityJournal: the entry and its position are on
// stable storage when it returns nil.
func (w *Writer) Record(ctx context.Context, e access.Journaled) error {
	if ctx.Err() != nil {
		return ctx.Err()
	}
	w.mu.Lock()
	defer w.mu.Unlock()
	if w.closed {
		return ErrUnavailable
	}
	return registering(w.dir, w.key, os.O_CREATE, func(b *book) error {
		// Only a file that the register holds at exactly this writer's position is
		// continued. After a failed write, a loss or a new register it is a new one.
		if w.own == nil || b.positions[w.own.name] != w.own.at {
			if err := w.begin(b); err != nil {
				return err
			}
		}
		return w.write(b, Line{Kind: "mutation", Entry: &e})
	})
}

func (w *Writer) begin(b *book) error {
	w.release()
	part := make([]byte, 8)
	if _, err := rand.Read(part); err != nil {
		return ErrUnavailable
	}
	name := w.instance + "-" + hex.EncodeToString(part)
	f, err := os.OpenFile(filepath.Join(w.dir, name+".jsonl"), os.O_WRONLY|os.O_APPEND|os.O_CREATE|os.O_EXCL, 0o600)
	if err != nil {
		return ErrUnavailable
	}
	w.own = &chain{file: f, name: name, key: w.key}
	if err := syncDir(w.dir); err != nil {
		return err
	}
	return w.write(b, Line{Kind: "genesis", Register: b.Register})
}

// write puts one line in the file and then its position in the register. A crash
// between the two leaves the file one line ahead, with a change nobody was told of.
func (w *Writer) write(b *book, line Line) error {
	if _, err := w.own.append(line); err != nil {
		w.release() // its end is unknown: never append to it again
		return err
	}
	at := w.own.at
	return b.add(Line{Kind: "position", File: w.own.name, Position: &at})
}

func (w *Writer) release() {
	if w.own != nil {
		_ = w.own.file.Close()
		w.own = nil
	}
}

func (w *Writer) Close() error {
	w.mu.Lock()
	defer w.mu.Unlock()
	w.closed = true
	w.release()
	return nil
}

func (l Line) wellFormed() bool {
	carries := func(want ...string) bool {
		for field, has := range map[string]bool{"entry": l.Entry != nil, "register": l.Register != "", "file": l.File != "", "position": l.Position != nil,
			"approval": l.Approval != "", "ledgers": len(l.Ledgers) > 0, "scope": l.Scope != "", "opened": l.OpenedAt != nil} {
			if has != slices.Contains(want, field) {
				return false
			}
		}
		return l.Position == nil || l.Position.Sequence > 0 && l.Position.MAC != ""
	}
	if l.Instance != register {
		// A file from before there was a register names none.
		return l.Kind == "genesis" && (carries() || carries("register")) || l.Kind == "mutation" && carries("entry")
	}
	switch l.Kind {
	case "genesis":
		return carries()
	case "position":
		return carries("file", "position")
	case "loss":
		return carries("file", "position") || carries("file")
	case "gap":
		return carries("approval", "ledgers")
	case "reapproved":
		return carries("approval", "scope", "opened")
	}
	return false
}

// verify returns the file's whole lines. An unfinished last line is a write that
// never completed, so nobody was told of it; whether the lines before it are all
// there is for the positions to say.
func verify(raw, key []byte, instance string) ([]Line, error) {
	lines := []Line{}
	raw = raw[:bytes.LastIndexByte(raw, '\n')+1]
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
	if scanner.Err() != nil {
		return nil, ErrIntegrity
	}
	return lines, nil
}

// History is every file's verified changes, read together with the register.
type History struct {
	registered
	Entries []Line
	// Files maps each file's name to its SHA-256.
	Files map[string]string
}

// Unproven reports whether history is incomplete for this scope: a loss is on
// record, or the scope has not been verified under the approval that stands in for
// the last one.
func (h History) Unproven(scope string) bool {
	return len(h.Lost) > 0 || h.Approval != "" && h.Opened(h.Approval, scope).IsZero()
}

// Load verifies the register and every file under dir, and puts each new loss on
// record. Any unreadable, foreign or unauthenticated file fails the whole load: a
// partial history is not proof.
func Load(dir string, key []byte) (h History, err error) {
	if len(key) != keyBytes {
		return h, ErrConfiguration
	}
	err = registering(dir, key, 0, func(b *book) error {
		h, err = b.survey()
		return err
	})
	return h, err
}

func (b *book) survey() (History, error) {
	names, err := os.ReadDir(b.dir)
	if err != nil {
		return History{}, ErrUnavailable
	}
	h, found := History{Files: map[string]string{}}, map[string][]Line{}
	for _, n := range names {
		name, ok := strings.CutSuffix(n.Name(), ".jsonl")
		if !ok || !filePattern.MatchString(name) || !n.Type().IsRegular() {
			return History{}, ErrIntegrity
		}
		if name == register {
			continue
		}
		raw, err := os.ReadFile(filepath.Join(b.dir, n.Name()))
		if err != nil {
			return History{}, ErrUnavailable
		}
		if found[name], err = verify(raw, b.key, name); err != nil {
			return History{}, err
		}
		h.Files[name] = digest(raw)
		if len(found[name]) > 0 {
			h.Entries = append(h.Entries, found[name][1:]...)
		}
	}
	for name := range b.positions {
		if _, there := found[name]; !there {
			found[name] = nil
		}
	}
	for _, name := range slices.Sorted(maps.Keys(found)) {
		lines := found[name]
		if b.accounts(name, lines) {
			continue
		}
		loss := Line{Kind: "loss", File: name}
		if n := len(lines); n > 0 {
			loss.Position = &Position{lines[n-1].Sequence, lines[n-1].MAC}
		}
		if err := b.add(loss); err != nil {
			return History{}, err
		}
	}
	h.registered = b.registered
	slices.SortStableFunc(h.Entries, func(x, y Line) int {
		return cmp.Or(x.RecordedAt.Compare(y.RecordedAt), strings.Compare(x.Instance, y.Instance))
	})
	return h, nil
}

// accounts reports whether the register and the file agree. The file must hold the
// line the register names, and may be one line ahead of it (Writer.write). A file
// the register does not name was just begun, or is from before the register.
func (b *book) accounts(name string, lines []Line) bool {
	if at, named := b.positions[name]; named {
		n := int64(len(lines))
		return n >= at.Sequence && n <= at.Sequence+1 && lines[at.Sequence-1].MAC == at.MAC
	}
	return len(lines) == 0 || lines[0].Register == "" || lines[0].Register == b.Register && len(lines) == 1
}
