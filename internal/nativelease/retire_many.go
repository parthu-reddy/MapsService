package nativelease

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"os"
	"path/filepath"
	"sort"
	"syscall"
	"time"
)

func (s *Store) exclusiveFiles(ctx context.Context, names []string) (files []*os.File, err error) {
	if len(names) < 1 || len(names) > MaxProcessFiles {
		return nil, ErrIntegrity
	}
	ordered := append([]string(nil), names...)
	sort.Strings(ordered)
	openedFiles := []*os.File{}
	defer func() {
		if err != nil {
			for _, f := range openedFiles {
				_ = f.Close()
			}
		}
	}()
	for i, name := range ordered {
		if i > 0 && ordered[i-1] == name {
			return nil, ErrIntegrity
		}
		f, state, e := s.lock(ctx, name, true)
		if e != nil {
			return nil, e
		}
		openedFiles = append(openedFiles, f)
		if state == 'R' {
			return nil, ErrRetired
		}
	}
	return openedFiles, nil
}

// ProbeExclusive checks the entire physical selection without writing retirement
// state. The callback holds every exclusive lock; it cannot acquire these files.
func (s *Store) ProbeExclusive(ctx context.Context, names []string, fn func() error) (err error) {
	started := time.Now()
	defer func() { failure(started, "exclusive_probe", err) }()
	files, err := s.exclusiveFiles(ctx, names)
	if err != nil {
		return err
	}
	defer func() {
		for _, f := range files {
			_ = f.Close()
		}
	}()
	if fn == nil {
		return ErrIntegrity
	}
	return fn()
}

// RetireMany obtains the complete physical selection before writing synced
// failure fences. Partial errors/crashes remain fenced for explicit retry. The
// trusted action must durably prohibit publication before deleting any bytes.
func (s *Store) RetireMany(parent context.Context, names []string, fn func(context.Context) error) (err error) {
	started := time.Now()
	defer func() { failure(started, "retire_many", err) }()
	ctx, cancel := context.WithTimeout(parent, 30*time.Second)
	defer cancel()
	if fn == nil {
		return ErrIntegrity
	}
	files, err := s.exclusiveFiles(ctx, names)
	if err != nil {
		return err
	}
	defer func() {
		for _, f := range files {
			_ = f.Close()
		}
	}()
	for _, f := range files {
		if err = setState(f, 'F'); err != nil {
			return err
		}
	}
	if ctx.Err() != nil {
		return ErrContext
	}
	if e := fn(ctx); e != nil {
		return errors.Join(ErrAction, e)
	}
	if ctx.Err() != nil {
		return ErrContext
	}
	for _, f := range files {
		if err = setState(f, 'R'); err != nil {
			return err
		}
	}
	return nil
}

// CheckFenced permits recovery of a missing file only when its existing private
// physical lock inode already carries a durable F/R fence. It creates nothing,
// never clears a fence and never treats an arbitrary absent path as collected.
func (s *Store) CheckFenced(ctx context.Context, name string) (err error) {
	started := time.Now()
	defer func() { failure(started, "check_fenced", err) }()
	if ctx.Err() != nil {
		return ErrContext
	}
	if !filepath.IsAbs(name) || filepath.Clean(name) != name || s.check() != nil {
		return ErrIntegrity
	}
	key := sha256.Sum256([]byte(name))
	f, e := s.root.OpenFile(hex.EncodeToString(key[:])+".lock", os.O_RDONLY|syscall.O_NOFOLLOW, 0)
	if e != nil {
		return ErrIntegrity
	}
	defer f.Close()
	info, e := f.Stat()
	if e != nil || !privateFile(info) {
		return ErrIntegrity
	}
	if e = flock(f, syscall.LOCK_EX); e != nil {
		return e
	}
	var state [1]byte
	if n, e := f.ReadAt(state[:], 0); e != nil || n != 1 || (state[0] != 'F' && state[0] != 'R') {
		return ErrIntegrity
	}
	return nil
}

// BoundDirectory prevents a caller from substituting a fresh lock namespace
// while native children still hold leases in the configured persistent store.
func (s *Store) BoundDirectory(directory string) bool {
	return s != nil && directory == s.path && s.check() == nil
}
