package securityjournal

import (
	"bytes"
	"errors"
	"os"
	"path/filepath"
	"slices"
	"syscall"
	"time"
)

// register is the reserved instance name of the one file every instance shares.
// It is written and read under a file lock, so its lines have one order across
// all edges: which files exist, when history was lost, and what was reapproved.
const register = "register"

// registered is what the register's lines add up to.
type registered struct {
	// Register identifies this journal: the authentication code of the register's
	// first line. A journal started again after a total loss has another one.
	Register string
	// Since is when the register began. Every file since then is named, so the
	// journal covers acknowledged changes from this instant on.
	Since time.Time
	// Approval stands in for the last loss on record, and Ledgers are the states it
	// reviewed. Both are empty when no loss is on record.
	Approval string
	Ledgers  map[string]Ledger

	members map[string]bool
	used    map[string]bool
	opened  map[string]time.Time
}

func read(lines []Line) (registered, error) {
	r := registered{Register: lines[0].MAC, Since: lines[0].RecordedAt, members: map[string]bool{}, used: map[string]bool{}}
	for _, line := range lines[1:] {
		switch line.Kind {
		case "gap":
			// The approver reviewed what the files before this line could not prove, so
			// only the files that are here count from now on.
			r.Approval, r.Ledgers, r.opened, r.members = line.Approval, line.Ledgers, map[string]time.Time{}, map[string]bool{}
			r.used[line.Approval] = true
		case "reapproved":
			if line.Approval != r.Approval || !r.Opened(line.Approval, line.Scope).IsZero() {
				return registered{}, ErrIntegrity
			}
			r.opened[line.Scope] = *line.OpenedAt
		}
		for _, m := range line.Members {
			r.members[m] = true
		}
	}
	return r, nil
}

// Opened is when the scope was first verified under this approval, by the
// database's clock. It is zero when it was not, or when history was lost again
// since.
func (r registered) Opened(approval, scope string) time.Time {
	if approval != r.Approval {
		return time.Time{}
	}
	return r.opened[scope]
}

// lock opens the register and waits for its file lock. Closing the file frees it.
func lock(dir string, flags, how int) (*os.File, error) {
	f, err := os.OpenFile(filepath.Join(dir, register+".jsonl"), flags, 0o600)
	if err != nil {
		return nil, ErrUnavailable
	}
	for {
		if err = syscall.Flock(int(f.Fd()), how); err == nil {
			return f, nil
		}
		if !errors.Is(err, syscall.EINTR) {
			f.Close()
			return nil, ErrUnavailable
		}
	}
}

// registering runs f with the register locked and open for appending. A line cut
// off by a crash is removed first: nothing went ahead on it.
func (w *Writer) registering(f func(*Writer) error) error {
	held, err := lock(w.dir, os.O_RDWR|os.O_CREATE, syscall.LOCK_EX)
	if err != nil {
		return err
	}
	defer held.Close()
	raw, err := os.ReadFile(held.Name())
	if err != nil {
		return ErrUnavailable
	}
	if whole := bytes.LastIndexByte(raw, '\n') + 1; whole < len(raw) && (held.Truncate(int64(whole)) != nil || held.Sync() != nil) {
		return ErrUnavailable
	}
	r, err := open(w.dir, register, w.key)
	if err != nil {
		return err
	}
	defer r.file.Close()
	return f(r)
}

// enrol makes sure the register names this instance's file. A file that nobody
// would miss proves nothing, so it runs before every change too.
func (w *Writer) enrol() error {
	return w.registering(func(r *Writer) error {
		raw, err := os.ReadFile(r.file.Name())
		if err != nil {
			return ErrUnavailable
		}
		lines, err := verify(raw, w.key, register)
		if err != nil {
			return err
		}
		known, err := read(lines)
		if err != nil || known.members[w.instance] {
			return err
		}
		return r.append(Line{Kind: "member", Members: []string{w.instance}})
	})
}

// Approved is what a signed approval says about the journal and the ledgers it
// was made for.
type Approved struct {
	SHA256  string
	Ledgers map[string]Ledger
	// Register and Missing are the journal the approver saw: which one, and the
	// files that were already lost.
	Register string
	Missing  []string
}

// Gap durably records that history before this point is incomplete and that this
// approval stands in for it, before the first change made under it. An approval
// is good until the next loss: one made for another journal, one followed by
// another approval, or one that did not know of a missing file is ErrSpent.
func (w *Writer) Gap(a Approved) error {
	return w.registering(func(r *Writer) error {
		h, err := load(w.dir, w.key)
		if err != nil {
			return err
		}
		if a.Register != h.Register {
			return ErrSpent
		}
		if h.used[a.SHA256] {
			if a.SHA256 != h.Approval || len(h.Missing) > 0 {
				return ErrSpent
			}
			return nil
		}
		for _, m := range h.Missing {
			if !slices.Contains(a.Missing, m) {
				return ErrSpent
			}
		}
		members := []string{}
		for instance := range h.Files {
			members = append(members, instance)
		}
		slices.Sort(members)
		return r.append(Line{Kind: "gap", Approval: a.SHA256, Ledgers: a.Ledgers, Members: members})
	})
}

// Reapproved durably records that one scope was verified under the approval, at
// this time of the database's clock. The first edge's line stands.
func (w *Writer) Reapproved(approval, scope string, at time.Time) error {
	return w.registering(func(r *Writer) error {
		h, err := load(w.dir, w.key)
		if err != nil {
			return err
		}
		if approval != h.Approval || len(h.Missing) > 0 {
			return ErrSpent
		}
		if !h.Opened(approval, scope).IsZero() {
			return nil
		}
		at = at.UTC()
		return r.append(Line{Kind: "reapproved", Approval: approval, Scope: scope, OpenedAt: &at})
	})
}
