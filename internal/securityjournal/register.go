package securityjournal

import (
	"bytes"
	"errors"
	"io"
	"os"
	"path/filepath"
	"syscall"
	"time"
)

// register names the one file every process shares. It is written and read under a
// file lock that every change to the journal holds, so its lines have one order
// across all edges: how far each file goes, when history was lost, and what was
// reapproved.
const register = "register"

// registered is what the register's lines add up to.
type registered struct {
	// Register identifies this journal: the code of the register's first line. A
	// journal begun again after a total loss has another one.
	Register string
	// Since is when the register began: the journal covers acknowledged changes from
	// this instant on.
	Since time.Time
	// State identifies what is known to be lost: the code of the first line, or of
	// the last loss or gap. An approval is made for one state.
	State string
	// Lost are the files with a loss on record that no approval stands in for yet.
	Lost []string
	// Approval stands in for the history before the last gap, and Ledgers are the
	// states it reviewed. Both are empty when there is none.
	Approval string
	Ledgers  map[string]Ledger

	positions map[string]Position
	opened    map[string]time.Time
}

func (r *registered) apply(line Line) error {
	switch line.Kind {
	case "genesis":
		*r = registered{Register: line.MAC, State: line.MAC, Since: line.RecordedAt, positions: map[string]Position{}}
	case "position":
		r.positions[line.File] = *line.Position
	case "loss":
		r.State, r.Lost = line.MAC, append(r.Lost, line.File)
		delete(r.positions, line.File)
		if line.Position != nil {
			r.positions[line.File] = *line.Position
		}
	case "gap":
		r.State, r.Lost, r.Approval, r.Ledgers, r.opened = line.MAC, nil, line.Approval, line.Ledgers, map[string]time.Time{}
	case "reapproved":
		if line.Approval != r.Approval || !r.Opened(line.Approval, line.Scope).IsZero() {
			return ErrIntegrity
		}
		r.opened[line.Scope] = *line.OpenedAt
	}
	return nil
}

// Opened is when the scope was first verified under this approval, by the
// database's clock. It is zero when it was not, or when another approval followed.
func (r registered) Opened(approval, scope string) time.Time {
	if approval != r.Approval {
		return time.Time{}
	}
	return r.opened[scope]
}

// book is the register, locked and open for appending.
type book struct {
	chain
	registered
	dir string
}

func (b *book) add(line Line) error {
	line, err := b.append(line)
	if err != nil {
		return err
	}
	return b.apply(line)
}

// registering runs f with the register locked. A line cut off by a crash is removed
// first: nothing went ahead on it. An empty register is begun; a missing one only
// with os.O_CREATE.
func registering(dir string, key []byte, create int, f func(*book) error) error {
	held, err := os.OpenFile(filepath.Join(dir, register+".jsonl"), os.O_RDWR|os.O_APPEND|create, 0o600)
	if err != nil {
		return ErrUnavailable
	}
	defer held.Close() // frees the lock
	for err = syscall.EINTR; errors.Is(err, syscall.EINTR); {
		err = syscall.Flock(int(held.Fd()), syscall.LOCK_EX)
	}
	if err != nil {
		return ErrUnavailable
	}
	raw, err := io.ReadAll(held)
	if err != nil {
		return ErrUnavailable
	}
	if whole := bytes.LastIndexByte(raw, '\n') + 1; whole < len(raw) && (held.Truncate(int64(whole)) != nil || held.Sync() != nil) {
		return ErrUnavailable
	}
	lines, err := verify(raw, key, register)
	if err != nil {
		return err
	}
	b := &book{chain: chain{file: held, name: register, key: key}, dir: dir}
	for _, line := range lines {
		if err := b.apply(line); err != nil {
			return err
		}
		b.at, b.previous = Position{line.Sequence, line.MAC}, digest(line.body())
	}
	if len(lines) == 0 {
		if err := b.add(Line{Kind: "genesis"}); err != nil {
			return err
		}
		if err := syncDir(dir); err != nil {
			return err
		}
	}
	return f(b)
}

// Approved is what a signed approval says about the journal and the ledgers it was
// made for. Journal is the State the approver saw.
type Approved struct {
	SHA256  string
	Ledgers map[string]Ledger
	Journal string
}

// Gap durably records that this approval stands in for the history before this
// point, before the first change made under it. An approval is good for one state of
// the journal: after a loss it did not know of, or another approval, it is ErrSpent.
func (w *Writer) Gap(a Approved) error {
	return registering(w.dir, w.key, 0, func(b *book) error {
		if _, err := b.survey(); err != nil {
			return err
		}
		if a.SHA256 == b.Approval && len(b.Lost) == 0 {
			return nil // another edge, or another scope, was first
		}
		if a.Journal != b.State {
			return ErrSpent
		}
		return b.add(Line{Kind: "gap", Approval: a.SHA256, Ledgers: a.Ledgers})
	})
}

// Reapproved durably records that one scope was verified under the approval, at
// this time of the database's clock. The first edge's line stands.
func (w *Writer) Reapproved(approval, scope string, at time.Time) error {
	return registering(w.dir, w.key, 0, func(b *book) error {
		if _, err := b.survey(); err != nil {
			return err
		}
		if approval != b.Approval || len(b.Lost) > 0 {
			return ErrSpent
		}
		if !b.Opened(approval, scope).IsZero() {
			return nil
		}
		at = at.UTC()
		return b.add(Line{Kind: "reapproved", Approval: approval, Scope: scope, OpenedAt: &at})
	})
}
