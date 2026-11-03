package jobs

import (
	"io/fs"
	"os"
)

// Summaries reads the existing durable job checkpoints without rerunning work.
// It is bounded by the workspace job quota and never scans source/serving trees.
func Summaries(workspace, owner string) ([]State, error) {
	root, err := openWorkspace(workspace, owner)
	if err != nil {
		return nil, err
	}
	defer root.Close()
	parent, err := root.OpenRoot("candidates")
	if err != nil {
		return nil, fault(503, "WORKSPACE_UNAVAILABLE")
	}
	defer parent.Close()
	entries, err := fs.ReadDir(parent.FS(), ".")
	if err != nil || len(entries) > MaxJobs {
		return nil, fault(503, "WORKSPACE_UNAVAILABLE")
	}
	states := []State{}
	for _, entry := range entries {
		info, err := parent.Lstat(entry.Name())
		if err != nil || !info.IsDir() || info.Mode()&os.ModeSymlink != 0 {
			return nil, fault(409, "UNSAFE_WORKSPACE")
		}
		state, err := Inspect(workspace, owner, entry.Name())
		if err != nil {
			return nil, err
		}
		if state.Event > 0 {
			states = append(states, state)
		}
	}
	return states, nil
}
