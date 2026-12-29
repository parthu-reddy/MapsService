package enginejobs

import (
	"io"
	"os"
	"path/filepath"
)

// engine is what differs between the native builders. A new builder is one entry here and its policy.
type engine struct {
	open      func(*job) error               // checks the arguments and opens what the build reads
	resources func(*job) error               // verifies the files of the engine, before and after the build
	build     func(j *job, dir string) error // runs the native programs in the folder of one attempt
}

func engineOf(p Policy) engine {
	switch p.Version {
	case TileVersion:
		return engine{openTiles, func(j *job) error { return tileResources(j.ctx, j.c.EngineRoot, j.p) }, func(j *job, dir string) error {
			return buildTiles(j.ctx, j.root, j.p, dir, j.input.Name(), j.c.EngineRoot, j.paths["java"], j.guard, j.executing)
		}}
	case SearchVersion:
		return engine{openSearch, func(j *job) error { return searchResources(j.ctx, j.c.EngineRoot, j.p) }, func(j *job, dir string) error {
			return buildSearch(j.ctx, j.root, j.p, dir, j.input.Name(), j.c.EngineRoot, j.paths["bash"], j.guard, j.executing, j.notify, j.state.Key, j.in.SourceSHA)
		}}
	}
	return engine{openGraph, func(*job) error { return nil }, buildGraph}
}

func (j *job) executing() { j.notify("native_execution") }

func openGraph(j *job) error {
	if j.c.EngineRoot != "" || j.c.RuntimeRoot != "" {
		return fault("INVALID_ENGINE_ARGUMENT")
	}
	return nil
}

func buildGraph(j *job, dir string) error {
	if e := config(j.ctx, j.root, j.p, dir, j.paths, j.guard); e != nil {
		return e
	}
	j.notify("native_build")
	return native(j.ctx, j.root, j.p, dir, j.paths["valhalla_build_tiles"], []string{"-c", filepath.Join(dir, "valhalla.json"), "-j", "1", filepath.Join(j.input.Name(), "source.osm.pbf")}, io.Discard, j.guard, j.executing)
}

func openTiles(j *job) (e error) {
	if j.c.EngineRoot == "" {
		return fault("INVALID_ENGINE_ARGUMENT")
	}
	j.c.EngineRoot, e = filepath.Abs(j.c.EngineRoot)
	if e != nil || !disjoint(j.c.EngineRoot, j.c.Output) {
		return fault("INVALID_ENGINE_ARGUMENT")
	}
	if e = j.engine.resources(j); e != nil {
		return e
	}
	// The reviewed profile still supports synthetic engineering only.
	return syntheticTileSource(j.input)
}

func openSearch(j *job) (e error) {
	if j.c.EngineRoot == "" || j.c.RuntimeRoot == "" {
		return fault("INVALID_ENGINE_ARGUMENT")
	}
	j.c.EngineRoot, _ = filepath.Abs(j.c.EngineRoot)
	j.c.RuntimeRoot, _ = filepath.Abs(j.c.RuntimeRoot)
	for _, pair := range [][2]string{{j.c.EngineRoot, j.c.Output}, {j.c.EngineRoot, j.c.Prepared}, {j.c.RuntimeRoot, j.c.Output}, {j.c.RuntimeRoot, j.c.Prepared}, {j.c.RuntimeRoot, j.c.EngineRoot}} {
		if !disjoint(pair[0], pair[1]) {
			return fault("INVALID_ENGINE_ARGUMENT")
		}
	}
	if e = j.engine.resources(j); e != nil {
		return e
	}
	if e = syntheticTileSource(j.input); e != nil {
		return e
	}
	if j.p.runtime, e = os.OpenRoot(j.c.RuntimeRoot); e != nil {
		return e
	}
	j.onClose(j.p.runtime.Close)
	if j.p.runtimeGuard, e = lock(j.p.runtime, "workspace.lock"); e != nil {
		return e
	}
	j.onClose(j.p.runtimeGuard.Close)
	return nil
}
