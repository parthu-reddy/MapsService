package releasestartup

import (
	"cmp"
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"fmt"
	"io"
	"maps"
	"math"
	"os"
	"path/filepath"
	"slices"
	"sort"
	"strings"
	"syscall"
	"time"
)

var ErrInventoryCapacity = errors.New("NATIVE_INVENTORY_CAPACITY_GATE")

const MaxNativeReserveBytes uint64 = 1 << 62

// LoadPinned binds inspection to the exact reviewed configuration bytes.
func LoadPinned(name, expected string) (Config, error) {
	raw, err := ReadFile(name, 32<<10)
	if err != nil {
		return Config{}, ErrConfiguration
	}
	sum := sha256.Sum256(raw)
	if hex.EncodeToString(sum[:]) != expected {
		return Config{}, ErrConfiguration
	}
	return decode(raw)
}

// InventoryLimits bounds read-only engineering inspection, not deletion policy.
type InventoryLimits struct {
	MaxFiles     int
	MaxBytes     int64
	ReserveBytes uint64
	PrivateFiles []string
}

type FileReference struct {
	Bundle string `json:"bundle"`
	Role   string `json:"role"`
}
type NativeFile struct {
	Path       string          `json:"path"`
	SHA256     string          `json:"sha256"`
	Bytes      int64           `json:"bytes"`
	References []FileReference `json:"references"`
}
type NativeStorage struct {
	Device               string `json:"device"`
	AvailableBytes       uint64 `json:"available_bytes"`
	RequiredReserveBytes uint64 `json:"required_reserve_bytes"`
	ReserveSatisfied     bool   `json:"reserve_satisfied"`
	MeasurementScope     string `json:"measurement_scope"`
}
type NativeInventory struct {
	Scope                string          `json:"scope"`
	Files                []NativeFile    `json:"files"`
	Bytes                int64           `json:"bytes"`
	Storage              []NativeStorage `json:"storage"`
	DeletionAuthorized   bool            `json:"deletion_authorized"`
	UnverifiedReferences []string        `json:"unverified_references"`
}

// InspectNativeFiles inventories only explicit configured serving inputs. Every
// file remains protected. This neither establishes exclusive ownership nor
// enumerates external engine storage, saved references, sessions or in-flight
// work. Invoke inside InspectRetention for a frozen registry projection. The
// host must keep configured inputs immutable; no filesystem snapshot is implied.
func InspectNativeFiles(parent context.Context, c Config, limits InventoryLimits) (NativeInventory, error) {
	started := time.Now()
	ctx, cancel := context.WithTimeout(parent, 6*time.Second)
	defer cancel()
	var entropy [16]byte
	if _, err := rand.Read(entropy[:]); err != nil {
		return NativeInventory{}, ErrConfiguration
	}
	s := &inventoryScan{ctx: ctx, limits: limits, stage: "configuration", files: map[string]*scannedFile{}, storage: map[string]NativeStorage{}}
	err := s.run(c)
	if err != nil {
		cause := "input_integrity"
		if ctx.Err() != nil {
			cause = "context_unavailable"
		} else if errors.Is(err, ErrInventoryCapacity) {
			cause = "capacity_gate"
		}
		log.Error("native_inventory_failed", "operation", "release_native_inventory", "stage", s.stage, "run_id", hex.EncodeToString(entropy[:]), "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
	}
	return s.out, err
}

// inventoryScan reads every configured file once, under one limit for all targets together.
type inventoryScan struct {
	ctx     context.Context
	limits  InventoryLimits
	stage   string // named by the log line of a failure
	entries int
	files   map[string]*scannedFile
	storage map[string]NativeStorage // by device
	out     NativeInventory
}
type scannedFile struct {
	NativeFile
	info os.FileInfo
}

func (l InventoryLimits) valid() bool {
	return l.MaxFiles >= 1 && l.MaxFiles <= 4096 && l.MaxBytes >= 1 && l.MaxBytes <= 256<<20 && l.ReserveBytes >= 1<<20 && l.ReserveBytes <= MaxNativeReserveBytes
}

func (s *inventoryScan) run(c Config) error {
	if !s.limits.valid() {
		return ErrConfiguration
	}
	s.out = NativeInventory{Scope: "configured_files_all_protected_not_deletion_eligibility", Files: []NativeFile{}, Storage: []NativeStorage{}, UnverifiedReferences: []string{"unconfigured_files_and_exclusive_ownership", "external_engine_storage", "saved_and_user_references", "sessions_and_inflight_work", "atomic_runtime_drain_and_file_retirement", "effective_host_and_container_storage_limits"}}
	targets, err := inventoryTargets(c, s.limits.PrivateFiles)
	if err != nil {
		return err
	}
	s.stage = "files"
	for _, name := range slices.Sorted(maps.Keys(targets)) {
		if err = s.scan(name, targets[name].directory, targets[name].references); err != nil {
			return err
		}
	}
	s.stage = "storage"
	return s.finish()
}

// scan reads one configured file or folder, which must keep its place while it is read.
func (s *inventoryScan) scan(name string, directory bool, references []FileReference) error {
	resolved, err := filepath.EvalSymlinks(name)
	if err != nil || resolved != name || filepath.Clean(name) != name {
		return ErrConfiguration
	}
	rootName, leaf := name, "."
	if !directory {
		rootName, leaf = filepath.Dir(name), filepath.Base(name)
	}
	root, err := os.OpenRoot(rootName)
	if err != nil {
		return ErrConfiguration
	}
	defer root.Close()
	if !directory {
		info, err := root.Lstat(leaf)
		if err != nil || !info.Mode().IsRegular() {
			return ErrConfiguration
		}
	}
	rootInfo, err := root.Stat(".")
	if err != nil {
		return ErrConfiguration
	}
	rootStat, ok := rootInfo.Sys().(*syscall.Stat_t)
	if !ok {
		return ErrConfiguration
	}
	err = walkInventory(s.ctx, root, leaf, 0, &s.entries, s.limits.MaxFiles*16, func(relative string) error {
		return s.visit(root, rootName, relative, rootStat, references)
	})
	if err != nil {
		return err
	}
	// Inspect each configured filesystem after the bounded tree read,
	// including empty roots. Shared files do not multiply storage bytes.
	if err = s.measure(root); err != nil {
		return err
	}
	current, err := os.Lstat(rootName)
	if err != nil || !current.IsDir() || !os.SameFile(rootInfo, current) {
		return ErrConfiguration
	}
	return nil
}

func (s *inventoryScan) visit(root *os.Root, rootName, relative string, rootStat *syscall.Stat_t, references []FileReference) error {
	if err := s.ctx.Err(); err != nil {
		return err
	}
	info, err := root.Lstat(relative)
	if err != nil {
		return ErrConfiguration
	}
	stat, ok := info.Sys().(*syscall.Stat_t)
	if !ok || stat.Dev != rootStat.Dev {
		return ErrConfiguration
	}
	if info.IsDir() {
		return nil
	}
	if !info.Mode().IsRegular() || stat.Nlink != 1 || info.Size() < 0 {
		return ErrConfiguration
	}
	path := filepath.Join(rootName, relative)
	if prior := s.files[path]; prior != nil {
		if !unchangedFile(prior.info, info) {
			return ErrConfiguration
		}
		prior.References = append(prior.References, references...)
		return nil
	}
	if len(s.files) >= s.limits.MaxFiles || info.Size() > s.limits.MaxBytes-s.out.Bytes {
		return ErrInventoryCapacity
	}
	hash, err := s.hash(root, relative, info)
	if err != nil {
		return err
	}
	s.files[path] = &scannedFile{NativeFile{path, hash, info.Size(), append([]FileReference{}, references...)}, info}
	s.out.Bytes += info.Size()
	return nil
}

func unchangedFile(before, after os.FileInfo) bool {
	return os.SameFile(before, after) && before.Size() == after.Size() && before.Mode() == after.Mode() && before.ModTime().Equal(after.ModTime())
}

// hash reads exactly the bytes that info promises, and refuses a file that changed meanwhile.
func (s *inventoryScan) hash(root *os.Root, name string, info os.FileInfo) (string, error) {
	f, err := root.Open(name)
	if err != nil {
		return "", ErrConfiguration
	}
	defer f.Close()
	opened, err := f.Stat()
	if err != nil || !os.SameFile(info, opened) {
		return "", ErrConfiguration
	}
	h := sha256.New()
	buffer := make([]byte, 64<<10)
	var size int64
	for {
		if err = s.ctx.Err(); err != nil {
			return "", err
		}
		n, readErr := f.Read(buffer)
		size += int64(n)
		if size > info.Size() {
			return "", ErrConfiguration
		}
		_, _ = h.Write(buffer[:n])
		if readErr == io.EOF {
			break
		}
		if readErr != nil {
			return "", ErrConfiguration
		}
	}
	after, err := root.Lstat(name)
	if err != nil || size != info.Size() || !unchangedFile(info, after) {
		return "", ErrConfiguration
	}
	return hex.EncodeToString(h.Sum(nil)), nil
}

// measure keeps the least free space that any look at a device has reported.
func (s *inventoryScan) measure(root *os.Root) error {
	dir, err := root.Open(".")
	if err != nil {
		return ErrConfiguration
	}
	defer dir.Close()
	info, err := dir.Stat()
	if err != nil {
		return ErrConfiguration
	}
	stat, ok := info.Sys().(*syscall.Stat_t)
	var disk syscall.Statfs_t
	if !ok || syscall.Fstatfs(int(dir.Fd()), &disk) != nil || disk.Bsize <= 0 || uint64(disk.Bavail) > math.MaxUint64/uint64(disk.Bsize) {
		return ErrConfiguration
	}
	device := fmt.Sprint(stat.Dev)
	available := uint64(disk.Bavail) * uint64(disk.Bsize)
	if prior, ok := s.storage[device]; ok {
		available = min(available, prior.AvailableBytes)
	}
	s.storage[device] = NativeStorage{device, available, s.limits.ReserveBytes, available >= s.limits.ReserveBytes, "filesystem_report_not_host_or_quota_admission"}
	return nil
}

// finish orders the lists and refuses a device that is below the reserve.
func (s *inventoryScan) finish() error {
	for _, path := range slices.Sorted(maps.Keys(s.files)) {
		file := s.files[path].NativeFile
		slices.SortFunc(file.References, func(a, b FileReference) int {
			return cmp.Or(strings.Compare(a.Bundle, b.Bundle), strings.Compare(a.Role, b.Role))
		})
		s.out.Files = append(s.out.Files, file)
	}
	reserved := true
	for _, device := range slices.Sorted(maps.Keys(s.storage)) {
		s.out.Storage = append(s.out.Storage, s.storage[device])
		reserved = reserved && s.storage[device].ReserveSatisfied
	}
	if !reserved {
		return ErrInventoryCapacity
	}
	return s.ctx.Err()
}

// ReadDir is bounded before allocation, unlike WalkDir's whole-directory read.
func walkInventory(ctx context.Context, root *os.Root, name string, depth int, entries *int, limit int, visit func(string) error) error {
	if err := ctx.Err(); err != nil {
		return err
	}
	(*entries)++
	if *entries > limit || depth > 32 {
		return ErrInventoryCapacity
	}
	info, err := root.Lstat(name)
	if err != nil {
		return ErrConfiguration
	}
	if err := visit(name); err != nil {
		return err
	}
	if !info.IsDir() {
		return nil
	}
	dir, err := root.Open(name)
	if err != nil {
		return ErrConfiguration
	}
	defer dir.Close()
	opened, err := dir.Stat()
	if err != nil || !os.SameFile(info, opened) {
		return ErrConfiguration
	}
	children, err := dir.ReadDir(limit - *entries + 1)
	if err != nil && err != io.EOF {
		return ErrConfiguration
	}
	if len(children) > limit-*entries {
		return ErrInventoryCapacity
	}
	sort.Slice(children, func(i, j int) bool { return children[i].Name() < children[j].Name() })
	for _, child := range children {
		if err := walkInventory(ctx, root, filepath.Join(name, child.Name()), depth+1, entries, limit, visit); err != nil {
			return err
		}
	}
	after, err := root.Lstat(name)
	if err != nil || !os.SameFile(info, after) || !info.ModTime().Equal(after.ModTime()) {
		return ErrConfiguration
	}
	return nil
}
