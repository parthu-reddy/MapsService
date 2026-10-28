package releasestartup

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"fmt"
	"io"
	"math"
	"os"
	"path/filepath"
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
func InspectNativeFiles(parent context.Context, c Config, limits InventoryLimits) (out NativeInventory, err error) {
	started := time.Now()
	ctx, cancel := context.WithTimeout(parent, 6*time.Second)
	defer cancel()
	var entropy [16]byte
	if _, err = rand.Read(entropy[:]); err != nil {
		return out, ErrConfiguration
	}
	stage := "configuration"
	defer func() {
		if err == nil {
			return
		}
		cause := "input_integrity"
		if errors.Is(err, ErrInventoryCapacity) {
			cause = "capacity_gate"
		}
		if ctx.Err() != nil {
			cause = "context_unavailable"
		}
		log.Error("native_inventory_failed", "operation", "release_native_inventory", "stage", stage, "run_id", hex.EncodeToString(entropy[:]), "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
	}()
	if c.validate() != nil || c.Mode != "engineering" || limits.MaxFiles < 1 || limits.MaxFiles > 4096 || limits.MaxBytes < 1 || limits.MaxBytes > 256<<20 || limits.ReserveBytes < 1<<20 || limits.ReserveBytes > MaxNativeReserveBytes {
		return out, ErrConfiguration
	}
	out = NativeInventory{Scope: "configured_files_all_protected_not_deletion_eligibility", Files: []NativeFile{}, Storage: []NativeStorage{}, UnverifiedReferences: []string{"unconfigured_files_and_exclusive_ownership", "external_engine_storage", "saved_and_user_references", "sessions_and_inflight_work", "atomic_runtime_drain_and_file_retirement", "effective_host_and_container_storage_limits"}}
	type target struct {
		directory  bool
		references []FileReference
	}
	targets := map[string]*target{}
	secrets := map[string]bool{}
	bundles := map[string]Config{"primary_configuration": c}
	for hash, previous := range c.Retained {
		bundles[hash] = previous
	}
	for bundle, v := range bundles {
		secrets[v.DatabaseFile], secrets[v.CursorKeyFile] = true, true
		if v.Controls != nil {
			secrets[v.Controls.DatabaseFile] = true
		}
		paths := map[string]string{"web": v.WebDirectory, "descriptors": v.DescriptorsDirectory, "graph": v.GraphDirectory, "map": v.MapDirectory, "assets": v.AssetsDirectory, "search": v.SearchDirectory, "profile_corpus": v.ProfileCorpusFile}
		if v.Controls != nil {
			paths["control_catalogue"], paths["control_legality"] = v.Controls.CatalogueFile, v.Controls.LegalityFile
		}
		for role, name := range paths {
			directory := role != "profile_corpus" && role != "control_catalogue" && role != "control_legality"
			if directory && name == string(os.PathSeparator) {
				return out, ErrConfiguration
			}
			x := targets[name]
			if x == nil {
				x = &target{directory: directory}
				targets[name] = x
			}
			if x.directory != directory {
				return out, ErrConfiguration
			}
			x.references = append(x.references, FileReference{bundle, role})
		}
	}
	// Refuse secret overlap before opening any configured input. Checking lexical
	// and resolved names prevents secret contents from entering even a hash.
	for secret := range secrets {
		resolved, e := filepath.EvalSymlinks(secret)
		if e != nil && !errors.Is(e, os.ErrNotExist) {
			return out, ErrConfiguration
		}
		for name, target := range targets {
			for _, private := range []string{secret, resolved} {
				if private != "" && (private == name || target.directory && strings.HasPrefix(private, name+string(os.PathSeparator))) {
					return out, ErrConfiguration
				}
			}
		}
	}
	names := make([]string, 0, len(targets))
	for name := range targets {
		names = append(names, name)
	}
	sort.Strings(names)
	files := map[string]*NativeFile{}
	identities := map[string]os.FileInfo{}
	storage := map[string]NativeStorage{}
	stage = "files"
	entries := 0
	for _, name := range names {
		target := targets[name]
		resolved, e := filepath.EvalSymlinks(name)
		if e != nil || resolved != name || filepath.Clean(name) != name {
			return out, ErrConfiguration
		}
		rootName, leaf := name, "."
		if !target.directory {
			rootName, leaf = filepath.Dir(name), filepath.Base(name)
		}
		root, e := os.OpenRoot(rootName)
		if e != nil {
			return out, ErrConfiguration
		}
		e = func() error {
			defer root.Close()
			if !target.directory {
				info, e := root.Lstat(leaf)
				if e != nil || !info.Mode().IsRegular() {
					return ErrConfiguration
				}
			}
			rootInfo, e := root.Stat(".")
			if e != nil {
				return ErrConfiguration
			}
			rootStat, ok := rootInfo.Sys().(*syscall.Stat_t)
			if !ok {
				return ErrConfiguration
			}
			rootDevice := rootStat.Dev
			e = walkInventory(ctx, root, leaf, 0, &entries, limits.MaxFiles*16, func(relative string) error {
				if e := ctx.Err(); e != nil {
					return e
				}
				info, e := root.Lstat(relative)
				if e != nil {
					return ErrConfiguration
				}
				stat, ok := info.Sys().(*syscall.Stat_t)
				if !ok || stat.Dev != rootDevice {
					return ErrConfiguration
				}
				if info.IsDir() {
					return nil
				}
				if !ok || !info.Mode().IsRegular() || stat.Nlink != 1 || info.Size() < 0 {
					return ErrConfiguration
				}
				path := filepath.Join(rootName, relative)
				if prior := files[path]; prior != nil {
					first := identities[path]
					if !os.SameFile(first, info) || first.Size() != info.Size() || first.Mode() != info.Mode() || !first.ModTime().Equal(info.ModTime()) {
						return ErrConfiguration
					}
					prior.References = append(prior.References, target.references...)
					return nil
				}
				if len(files) >= limits.MaxFiles || info.Size() > limits.MaxBytes-out.Bytes {
					return ErrInventoryCapacity
				}
				f, e := root.Open(relative)
				if e != nil {
					return ErrConfiguration
				}
				defer f.Close()
				opened, e := f.Stat()
				if e != nil || !os.SameFile(info, opened) {
					return ErrConfiguration
				}
				h := sha256.New()
				buffer := make([]byte, 64<<10)
				var size int64
				for {
					if e := ctx.Err(); e != nil {
						return e
					}
					n, readErr := f.Read(buffer)
					size += int64(n)
					if size > info.Size() {
						return ErrConfiguration
					}
					_, _ = h.Write(buffer[:n])
					if readErr == io.EOF {
						break
					}
					if readErr != nil {
						return ErrConfiguration
					}
				}
				after, e := root.Lstat(relative)
				if e != nil || !os.SameFile(info, after) || after.Size() != size || size != info.Size() || after.Mode() != info.Mode() || !after.ModTime().Equal(info.ModTime()) {
					return ErrConfiguration
				}
				files[path] = &NativeFile{path, hex.EncodeToString(h.Sum(nil)), size, append([]FileReference{}, target.references...)}
				identities[path] = info
				out.Bytes += size
				return nil
			})
			if e != nil {
				return e
			}
			// Inspect each configured filesystem after the bounded tree read,
			// including empty roots. Shared files do not multiply storage bytes.
			dir, e := root.Open(".")
			if e != nil {
				return ErrConfiguration
			}
			defer dir.Close()
			info, e := dir.Stat()
			if e != nil {
				return ErrConfiguration
			}
			stat, ok := info.Sys().(*syscall.Stat_t)
			var disk syscall.Statfs_t
			if !ok || syscall.Fstatfs(int(dir.Fd()), &disk) != nil || disk.Bsize <= 0 || uint64(disk.Bavail) > math.MaxUint64/uint64(disk.Bsize) {
				return ErrConfiguration
			}
			device := fmt.Sprint(stat.Dev)
			available := uint64(disk.Bavail) * uint64(disk.Bsize)
			if prior, ok := storage[device]; ok && prior.AvailableBytes < available {
				available = prior.AvailableBytes
			}
			storage[device] = NativeStorage{device, available, limits.ReserveBytes, available >= limits.ReserveBytes, "filesystem_report_not_host_or_quota_admission"}
			currentRoot, e := os.Lstat(rootName)
			if e != nil || !currentRoot.IsDir() || !os.SameFile(rootInfo, currentRoot) {
				return ErrConfiguration
			}
			return nil
		}()
		if e != nil {
			return out, e
		}
	}
	stage = "storage"
	for _, file := range files {
		sort.Slice(file.References, func(i, j int) bool {
			a, b := file.References[i], file.References[j]
			if a.Bundle == b.Bundle {
				return a.Role < b.Role
			}
			return a.Bundle < b.Bundle
		})
		out.Files = append(out.Files, *file)
	}
	sort.Slice(out.Files, func(i, j int) bool { return out.Files[i].Path < out.Files[j].Path })
	for _, disk := range storage {
		out.Storage = append(out.Storage, disk)
	}
	sort.Slice(out.Storage, func(i, j int) bool { return out.Storage[i].Device < out.Storage[j].Device })
	for _, disk := range out.Storage {
		if !disk.ReserveSatisfied {
			return out, ErrInventoryCapacity
		}
	}
	if ctx.Err() != nil {
		return out, ctx.Err()
	}
	return out, nil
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
