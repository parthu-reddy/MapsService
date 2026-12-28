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
	"math"
	"os"
	"path/filepath"
	"sort"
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
func (s Store) CollectNative(parent context.Context, ownershipRaw []byte, policy NativeGCPolicy, leases *nativelease.Store, logger *slog.Logger) (result NativeGCResult, err error) {
	bounded, cancel := context.WithTimeout(parent, 30*time.Second)
	defer cancel()
	parent = bounded
	result = NativeGCResult{Retained: []string{}, Eligible: []string{}, Deleted: []string{}, PreviouslyCollected: []string{}, RetiredSets: []string{}, DryRun: policy.DryRun}
	started := time.Now()
	stage := "policy"
	var entropy [16]byte
	_, _ = rand.Read(entropy[:])
	if logger == nil {
		logger = slog.Default()
	}
	defer func() {
		if err != nil {
			cause := "input_integrity"
			if errors.Is(err, ErrNativeDecisionTime) {
				cause = "decision_clock_invalid"
			} else if errors.Is(err, ErrNativeCapacity) || errors.Is(err, ErrQuota) {
				cause = "capacity_gate"
			} else if errors.Is(err, ErrGate) {
				cause = "collection_not_permitted"
			} else if errors.Is(err, nativelease.ErrBusy) {
				cause = "native_readers_busy"
			} else if parent.Err() != nil {
				cause = "context_unavailable"
			} else if errors.Is(err, access.ErrUnavailable) {
				cause = "registry_unavailable"
			}
			logger.Error("native_collection_failed", "operation", "native_collection", "stage", stage, "run_id", hex.EncodeToString(entropy[:]), "duration_seconds", time.Since(started).Seconds(), "error_kind", cause, "deleted_files", len(result.Deleted))
		}
	}()
	if !s.Engineering || leases == nil || !hashPattern.MatchString(policy.SHA256) {
		return result, ErrInput
	}
	_, selectedRules, policyErr := DecodeRetentionPolicy(policy.Document)
	if policyErr != nil || digest.Hex(policy.Document) != policy.SHA256 || selectedRules != policy.Rules {
		return result, ErrInput
	}
	c, err := validateNativeOwnership(ownershipRaw, policy.OwnershipSHA256)
	if err != nil {
		return result, err
	}
	if !leases.BoundDirectory(c.LeaseDirectory) {
		return result, ErrInput
	}
	real, err := filepath.EvalSymlinks(c.Directory)
	if err != nil || real != c.Directory {
		return result, ErrInput
	}
	root, err := os.OpenRoot(c.Directory)
	if err != nil {
		return result, ErrInput
	}
	defer root.Close()
	info, err := root.Stat(".")
	rootStat, ok := infoSys(info)
	if err != nil || !ok || rootStat.Uid != uint32(os.Geteuid()) || !info.IsDir() || info.Mode().Perm() != 0700 {
		return result, ErrInput
	}
	markerInfo, err := root.Lstat(NativeCacheMarkerName)
	markerStat, markerOK := infoSys(markerInfo)
	if err != nil || !markerOK || !markerInfo.Mode().IsRegular() || markerInfo.Size() != int64(len(NativeCacheMarker)) || markerStat.Nlink != 1 {
		return result, ErrInput
	}
	marker, err := root.ReadFile(NativeCacheMarkerName)
	if err != nil || string(marker) != NativeCacheMarker {
		return result, ErrInput
	}
	listed := map[string]NativeOwnedFile{}
	for _, file := range c.Files {
		listed[file.Name] = file
	}
	stage = "closed_inventory"
	visits := 0
	err = fs.WalkDir(root.FS(), ".", func(name string, e fs.DirEntry, err error) error {
		if err != nil {
			return err
		}
		if parent.Err() != nil {
			return parent.Err()
		}
		visits++
		if visits > 4096 || strings.Count(name, "/") > 32 {
			return ErrQuota
		}
		entryInfo, statErr := e.Info()
		if statErr != nil {
			return ErrCompatibility
		}
		entryStat, ok := infoSys(entryInfo)
		if !ok || entryStat.Dev != rootStat.Dev {
			return ErrCompatibility
		}
		if e.Type()&os.ModeSymlink != 0 {
			return ErrInput
		}
		if e.IsDir() {
			return nil
		}
		if name == NativeCacheMarkerName {
			return nil
		}
		if _, ok := listed[name]; !ok {
			return ErrCompatibility
		}
		return nil
	})
	if err != nil {
		return result, ErrCompatibility
	}
	stage = "reference_fence"
	err = s.withNativeCollection(parent, policy.Rules, c.Bindings, policy.OwnershipSHA256, policy.SHA256, policy.AsOf, func(ctx context.Context, view NativeCollectionView, commit func([]string) error) error {
		stage = "capacity"
		result.EffectiveAvailableBytes, err = nativeAvailable(root, policy.Capacity, view.Retention.DatabaseTime)
		if err != nil {
			return err
		}
		stage = "ownership_bindings"
		permanent, e := verifyNativeGraphOwnership(ctx, root, c, view)
		if e != nil {
			return e
		}
		outside := map[string]bool{}
		for _, id := range view.Retention.OutsideRollbackPolicy {
			outside[id] = true
		}
		protectedGraphs := map[string]bool{}
		for _, p := range view.Retention.Protected {
			protectedGraphs[view.Bindings[p.SHA256].GraphRelease] = true
		}
		for _, ref := range view.Retention.SavedNativeReferences.Graphs {
			protectedGraphs[ref.GraphRelease] = true
		}
		eligible := []NativeOwnedFile{}
		paths := []string{}
		retire := map[string]bool{}
		stage = "physical_integrity"
		for _, file := range c.Files {
			canCollect := view.Retention.MinimumPreviousSatisfied && !permanent[file.Name]
			alreadyRetired := true
			for _, id := range file.Sets {
				b := view.Bindings[id]
				if protectedGraphs[b.GraphRelease] || (!outside[id] && view.Retired[id].SetSHA256 == "") {
					canCollect = false
				}
				if r, ok := view.Retired[id]; !ok {
					alreadyRetired = false
				} else if r.OwnershipSHA256 != policy.OwnershipSHA256 || r.PolicySHA256 != policy.SHA256 {
					return ErrCompatibility
				}
			}
			e := nativeFileValid(ctx, root, file)
			if errors.Is(e, os.ErrNotExist) && alreadyRetired {
				if e = leases.CheckFenced(ctx, filepath.Join(c.Directory, file.Name)); e != nil {
					return e
				}
				result.PreviouslyCollected = append(result.PreviouslyCollected, file.Name)
				continue
			}
			if e != nil {
				return ErrCompatibility
			}
			if !canCollect {
				result.Retained = append(result.Retained, file.Name)
				continue
			}
			eligible = append(eligible, file)
			paths = append(paths, filepath.Join(c.Directory, file.Name))
			result.Eligible = append(result.Eligible, file.Name)
			for _, id := range file.Sets {
				retire[id] = true
			}
		}
		if len(eligible) == 0 {
			return nil
		}
		targets := []string{}
		for id := range retire {
			targets = append(targets, id)
		}
		sort.Strings(targets)
		stage = "reader_fences"
		if policy.DryRun {
			return leases.ProbeExclusive(ctx, paths, func() error { return ctx.Err() })
		}
		return leases.RetireMany(ctx, paths, func(action context.Context) error {
			stage = "durable_retirement"
			if err := commit(targets); err != nil {
				return err
			}
			result.RetiredSets = targets
			stage = "physical_remove"
			for _, file := range eligible {
				if action.Err() != nil {
					return action.Err()
				}
				if e := nativeFileValid(action, root, file); e != nil {
					return e
				}
				if e := root.Remove(file.Name); e != nil {
					return e
				}
				result.Deleted = append(result.Deleted, file.Name)
				result.DeletedBytes += file.Bytes
			}
			directory, e := root.Open(".")
			if e != nil {
				return e
			}
			defer directory.Close()
			return directory.Sync()
		})
	})
	return result, err
}

func infoSys(info os.FileInfo) (*syscall.Stat_t, bool) {
	if info == nil {
		return nil, false
	}
	stat, ok := info.Sys().(*syscall.Stat_t)
	return stat, ok
}
