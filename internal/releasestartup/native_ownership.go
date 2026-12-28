package releasestartup

import (
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"sort"
	"strings"

	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/routinggraph"
)

// BuildNativeOwnership binds the actual complete configured physical paths to
// their explicit v2 release identities. Only generated graph/runtime copies in
// a separately marked cache are eligible; other providers, source uploads,
// descriptors, executable and private inputs must stay outside it. This does
// not mark/create directories or authorize collection. Persist the exact catalog
// bytes/pin outside the cache for explicit crash recovery before invoking GC.
func BuildNativeOwnership(ctx context.Context, c Config, directory string) ([]byte, string, error) {
	if c.validate() != nil || c.ManagedGraph == nil || c.ManagedGraph.Version != 2 || !filepath.IsAbs(directory) || filepath.Clean(directory) != directory {
		return nil, "", ErrConfiguration
	}
	resolved, err := filepath.EvalSymlinks(directory)
	if err != nil || resolved != directory {
		return nil, "", ErrConfiguration
	}
	root, err := os.OpenRoot(directory)
	if err != nil {
		return nil, "", ErrConfiguration
	}
	defer root.Close()
	marker, err := root.ReadFile(releases.NativeCacheMarkerName)
	if err != nil || string(marker) != releases.NativeCacheMarker {
		return nil, "", ErrConfiguration
	}
	bundles := map[string]Config{c.ManagedGraph.ReleaseSetSHA256: c}
	for hash, previous := range c.Retained {
		bundles[hash] = previous
	}
	ownership := releases.NativeOwnership{Version: 1, Directory: directory, LeaseDirectory: c.ManagedGraph.LeaseDirectory, GraphDirectories: map[string]string{}, RuntimeFiles: []string{}, Bindings: []releases.NativeBinding{}, Files: []releases.NativeOwnedFile{}}
	hashes := []string{}
	for hash := range bundles {
		hashes = append(hashes, hash)
	}
	sort.Strings(hashes)
	for _, hash := range hashes {
		v := bundles[hash]
		if v.ManagedGraph == nil || v.ManagedGraph.Version != 2 || v.ManagedGraph.ReleaseSetSHA256 != hash {
			return nil, "", ErrConfiguration
		}
		for _, private := range []string{v.DatabaseFile, v.CursorKeyFile, v.ManagedGraph.Executable, v.ManagedGraph.LeaseDirectory} {
			if overlaps(directory, private) {
				return nil, "", ErrConfiguration
			}
		}
		if v.Controls != nil {
			for _, private := range []string{v.Controls.DatabaseFile, v.Controls.CatalogueFile, v.Controls.LegalityFile} {
				if overlaps(directory, private) {
					return nil, "", ErrConfiguration
				}
			}
		}
		graphRoot, e := os.OpenRoot(v.GraphDirectory)
		if e != nil {
			return nil, "", ErrConfiguration
		}
		graph, e := routinggraph.Verify(ctx, graphRoot)
		graphRoot.Close()
		if e != nil || graph.Release != v.ManagedGraph.GraphRelease {
			return nil, "", ErrConfiguration
		}
		if !strings.HasPrefix(v.GraphDirectory, directory+string(os.PathSeparator)) {
			return nil, "", ErrConfiguration
		}
		graphRelative, e := filepath.Rel(directory, v.GraphDirectory)
		if e != nil {
			return nil, "", ErrConfiguration
		}
		ownership.GraphDirectories[hash] = filepath.ToSlash(graphRelative)
		runtime, e := ReadFile(v.ManagedGraph.RuntimeFile, routinggraph.MetadataLimit)
		recipeRoot, e2 := os.OpenRoot(v.GraphDirectory)
		if e2 != nil {
			return nil, "", ErrConfiguration
		}
		sealed, e2 := routinggraph.Read(recipeRoot, "valhalla.json", routinggraph.MetadataLimit)
		recipeRoot.Close()
		if e != nil || e2 != nil || digest.Hex(runtime) != v.ManagedGraph.RuntimeSHA256 || managedRuntime(v, sealed, runtime) != nil {
			return nil, "", ErrConfiguration
		}
		ownership.Bindings = append(ownership.Bindings, releases.NativeBinding{SetSHA256: hash, GraphRelease: graph.Release, ProfileRelease: "sha256:" + graph.ProfileSHA})
	}
	inventory, err := InspectNativeFiles(ctx, c, InventoryLimits{MaxFiles: 4096, MaxBytes: 128 << 20, ReserveBytes: 1 << 20})
	if err != nil {
		return nil, "", err
	}
	for _, file := range inventory.Files {
		if !strings.HasPrefix(file.Path, directory+string(os.PathSeparator)) {
			continue
		}
		name, e := filepath.Rel(directory, file.Path)
		if e != nil {
			return nil, "", ErrConfiguration
		}
		owners := map[string]bool{}
		for _, ref := range file.References {
			if ref.Role != "graph" && ref.Role != "managed_graph_runtime" {
				return nil, "", ErrConfiguration
			}
			id := ref.Bundle
			if id == "primary_configuration" {
				id = c.ManagedGraph.ReleaseSetSHA256
			}
			if _, ok := bundles[id]; !ok {
				return nil, "", ErrConfiguration
			}
			owners[id] = true
		}
		for _, ref := range file.References {
			if ref.Role == "managed_graph_runtime" {
				ownership.RuntimeFiles = append(ownership.RuntimeFiles, filepath.ToSlash(name))
				break
			}
		}
		ids := []string{}
		for id := range owners {
			ids = append(ids, id)
		}
		sort.Strings(ids)
		ownership.Files = append(ownership.Files, releases.NativeOwnedFile{Name: filepath.ToSlash(name), SHA256: file.SHA256, Bytes: file.Bytes, Sets: ids})
	}
	if len(ownership.Files) < 1 || len(ownership.Files) > releases.MaxNativeGCFiles {
		return nil, "", ErrConfiguration
	}
	raw, err := json.Marshal(ownership)
	if err != nil {
		return nil, "", ErrConfiguration
	}
	return raw, digest.Hex(raw), nil
}
