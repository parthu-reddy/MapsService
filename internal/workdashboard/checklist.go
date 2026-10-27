package workdashboard

import (
	"errors"
	"regexp"
	"strings"
)

// Checklist entries are the recorded Markdown state, not inferred completion
// or a classification of engineering versus acceptance or historical notes.
type ChecklistEntry struct {
	Line    int    `json:"line"`
	Section string `json:"section"`
	Text    string `json:"text"`
	Checked bool   `json:"checked"`
}

type OwnerChecklist struct {
	Unit    string           `json:"unit_id"`
	Path    string           `json:"path"`
	Work    []string         `json:"work_ids"`
	Open    int              `json:"open"`
	Checked int              `json:"checked"`
	Entries []ChecklistEntry `json:"entries"`
}

var checkbox = regexp.MustCompile(`^\s*[-*+]\s+\[([ xX])\]\s+(.+)$`)

func checklistEntries(raw []byte) []ChecklistEntry {
	entries := []ChecklistEntry{}
	section, fence := "", ""
	last, indent := -1, 0
	for i, line := range strings.Split(string(raw), "\n") {
		trimmed := strings.TrimSpace(line)
		if fence != "" {
			if strings.HasPrefix(trimmed, fence) && strings.Trim(trimmed, string(fence[0])) == "" {
				fence = ""
			}
			continue
		}
		if strings.HasPrefix(trimmed, "```") || strings.HasPrefix(trimmed, "~~~") {
			marker := trimmed[0]
			n := 0
			for n < len(trimmed) && trimmed[n] == marker {
				n++
			}
			fence = trimmed[:n]
			continue
		}
		if strings.HasPrefix(trimmed, "#") {
			section = strings.TrimSpace(strings.TrimLeft(trimmed, "#"))
		}
		if m := checkbox.FindStringSubmatch(line); m != nil {
			entries = append(entries, ChecklistEntry{Line: i + 1, Section: section, Text: m[2], Checked: m[1] != " "})
			last, indent = len(entries)-1, len(line)-len(strings.TrimLeft(line, " \t"))
		} else if trimmed != "" {
			if last >= 0 && len(line)-len(strings.TrimLeft(line, " \t")) > indent {
				entries[last].Text += "\n" + trimmed
			} else {
				last = -1
			}
		}
	}
	return entries
}

func (s *Snapshot) loadChecklists(root string) error {
	s.Checklists = []OwnerChecklist{}
	seenUnits, seenPaths := map[string]bool{}, map[string]bool{}
	for _, unit := range s.Units {
		id, directory := str(unit["id"]), str(unit["directory"])
		name := directory + "/checklist.md"
		if id == "" || directory == "" || seenUnits[id] || seenPaths[name] {
			return errors.New("checklist_owner_invalid")
		}
		seenUnits[id], seenPaths[name] = true, true
		raw, err := readBytes(root, name, s.Inputs)
		if err != nil {
			return err // Missing/unsafe source is unavailable, never zero remaining.
		}
		row := OwnerChecklist{Unit: id, Path: name, Work: list(unit["primary_work_package_ids"]), Entries: checklistEntries(raw)}
		for _, entry := range row.Entries {
			if entry.Checked {
				row.Checked++
			} else {
				row.Open++
			}
		}
		s.Counts["checklist_open"] += row.Open
		s.Counts["checklist_checked"] += row.Checked
		s.Checklists = append(s.Checklists, row)
	}
	return nil
}
