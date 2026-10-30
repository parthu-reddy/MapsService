// Package nativelease fences cooperating local readers of immutable physical
// files. It does not discover references, admit sources or authorize deletion.
package nativelease

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"io"
	"log/slog"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"syscall"
	"time"
)

var (
	ErrIntegrity = errors.New("NATIVE_LEASE_INTEGRITY")
	ErrBusy      = errors.New("NATIVE_LEASE_BUSY")
	ErrRetired   = errors.New("NATIVE_LEASE_RETIRED")
	ErrContext   = errors.New("NATIVE_LEASE_CONTEXT")
	ErrAction    = errors.New("NATIVE_LEASE_ACTION_FAILED")
	ErrStart     = errors.New("NATIVE_CHILD_START_FAILED")
	ErrExit      = errors.New("NATIVE_CHILD_EXIT_FAILED")
)

const MarkerName = ".maps-native-reader-leases"
const Marker = "maps-native-reader-leases-v1\n"

var log = slog.New(slog.NewJSONHandler(os.Stderr, nil))

// Store's directory is a dedicated host-owned control directory, separate from
// payloads, private connection files and evidence. The host creates its marker
// explicitly. Never unlink/replace its lock files: their inode is the fence.
// Local flock semantics are required; remote/distributed stores are unsupported.
type Store struct {
	root *os.Root
	path string
	info os.FileInfo
}

func failure(started time.Time, stage string, err error) {
	if err == nil {
		return
	}
	cause := "input_integrity"
	switch {
	case errors.Is(err, ErrBusy):
		cause = "readers_busy"
	case errors.Is(err, ErrRetired):
		cause = "retirement_fenced"
	case errors.Is(err, ErrContext):
		cause = "context_unavailable"
	case errors.Is(err, ErrAction):
		cause = "retirement_action_failed"
	case errors.Is(err, ErrStart):
		cause = "child_start_unavailable"
	case errors.Is(err, ErrExit):
		cause = "child_exit_unsuccessful"
	}
	var entropy [16]byte
	_, _ = rand.Read(entropy[:])
	log.Error("native_reader_lease_failed", "operation", "native_reader_lease", "stage", stage, "run_id", hex.EncodeToString(entropy[:]), "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
}

func canonical(name string) bool {
	if !filepath.IsAbs(name) || filepath.Clean(name) != name || name == string(filepath.Separator) {
		return false
	}
	resolved, err := filepath.EvalSymlinks(name)
	return err == nil && resolved == name
}

func privateFile(info os.FileInfo) bool {
	st, ok := info.Sys().(*syscall.Stat_t)
	return ok && info.Mode().IsRegular() && info.Mode().Perm() == 0600 && st.Nlink == 1 && st.Uid == uint32(os.Geteuid())
}

// Open never marks an arbitrary existing directory as managed.
func Open(directory string) (store *Store, err error) {
	started := time.Now()
	defer func() { failure(started, "control_directory", err) }()
	if !canonical(directory) {
		return nil, ErrIntegrity
	}
	r, e := os.OpenRoot(directory)
	if e != nil {
		return nil, ErrIntegrity
	}
	defer func() {
		if err != nil {
			_ = r.Close()
		}
	}()
	info, e := r.Stat(".")
	if e != nil || !info.IsDir() || info.Mode().Perm() != 0700 {
		return nil, ErrIntegrity
	}
	st, ok := info.Sys().(*syscall.Stat_t)
	if !ok || st.Uid != uint32(os.Geteuid()) {
		return nil, ErrIntegrity
	}
	s := &Store{root: r, path: directory, info: info}
	if s.check() != nil {
		return nil, ErrIntegrity
	}
	return s, nil
}

func (s *Store) Close() error { return s.root.Close() }

func (s *Store) check() error {
	if !canonical(s.path) {
		return ErrIntegrity
	}
	now, err := os.Lstat(s.path)
	if err != nil || !os.SameFile(s.info, now) || now.Mode().Perm() != 0700 {
		return ErrIntegrity
	}
	info, err := s.root.Lstat(MarkerName)
	if err != nil || !privateFile(info) || info.Size() != int64(len(Marker)) {
		return ErrIntegrity
	}
	f, err := s.root.OpenFile(MarkerName, os.O_RDONLY|syscall.O_NOFOLLOW, 0)
	if err != nil {
		return ErrIntegrity
	}
	defer f.Close()
	opened, err := f.Stat()
	if err != nil || !os.SameFile(info, opened) {
		return ErrIntegrity
	}
	raw, err := io.ReadAll(io.LimitReader(f, int64(len(Marker)+1)))
	if err != nil || string(raw) != Marker {
		return ErrIntegrity
	}
	return nil
}

// objectKey is physical-path based, not a content hash: equal content at two
// paths is two objects, and different release references to one path share a
// fence. Symlinks and hardlinks refuse rather than creating alias lock keys.
func objectKey(name string) (string, os.FileInfo, error) {
	if !canonical(name) {
		return "", nil, ErrIntegrity
	}
	info, err := os.Lstat(name)
	if err != nil || !info.Mode().IsRegular() {
		return "", nil, ErrIntegrity
	}
	st, ok := info.Sys().(*syscall.Stat_t)
	if !ok || st.Nlink != 1 {
		return "", nil, ErrIntegrity
	}
	h := sha256.Sum256([]byte(name))
	return hex.EncodeToString(h[:]) + ".lock", info, nil
}

func flock(f *os.File, kind int) error {
	err := syscall.Flock(int(f.Fd()), kind|syscall.LOCK_NB)
	if errors.Is(err, syscall.EWOULDBLOCK) || errors.Is(err, syscall.EAGAIN) {
		return ErrBusy
	}
	if err != nil {
		return ErrIntegrity
	}
	return nil
}

func (s *Store) lock(ctx context.Context, name string, exclusive bool) (file *os.File, state byte, err error) {
	if ctx.Err() != nil {
		return nil, 0, ErrContext
	}
	if s.check() != nil {
		return nil, 0, ErrIntegrity
	}
	key, before, err := objectKey(name)
	if err != nil || strings.HasPrefix(name, s.path+string(filepath.Separator)) {
		return nil, 0, ErrIntegrity
	}
	f, e := s.root.OpenFile(key, os.O_RDWR|os.O_CREATE|os.O_EXCL|syscall.O_NOFOLLOW, 0600)
	created := e == nil
	if errors.Is(e, os.ErrExist) {
		f, e = s.root.OpenFile(key, os.O_RDWR|syscall.O_NOFOLLOW, 0)
	}
	if e != nil {
		return nil, 0, ErrIntegrity
	}
	defer func() {
		if err != nil {
			_ = f.Close()
		}
	}()
	kind := syscall.LOCK_SH
	if created || exclusive {
		kind = syscall.LOCK_EX
	}
	if err = flock(f, kind); err != nil {
		return nil, 0, err
	}
	opened, e := f.Stat()
	linked, le := s.root.Lstat(key)
	if e != nil || le != nil || !privateFile(opened) || !os.SameFile(opened, linked) {
		return nil, 0, ErrIntegrity
	}
	if created {
		if err = setState(f, 'A'); err != nil {
			return nil, 0, err
		}
		// Persist the directory entry before any reader or retirement can use it.
		dir, e := s.root.Open(".")
		if e != nil {
			return nil, 0, ErrIntegrity
		}
		e = dir.Sync()
		_ = dir.Close()
		if e != nil {
			return nil, 0, ErrIntegrity
		}
		if !exclusive {
			if err = flock(f, syscall.LOCK_SH); err != nil {
				return nil, 0, err
			}
		}
	}
	info, e := f.Stat()
	var raw [1]byte
	if e != nil || info.Size() != 1 {
		return nil, 0, ErrIntegrity
	}
	if _, e = f.ReadAt(raw[:], 0); e != nil || (raw[0] != 'A' && raw[0] != 'F' && raw[0] != 'R') {
		return nil, 0, ErrIntegrity
	}
	after, e := os.Lstat(name)
	if ctx.Err() != nil {
		return nil, 0, ErrContext
	}
	if e != nil || !os.SameFile(before, after) || before.Size() != after.Size() || !before.ModTime().Equal(after.ModTime()) || s.check() != nil {
		return nil, 0, ErrIntegrity
	}
	return f, raw[0], nil
}

func setState(f *os.File, state byte) error {
	if n, err := f.WriteAt([]byte{state}, 0); err != nil || n != 1 {
		return ErrIntegrity
	}
	if f.Sync() != nil {
		return ErrIntegrity
	}
	return nil
}

// Lease.Close closes its descriptor without LOCK_UN: inherited/duplicated child
// descriptors must keep the same shared lock until their last close or exit.
type Lease struct {
	mu   sync.Mutex
	file *os.File
}

func (s *Store) Acquire(ctx context.Context, name string) (lease *Lease, err error) {
	started := time.Now()
	defer func() { failure(started, "acquire", err) }()
	f, state, err := s.lock(ctx, name, false)
	if err != nil {
		return nil, err
	}
	if state != 'A' {
		_ = f.Close()
		return nil, ErrRetired
	}
	return &Lease{file: f}, nil
}

func (l *Lease) Close() error {
	l.mu.Lock()
	defer l.mu.Unlock()
	if l.file == nil {
		return nil
	}
	err := l.file.Close()
	l.file = nil
	return err
}

// Dup supplies an independently owned descriptor for exec.Cmd.ExtraFiles. Close
// the duplicate in the parent after Start; the child must preserve its inherited
// descriptor for its entire read lifetime. An uncooperative engine is unverified.
func (l *Lease) Dup() (*os.File, error) {
	l.mu.Lock()
	defer l.mu.Unlock()
	if l.file == nil {
		return nil, ErrRetired
	}
	syscall.ForkLock.RLock()
	fd, err := syscall.Dup(int(l.file.Fd()))
	if err != nil {
		syscall.ForkLock.RUnlock()
		return nil, ErrIntegrity
	}
	syscall.CloseOnExec(fd)
	syscall.ForkLock.RUnlock()
	return os.NewFile(uintptr(fd), "native-reader-lease"), nil
}

// Retire runs a trusted bounded action only with exclusive physical-reader
// ownership. Publication, shared references, retention and resource policy must
// already be fenced independently. This is not permission to remove the file.
// A synced pre-action fence survives errors/crashes; only an explicit Retire
// retries it. Successful retirement permanently refuses readers at this path.
func (s *Store) Retire(parent context.Context, name string, action func(context.Context) error) (err error) {
	started := time.Now()
	defer func() { failure(started, "retire", err) }()
	ctx, cancel := context.WithTimeout(parent, 30*time.Second)
	defer cancel()
	if action == nil {
		return ErrIntegrity
	}
	f, state, err := s.lock(ctx, name, true)
	if err != nil {
		return err
	}
	defer f.Close()
	if state == 'R' {
		return ErrRetired
	}
	if err = setState(f, 'F'); err != nil {
		return err
	}
	if ctx.Err() != nil {
		return ErrContext
	}
	if action(ctx) != nil {
		return ErrAction
	}
	if ctx.Err() != nil {
		return ErrContext
	}
	return setState(f, 'R')
}
