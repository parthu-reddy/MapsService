package releases

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"io"
	"io/fs"
	"log/slog"
	"maps"
	"math"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"syscall"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/nativelease"
	"mapsservice.local/maps/internal/platform/digest"
)

const NativeCacheMarkerName = ".maps-generated-native-cache"
const NativeCacheMarker = "maps-generated-native-cache-v1\n"
const MaxNativeGCFiles = 64

var ErrNativeCapacity = errors.New("NATIVE_COLLECTION_CAPACITY_GATE")

type NativeOwnedFile struct {
	Name   string   `json:"name"`
	SHA256 string   `json:"sha256"`
	Bytes  int64    `json:"bytes"`
	Sets   []string `json:"sets"`
}
type NativeOwnership struct {
	LeaseDirectory   string            `json:"lease_directory"`
	Version          int               `json:"version"`
	Directory        string            `json:"directory"`
	GraphDirectories map[string]string `json:"graph_directories"`
	RuntimeFiles     []string          `json:"runtime_files"`
	Bindings         []NativeBinding   `json:"bindings"`
	Files            []NativeOwnedFile `json:"files"`
}
type NativeCapacity struct {
	MeasuredAt              time.Time `json:"measured_at"`
	HostAvailableBytes      uint64    `json:"host_available_bytes"`
	ContainerAvailableBytes uint64    `json:"container_available_bytes"`
	ReserveBytes            uint64    `json:"reserve_bytes"`
}
type NativeGCPolicy struct {
	Document        []byte
	Rules           RetentionRules
	SHA256          string
	OwnershipSHA256 string
	Capacity        NativeCapacity
	AsOf            time.Time
	DryRun          bool
}
type NativeGCResult struct {
	Retained                []string `json:"retained"`
	Eligible                []string `json:"eligible"`
	Deleted                 []string `json:"deleted"`
	PreviouslyCollected     []string `json:"previously_collected"`
	RetiredSets             []string `json:"retired_sets"`
	DeletedBytes            int64    `json:"deleted_bytes"`
	EffectiveAvailableBytes uint64   `json:"effective_available_bytes"`
	DryRun                  bool     `json:"dry_run"`
}

func validateNativeOwnership(raw []byte, pin string) (NativeOwnership, error) {
	var c NativeOwnership
	if digest.Hex(raw) != pin || strict(raw, &c) != nil || c.Version != 1 || !filepath.IsAbs(c.Directory) || filepath.Clean(c.Directory) != c.Directory || c.Directory == "/" || len(c.Files) < 1 || len(c.Files) > MaxNativeGCFiles || len(c.Bindings) < 1 || len(c.Bindings) > 4 {
		return c, ErrInput
	}
	owners := map[string]bool{}
	for _, b := range c.Bindings {
		if !hashPattern.MatchString(b.SetSHA256) || owners[b.SetSHA256] || !nativeIdentity(b.GraphRelease) || !nativeIdentity(b.ProfileRelease) {
			return c, ErrInput
		}
		owners[b.SetSHA256] = true
	}
	if !filepath.IsAbs(c.LeaseDirectory) || filepath.Clean(c.LeaseDirectory) != c.LeaseDirectory || c.LeaseDirectory == "/" || c.LeaseDirectory == c.Directory || strings.HasPrefix(c.LeaseDirectory, c.Directory+"/") || strings.HasPrefix(c.Directory, c.LeaseDirectory+"/") {
		return c, ErrInput
	}
	if len(c.GraphDirectories) != len(c.Bindings) {
		return c, ErrInput
	}
	for id, dir := range c.GraphDirectories {
		if !owners[id] || !fs.ValidPath(dir) || dir == "." {
			return c, ErrInput
		}
	}
	names := map[string]bool{}
	var total int64
	for _, f := range c.Files {
		if !fs.ValidPath(f.Name) || f.Name == NativeCacheMarkerName || names[f.Name] || !hashPattern.MatchString(f.SHA256) || f.Bytes < 1 || f.Bytes > 32<<20 || len(f.Sets) < 1 || len(f.Sets) > 4 {
			return c, ErrInput
		}
		names[f.Name] = true
		total += f.Bytes
		seen := map[string]bool{}
		for _, id := range f.Sets {
			if !owners[id] || seen[id] {
				return c, ErrInput
			}
			seen[id] = true
		}
	}
	for _, name := range c.RuntimeFiles {
		if !names[name] {
			return c, ErrInput
		}
	}
	if total > 128<<20 {
		return c, ErrQuota
	}
	return c, nil
}

func nativeAvailable(root *os.Root, c NativeCapacity, now time.Time) (uint64, error) {
	_, offset := c.MeasuredAt.Zone()
	if c.ReserveBytes < 1<<20 || c.ReserveBytes > 1<<62 || offset != 0 || c.MeasuredAt.IsZero() || c.MeasuredAt.After(now) || c.MeasuredAt.Before(now.Add(-5*time.Minute)) {
		return 0, ErrInput
	}
	f, err := root.Open(".")
	if err != nil {
		return 0, ErrInput
	}
	defer f.Close()
	var stat syscall.Statfs_t
	if syscall.Fstatfs(int(f.Fd()), &stat) != nil || stat.Bsize < 1 || stat.Bavail != 0 && uint64(stat.Bsize) > math.MaxUint64/stat.Bavail {
		return 0, ErrInput
	}
	available := uint64(stat.Bsize) * stat.Bavail
	available = min(available, c.HostAvailableBytes, c.ContainerAvailableBytes)
	if available < c.ReserveBytes {
		return available, ErrNativeCapacity
	}
	return available, nil
}

func nativeFileValid(ctx context.Context, root *os.Root, file NativeOwnedFile) error {
	info, err := root.Lstat(file.Name)
	if err != nil {
		return err
	}
	stat, ok := info.Sys().(*syscall.Stat_t)
	if !ok || stat.Nlink != 1 || !info.Mode().IsRegular() || info.Size() != file.Bytes {
		return ErrCompatibility
	}
	f, err := root.OpenFile(file.Name, os.O_RDONLY|syscall.O_NOFOLLOW, 0)
	if err != nil {
		return ErrCompatibility
	}
	defer f.Close()
	opened, err := f.Stat()
	if err != nil || !os.SameFile(info, opened) {
		return ErrCompatibility
	}
	h := sha256.New()
	buffer := make([]byte, 64<<10)
	var count int64
	for {
		if ctx.Err() != nil {
			return access.ErrUnavailable
		}
		n, e := f.Read(buffer)
		if n > 0 {
			count += int64(n)
			if count > file.Bytes {
				return ErrCompatibility
			}
			_, _ = h.Write(buffer[:n])
		}
		if e == io.EOF {
			break
		}
		if e != nil {
			return ErrCompatibility
		}
	}
	if count != file.Bytes || hex.EncodeToString(h.Sum(nil)) != file.SHA256 {
		return ErrCompatibility
	}
	after, err := root.Lstat(file.Name)
	if err != nil || !os.SameFile(info, after) || info.Size() != after.Size() || !info.ModTime().Equal(after.ModTime()) {
		return ErrCompatibility
	}
	return nil
}

// CollectNative is an unmounted engineering operator operation. Ownership is a
// hash-pinned, closed inventory of a NEW dedicated generated-native-copy cache;
// never mark source uploads, evidence, user data or existing public releases.
// Source/external files lie outside this root and cannot be removed. The marked
// root and lease control directory must be trusted immutable local storage.
//
// Durable native-set retirement commits before bytes are removed, prohibiting
// re-publication/new saved references after connection loss. Physical leases
// exclude all cooperating native readers. Failed/partial operations preserve
// permanent fences and are retryable with the same catalog/policy. No registry
// manifest, existing user record, source upload or retained release is rewritten.
func (s Store) CollectNative(parent context.Context, ownershipRaw []byte, policy NativeGCPolicy, leases *nativelease.Store, logger *slog.Logger) (NativeGCResult, error) {
	ctx, cancel := context.WithTimeout(parent, 30*time.Second)
	defer cancel()
	started := time.Now()
	var entropy [16]byte
	_, _ = rand.Read(entropy[:])
	if logger == nil {
		logger = slog.Default()
	}
	n := &nativeSweep{policy: policy, leases: leases, stage: "policy", retire: map[string]bool{},
		result: NativeGCResult{Retained: []string{}, Eligible: []string{}, Deleted: []string{}, PreviouslyCollected: []string{}, RetiredSets: []string{}, DryRun: policy.DryRun}}
	defer n.close()
	err := n.run(ctx, s, ownershipRaw)
	if err != nil {
		logger.Error("native_collection_failed", "operation", "native_collection", "stage", n.stage, "run_id", hex.EncodeToString(entropy[:]), "duration_seconds", time.Since(started).Seconds(), "error_kind", nativeGCCause(ctx, err), "deleted_files", len(n.result.Deleted))
	}
	return n.result, err
}

func nativeGCCause(ctx context.Context, err error) string {
	switch {
	case errors.Is(err, ErrNativeDecisionTime):
		return "decision_clock_invalid"
	case errors.Is(err, ErrNativeCapacity), errors.Is(err, ErrQuota):
		return "capacity_gate"
	case errors.Is(err, ErrGate):
		return "collection_not_permitted"
	case errors.Is(err, nativelease.ErrBusy):
		return "native_readers_busy"
	case ctx.Err() != nil:
		return "context_unavailable"
	case errors.Is(err, access.ErrUnavailable):
		return "registry_unavailable"
	}
	return "input_integrity"
}

// nativeSweep is one collection over one marked cache folder.
type nativeSweep struct {
	policy NativeGCPolicy
	leases *nativelease.Store
	owned  NativeOwnership
	root   *os.Root
	stat   *syscall.Stat_t // of the cache folder
	view   NativeCollectionView

	stage    string // named by the log line of a failure
	eligible []NativeOwnedFile
	paths    []string
	retire   map[string]bool // the sets of the eligible files
	result   NativeGCResult
}

func (n *nativeSweep) close() {
	if n.root != nil {
		n.root.Close()
	}
}

func (n *nativeSweep) run(ctx context.Context, s Store, ownershipRaw []byte) error {
	if !s.Engineering || n.leases == nil || !n.policy.bound() {
		return ErrInput
	}
	var err error
	if n.owned, err = validateNativeOwnership(ownershipRaw, n.policy.OwnershipSHA256); err != nil {
		return err
	}
	if !n.leases.BoundDirectory(n.owned.LeaseDirectory) {
		return ErrInput
	}
	if err = n.openCache(); err != nil {
		return err
	}
	n.stage = "closed_inventory"
	if n.checkClosed(ctx) != nil {
		return ErrCompatibility
	}
	n.stage = "reference_fence"
	return s.withNativeCollection(ctx, n.policy.Rules, n.owned.Bindings, n.policy.OwnershipSHA256, n.policy.SHA256, n.policy.AsOf, n.collect)
}

// bound says whether the rules are those of the hash-pinned policy document.
func (p NativeGCPolicy) bound() bool {
	if !hashPattern.MatchString(p.SHA256) {
		return false
	}
	_, rules, err := DecodeRetentionPolicy(p.Document)
	return err == nil && digest.Hex(p.Document) == p.SHA256 && rules == p.Rules
}

// openCache opens the folder only if this user owns it alone and it carries the marker of a disposable cache.
func (n *nativeSweep) openCache() error {
	real, err := filepath.EvalSymlinks(n.owned.Directory)
	if err != nil || real != n.owned.Directory {
		return ErrInput
	}
	if n.root, err = os.OpenRoot(n.owned.Directory); err != nil {
		return ErrInput
	}
	info, err := n.root.Stat(".")
	stat, ok := infoSys(info)
	if err != nil || !ok || stat.Uid != uint32(os.Geteuid()) || !info.IsDir() || info.Mode().Perm() != 0700 {
		return ErrInput
	}
	n.stat = stat
	info, err = n.root.Lstat(NativeCacheMarkerName)
	stat, ok = infoSys(info)
	if err != nil || !ok || !info.Mode().IsRegular() || info.Size() != int64(len(NativeCacheMarker)) || stat.Nlink != 1 {
		return ErrInput
	}
	marker, err := n.root.ReadFile(NativeCacheMarkerName)
	if err != nil || string(marker) != NativeCacheMarker {
		return ErrInput
	}
	return nil
}

// checkClosed refuses a cache that holds anything the ownership inventory does not list.
func (n *nativeSweep) checkClosed(ctx context.Context) error {
	listed := map[string]bool{NativeCacheMarkerName: true}
	for _, file := range n.owned.Files {
		listed[file.Name] = true
	}
	visits := 0
	return fs.WalkDir(n.root.FS(), ".", func(name string, e fs.DirEntry, err error) error {
		if err != nil {
			return err
		}
		if ctx.Err() != nil {
			return ctx.Err()
		}
		visits++
		if visits > 4096 || strings.Count(name, "/") > 32 {
			return ErrQuota
		}
		info, err := e.Info()
		if err != nil {
			return ErrCompatibility
		}
		stat, ok := infoSys(info)
		if !ok || stat.Dev != n.stat.Dev || e.Type()&os.ModeSymlink != 0 || !e.IsDir() && !listed[name] {
			return ErrCompatibility
		}
		return nil
	})
}

// collect runs while the registry holds every publication and saved reference still.
func (n *nativeSweep) collect(ctx context.Context, view NativeCollectionView, commit func([]string) error) (err error) {
	n.view = view
	n.stage = "capacity"
	if n.result.EffectiveAvailableBytes, err = nativeAvailable(n.root, n.policy.Capacity, view.Retention.DatabaseTime); err != nil {
		return err
	}
	n.stage = "ownership_bindings"
	permanent, err := verifyNativeGraphOwnership(ctx, n.root, n.owned, view)
	if err != nil {
		return err
	}
	n.stage = "physical_integrity"
	if err = n.selectFiles(ctx, permanent); err != nil || len(n.eligible) == 0 {
		return err
	}
	n.stage = "reader_fences"
	if n.policy.DryRun {
		return n.leases.ProbeExclusive(ctx, n.paths, ctx.Err)
	}
	return n.leases.RetireMany(ctx, n.paths, func(action context.Context) error { return n.remove(action, commit) })
}

// selectFiles verifies the bytes of every owned file and sorts it into retained, eligible or already collected.
func (n *nativeSweep) selectFiles(ctx context.Context, permanent map[string]bool) error {
	outside, protected := n.view.outsideRollback(), n.view.protectedGraphs()
	for _, file := range n.owned.Files {
		collectable := n.view.Retention.MinimumPreviousSatisfied && !permanent[file.Name]
		alreadyRetired := true
		for _, id := range file.Sets {
			retired, ok := n.view.Retired[id]
			if protected[n.view.Bindings[id].GraphRelease] || !outside[id] && retired.SetSHA256 == "" {
				collectable = false
			}
			if !ok {
				alreadyRetired = false
			} else if retired.OwnershipSHA256 != n.policy.OwnershipSHA256 || retired.PolicySHA256 != n.policy.SHA256 {
				return ErrCompatibility
			}
		}
		if err := n.sortFile(ctx, file, collectable, alreadyRetired); err != nil {
			return err
		}
	}
	return nil
}

func (n *nativeSweep) sortFile(ctx context.Context, file NativeOwnedFile, collectable, alreadyRetired bool) error {
	path := filepath.Join(n.owned.Directory, file.Name)
	err := nativeFileValid(ctx, n.root, file)
	if errors.Is(err, os.ErrNotExist) && alreadyRetired {
		if err = n.leases.CheckFenced(ctx, path); err != nil {
			return err
		}
		n.result.PreviouslyCollected = append(n.result.PreviouslyCollected, file.Name)
		return nil
	}
	if err != nil {
		return ErrCompatibility
	}
	if !collectable {
		n.result.Retained = append(n.result.Retained, file.Name)
		return nil
	}
	n.eligible = append(n.eligible, file)
	n.paths = append(n.paths, path)
	n.result.Eligible = append(n.result.Eligible, file.Name)
	for _, id := range file.Sets {
		n.retire[id] = true
	}
	return nil
}

// remove retires the sets in the registry first and deletes bytes only after that has committed.
func (n *nativeSweep) remove(ctx context.Context, commit func([]string) error) error {
	n.stage = "durable_retirement"
	targets := slices.Sorted(maps.Keys(n.retire))
	if err := commit(targets); err != nil {
		return err
	}
	n.result.RetiredSets = targets
	n.stage = "physical_remove"
	for _, file := range n.eligible {
		if ctx.Err() != nil {
			return ctx.Err()
		}
		if err := nativeFileValid(ctx, n.root, file); err != nil {
			return err
		}
		if err := n.root.Remove(file.Name); err != nil {
			return err
		}
		n.result.Deleted = append(n.result.Deleted, file.Name)
		n.result.DeletedBytes += file.Bytes
	}
	directory, err := n.root.Open(".")
	if err != nil {
		return err
	}
	defer directory.Close()
	return directory.Sync()
}

func infoSys(info os.FileInfo) (*syscall.Stat_t, bool) {
	if info == nil {
		return nil, false
	}
	stat, ok := info.Sys().(*syscall.Stat_t)
	return stat, ok
}
