package savedroutes

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"sync"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/routinggraph"
)

var ErrSelection = errors.New("SAVED_SELECTION_EXPIRED")

// SelectionReference names one exact server-observed alternative. It cannot
// supply geometry, options, authority or a replacement graph/profile context.
type SelectionReference struct {
	Token       string `json:"token"`
	SetID       string `json:"set_id"`
	DirectionID string `json:"direction_id"`
	Alternative int    `json:"selected_alternative"`
	ComputedAt  string `json:"computed_at_utc"`
}

type selectionEntry struct {
	paths   []Path
	expires time.Time
	bytes   int
}

// Selections is an opt-in bounded staging area, not an admission registry or
// private authority cache. Publication accepts only trusted in-process results.
// Expiry never recalculates a path; durable same-key retries use stored bytes.
type Selections struct {
	mu      sync.Mutex
	entries map[string]selectionEntry
	bytes   int
	now     func() time.Time
	shared  *sharedSelections
}

func NewSelections() *Selections {
	return &Selections{entries: map[string]selectionEntry{}, now: time.Now}
}

// Inspect resolves only a server-staged calculation. The random token pins the
// entire immutable set, including its calculation timestamps; a geometry ID alone
// cannot select a different calculation with the same path. No private authority
// is cached here. Consumers must still authorize every private projection.
func (s *Selections) Inspect(token string, alternative int) (Path, error) {
	if len(token) != 64 || alternative < 0 || alternative > 2 {
		return Path{}, ErrInput
	}
	if _, err := hex.DecodeString(token); err != nil {
		return Path{}, ErrInput
	}
	if s == nil {
		return Path{}, ErrSelection
	}
	if s.shared != nil {
		return Path{}, ErrSelection
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	s.prune()
	entry, ok := s.entries[token]
	if !ok {
		return Path{}, ErrSelection
	}
	if alternative >= len(entry.paths) {
		return Path{}, ErrInput
	}
	return entry.paths[alternative], nil
}

func (s *Selections) prune() {
	for token, entry := range s.entries {
		if !s.now().Before(entry.expires) {
			delete(s.entries, token)
			s.bytes -= entry.bytes
		}
	}
}

func (s *Selections) Publish(routes []routinggraph.Direction, options routinggraph.ProfileOptions, c Context) (string, error) {
	if s == nil || s.shared != nil || len(routes) < 1 || len(routes) > 3 {
		return "", ErrInput
	}
	entry := selectionEntry{}
	for i, d := range routes {
		c.Alternative = i
		p, err := Select(d, options, c)
		if err != nil {
			return "", err
		}
		entry.paths = append(entry.paths, p)
		entry.bytes += len(p.raw)
	}
	var random [32]byte
	if _, err := rand.Read(random[:]); err != nil {
		return "", ErrSelection
	}
	token := hex.EncodeToString(random[:])
	s.mu.Lock()
	defer s.mu.Unlock()
	s.prune()
	for len(s.entries) >= 32 || s.bytes+entry.bytes > 8<<20 {
		var oldest string
		var expires time.Time
		for key, previous := range s.entries {
			if oldest == "" || previous.expires.Before(expires) {
				oldest, expires = key, previous.expires
			}
		}
		if oldest == "" {
			return "", ErrSelection
		}
		s.bytes -= s.entries[oldest].bytes
		delete(s.entries, oldest)
	}
	entry.expires = s.now().Add(30 * time.Minute)
	s.entries[token] = entry
	s.bytes += entry.bytes
	return token, nil
}

func validReference(ref SelectionReference) bool {
	_, err := hex.DecodeString(ref.Token)
	at, stampErr := time.Parse(time.RFC3339Nano, ref.ComputedAt)
	_, offset := at.Zone()
	return stampErr == nil && offset == 0 && err == nil && len(ref.Token) == 64 && identifier.MatchString(ref.SetID) && identifier.MatchString(ref.DirectionID) && ref.Alternative >= 0 && ref.Alternative <= 2
}

func matches(p Path, ref SelectionReference) bool {
	return p.doc.Context.SetID == ref.SetID && p.doc.Context.Alternative == ref.Alternative && p.doc.Direction.ID == ref.DirectionID && p.doc.Direction.ComputedAt == ref.ComputedAt
}

func (s *Selections) resolve(ref SelectionReference) (Path, error) {
	if !validReference(ref) {
		return Path{}, ErrInput
	}
	if s == nil {
		return Path{}, ErrSelection
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	s.prune()
	entry, ok := s.entries[ref.Token]
	if !ok {
		return Path{}, ErrSelection
	}
	if ref.Alternative >= len(entry.paths) || !matches(entry.paths[ref.Alternative], ref) {
		return Path{}, ErrInput
	}
	return entry.paths[ref.Alternative], nil
}

func (s Store) CreateSelection(ctx context.Context, actor access.Identity, key, name string, ref SelectionReference, selections *Selections) (access.Receipt, error) {
	if !validReference(ref) || !label(name) {
		return access.Receipt{}, ErrInput
	}
	p, err := selections.resolveContext(ctx, ref)
	if errors.Is(err, ErrSelection) {
		// A committed create may have lost its reply before process restart or
		// staging expiry. The operation's deterministic ID and original revision
		// recover its exact trusted path under CURRENT authority. Create then
		// checks the durable receipt/body hash again, with no new side effects.
		id, _, e := command(actor, "create:v1", key)
		if e != nil {
			return access.Receipt{}, e
		}
		original, e := s.Read(ctx, actor, id, 1)
		if e != nil {
			if errors.Is(e, access.ErrNotFound) || errors.Is(e, access.ErrDenied) {
				return access.Receipt{}, err
			}
			return access.Receipt{}, e
		}
		if !matches(original.Path, ref) {
			return access.Receipt{}, access.ErrIdempotencyConflict
		}
		p, err = original.Path, nil
	}
	if err != nil {
		return access.Receipt{}, err
	}
	return s.Create(ctx, actor, key, name, p)
}

// ReplaceSelection never recalculates or carries notes. After staging loss only
// the exact revision created by this command may recover a committed receipt.
func (s Store) ReplaceSelection(ctx context.Context, actor access.Identity, id, key string, expected int64, ref SelectionReference, selections *Selections) (access.Receipt, error) {
	if !validReference(ref) || expected < 1 || expected == int64(^uint64(0)>>1) {
		return access.Receipt{}, ErrInput
	}
	p, err := selections.resolveContext(ctx, ref)
	if errors.Is(err, ErrSelection) {
		original, e := s.Read(ctx, actor, id, expected+1)
		if e != nil {
			if errors.Is(e, access.ErrNotFound) || errors.Is(e, access.ErrDenied) {
				return access.Receipt{}, err
			}
			return access.Receipt{}, e
		}
		if original.PathRevision != expected+1 || !matches(original.Path, ref) {
			return access.Receipt{}, access.ErrIdempotencyConflict
		}
		p, err = original.Path, nil
	}
	if err != nil {
		return access.Receipt{}, err
	}
	return s.ReplacePath(ctx, actor, id, key, expected, p)
}
