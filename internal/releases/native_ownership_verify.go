package releases

import (
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"sort"
	"strings"

	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/routinggraph"
)

// Verify actual sealed graph identities and their entire file closure, not only
// a trusted assertion that an arbitrary path belongs to an expired release.
// Non-graph/non-runtime objects are permanent even when catalogued: an explicit
// native cache cannot silently become a collector for uploads or user records.
func verifyNativeGraphOwnership(ctx context.Context, root *os.Root, c NativeOwnership, view NativeCollectionView) (map[string]bool, error) {
	files := map[string]NativeOwnedFile{}
	for _, file := range c.Files {
		files[file.Name] = file
	}
	graphFiles := map[string]bool{}
	for _, binding := range c.Bindings {
		relative := c.GraphDirectories[binding.SetSHA256]
		if view.Retired[binding.SetSHA256].SetSHA256 != "" {
			for name := range files {
				if strings.HasPrefix(name, relative+"/") {
					graphFiles[name] = true
				}
			}
			continue
		}
		graphRoot, err := os.OpenRoot(filepath.Join(c.Directory, filepath.FromSlash(relative)))
		if err != nil {
			return nil, ErrCompatibility
		}
		graph, err := routinggraph.Verify(ctx, graphRoot)
		graphRoot.Close()
		if err != nil || graph.Release != binding.GraphRelease || "sha256:"+graph.ProfileSHA != binding.ProfileRelease {
			return nil, ErrCompatibility
		}
		manifest, err := root.ReadFile(relative + "/manifest.json")
		if err != nil {
			return nil, ErrCompatibility
		}
		expected := map[string]string{"manifest.json": digest.Hex(manifest)}
		for name, h := range graph.Files {
			expected[name] = h
		}
		for name, want := range expected {
			physical := relative + "/" + name
			file, ok := files[physical]
			if !ok || file.SHA256 != want {
				return nil, ErrCompatibility
			}
			graphFiles[physical] = true
		}
	}
	permanent := map[string]bool{}
	runtime := map[string]bool{}
	for _, name := range c.RuntimeFiles {
		if runtime[name] {
			return nil, ErrInput
		}
		runtime[name] = true
	}
	for _, file := range c.Files {
		expectedOwners := []string{}
		for id, dir := range c.GraphDirectories {
			if strings.HasPrefix(file.Name, dir+"/") {
				expectedOwners = append(expectedOwners, id)
			}
		}
		if len(expectedOwners) > 0 {
			if !graphFiles[file.Name] {
				return nil, ErrCompatibility
			}
		} else if runtime[file.Name] {
			allRetired := true
			for _, id := range file.Sets {
				if view.Retired[id].SetSHA256 == "" {
					allRetired = false
				}
			}
			if allRetired {
				continue
			}
			raw, err := routinggraph.Read(root, file.Name, routinggraph.MetadataLimit)
			if err != nil || len(raw) > routinggraph.MetadataLimit {
				return nil, ErrCompatibility
			}
			var configuration struct {
				Mjolnir struct {
					Directory string `json:"tile_dir"`
				} `json:"mjolnir"`
			}
			if json.Unmarshal(raw, &configuration) != nil {
				return nil, ErrCompatibility
			}
			for id, dir := range c.GraphDirectories {
				if configuration.Mjolnir.Directory == filepath.Join(c.Directory, filepath.FromSlash(dir), "tiles") {
					expectedOwners = append(expectedOwners, id)
				}
			}
			if len(expectedOwners) == 0 {
				return nil, ErrCompatibility
			}
		} else {
			permanent[file.Name] = true
			continue
		}
		actual := append([]string(nil), file.Sets...)
		sort.Strings(actual)
		sort.Strings(expectedOwners)
		if runtime[file.Name] {
			possible := map[string]bool{}
			for _, id := range expectedOwners {
				possible[id] = true
			}
			for _, id := range actual {
				if !possible[id] {
					return nil, ErrCompatibility
				}
			}
			continue
		}
		if len(actual) != len(expectedOwners) {
			return nil, ErrCompatibility
		}
		for i := range actual {
			if actual[i] != expectedOwners[i] {
				return nil, ErrCompatibility
			}
		}
	}
	return permanent, nil
}
