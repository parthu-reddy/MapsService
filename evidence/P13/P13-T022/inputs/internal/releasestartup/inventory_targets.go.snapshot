package releasestartup

import (
	"errors"
	"os"
	"path/filepath"
	"strings"
)

type inventoryTarget struct {
	directory  bool
	references []FileReference
}

// ValidateNativePrivateFiles checks configured public roots against the actual
// operator's private files before any native file is opened or hashed. The
// inventory repeats this check inside its bounded registry callback.
func ValidateNativePrivateFiles(c Config, private []string) error {
	_, err := inventoryTargets(c, private)
	return err
}

func inventoryTargets(c Config, private []string) (map[string]*inventoryTarget, error) {
	if c.validate() != nil || c.Mode != "engineering" && c.Mode != "regional_development" || len(private) > 32 {
		return nil, ErrConfiguration
	}
	targets := map[string]*inventoryTarget{}
	secrets := map[string]bool{}
	for _, name := range private {
		if !filepath.IsAbs(name) || filepath.Clean(name) != name {
			return nil, ErrConfiguration
		}
		secrets[name] = true
	}
	add := func(bundle, role, name string, directory bool) error {
		if !filepath.IsAbs(name) || filepath.Clean(name) != name || directory && name == string(os.PathSeparator) {
			return ErrConfiguration
		}
		t := targets[name]
		if t == nil {
			t = &inventoryTarget{directory: directory}
			targets[name] = t
		}
		if t.directory != directory {
			return ErrConfiguration
		}
		t.references = append(t.references, FileReference{bundle, role})
		return nil
	}
	bundles := map[string]Config{"primary_configuration": c}
	for hash, previous := range c.Retained {
		bundles[hash] = previous
	}
	for bundle, v := range bundles {
		for _, name := range []string{v.DatabaseFile, v.CursorKeyFile} {
			if name != "" {
				secrets[name] = true
			}
		}
		if err := add(bundle, "web", v.WebDirectory, true); err != nil {
			return nil, err
		}
		directories, files := map[string]string{}, map[string]string{}
		if v.Mode == "engineering" {
			directories = map[string]string{"descriptors": v.DescriptorsDirectory, "graph": v.GraphDirectory, "map": v.MapDirectory, "assets": v.AssetsDirectory, "search": v.SearchDirectory}
			files["profile_corpus"] = v.ProfileCorpusFile
			if v.ManagedGraph != nil {
				files["managed_graph_executable"] = v.ManagedGraph.Executable
				if v.ManagedGraph.Version == 2 {
					files["managed_graph_runtime"] = v.ManagedGraph.RuntimeFile
				}
				secrets[v.ManagedGraph.LeaseDirectory] = true
			}
			if v.Controls != nil {
				secrets[v.Controls.DatabaseFile] = true
				files["control_catalogue"], files["control_legality"] = v.Controls.CatalogueFile, v.Controls.LegalityFile
			}
		} else {
			r := v.Regional
			directories["regional_bundle"] = r.Directory
			if r.Places != nil {
				directories["places"] = r.Places.Directory
			}
			if r.PostalDirectory != nil {
				files["postal_directory"] = r.PostalDirectory.Path
			}
			if r.PostalGeometry != nil {
				files["postal_geometry_source"], files["postal_geometry_index"] = r.PostalGeometry.Source, r.PostalGeometry.Index
			}
			if r.CountryRouting != nil {
				g := r.CountryRouting
				directories["country_graph"] = g.Directory
				files["country_graph_serving"], files["country_graph_access"] = g.ServingFile, g.AccessFile
				files["country_graph_corpus"], files["country_graph_qa"] = g.CorpusFile, g.QAFile
			}
			if r.CountrySearch != nil {
				directories["country_search"] = r.CountrySearch.Directory
				files["country_search_qa"] = r.CountrySearch.QAFile
			}
			if v.Country != nil {
				directories["country_map"], directories["country_assets"] = v.Country.Directory, v.Country.AssetsDirectory
				files["country_map_qa"] = v.Country.QAFile
			}
		}
		for role, name := range directories {
			if err := add(bundle, role, name, true); err != nil {
				return nil, err
			}
		}
		for role, name := range files {
			if err := add(bundle, role, name, false); err != nil {
				return nil, err
			}
		}
	}
	for secret := range secrets {
		resolved, err := filepath.EvalSymlinks(secret)
		if err != nil && !errors.Is(err, os.ErrNotExist) {
			return nil, ErrConfiguration
		}
		for name, target := range targets {
			for _, private := range []string{secret, resolved} {
				if private != "" && (private == name || target.directory && strings.HasPrefix(private, name+string(os.PathSeparator))) {
					return nil, ErrConfiguration
				}
			}
		}
	}
	return targets, nil
}
