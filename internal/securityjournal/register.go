package securityjournal

import (
	"bytes"
	"context"
	"crypto/hmac"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"os"
	"path/filepath"
	"syscall"
	"time"
)

// registerFile is the one document every process shares. It is replaced as a whole,
// so a crash leaves the old one or the new one, and perhaps registerNew beside it.
// It holds one position for each file, not one for each change.
const registerFile, registerNew = "register.json", "register.tmp"

// asideFile is left in the emptied folder by `journal aside` and names the copy that
// was taken (scripts/recovery/staging_restore.py). The journal takes no notice of it.
const asideFile = "aside"

// registered is what the register holds.
type registered struct {
	Schema int `json:"schema_version"`
	// Register identifies this journal. One begun again after a total loss, or put
	// back from a copy that may not be the newest, has another.
	Register string `json:"register"`
	// Since is when the register began: the journal covers acknowledged changes from
	// this instant on.
	Since time.Time `json:"since"`
	// State identifies what is known to be lost. The beginning, each loss and each
	// approval give it a new value, and an approval is made for one value.
	State string `json:"state"`
	// Changes counts what was recorded under this register.
	Changes int64 `json:"changes"`
	// Lost are the files with a loss that no approval stands in for yet.
	Lost []string `json:"lost"`
	// Approval stands in for the history before it, and Ledgers are the states it
	// reviewed. Both are empty when there is none.
	Approval string            `json:"approval_sha256"`
	Ledgers  map[string]Ledger `json:"ledgers"`
	// OpenedAt is when each scope was verified under Approval.
	OpenedAt map[string]time.Time `json:"opened_at"`
	// Positions is how far each file goes.
	Positions map[string]Position `json:"positions"`
	MAC       string              `json:"mac"`
}

func (r registered) body() []byte {
	r.MAC = ""
	raw, _ := json.Marshal(r)
	return raw
}

// Opened is when the scope was first verified under this approval, by the
// database's clock. It is zero when it was not, or when another approval followed.
func (r registered) Opened(approval, scope string) time.Time {
	if approval != r.Approval {
		return time.Time{}
	}
	return r.OpenedAt[scope]
}

// book is the register while its lock is held.
type book struct {
	registered
	dir    string
	key    []byte
	folder *os.File
}

func identity() (string, error) {
	part := make([]byte, 16)
	if _, err := rand.Read(part); err != nil {
		return "", ErrUnavailable
	}
	return hex.EncodeToString(part), nil
}

// locked runs f with the journal's lock, which is on the folder itself: every change,
// every check and the hourly copy hold it. It gives up when ctx ends.
func locked(ctx context.Context, dir string, key []byte, f func(*book) error) error {
	folder, err := os.Open(dir)
	if err != nil {
		return ErrUnavailable
	}
	defer folder.Close() // frees the lock
	for wait := time.Millisecond; ; wait = min(2*wait, 50*time.Millisecond) {
		if ctx.Err() != nil {
			return errors.Join(ErrUnavailable, ctx.Err())
		}
		err := syscall.Flock(int(folder.Fd()), syscall.LOCK_EX|syscall.LOCK_NB)
		if err == nil {
			break
		}
		if !errors.Is(err, syscall.EWOULDBLOCK) && !errors.Is(err, syscall.EINTR) {
			return ErrUnavailable
		}
		select {
		case <-ctx.Done():
		case <-time.After(wait):
		}
	}
	b := &book{dir: dir, key: key, folder: folder}
	if err := b.read(); err != nil {
		return err
	}
	return f(b)
}

// read verifies the register, or begins one where there is none.
func (b *book) read() error {
	raw, err := os.ReadFile(filepath.Join(b.dir, registerFile))
	if errors.Is(err, os.ErrNotExist) {
		return b.start()
	}
	if err != nil {
		return ErrUnavailable
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(&b.registered) != nil || d.Decode(&struct{}{}) != io.EOF || b.Schema != 1 || b.Register == "" || b.State == "" || b.Positions == nil ||
		!hmac.Equal([]byte(b.MAC), []byte(mac(b.key, b.body()))) {
		return ErrIntegrity
	}
	return nil
}

func (b *book) start() (err error) {
	b.registered = registered{Schema: 1, Since: time.Now().UTC(), Lost: []string{}, Positions: map[string]Position{}}
	if b.Register, err = identity(); err != nil {
		return err
	}
	if b.State, err = identity(); err != nil {
		return err
	}
	return b.save()
}

// save replaces the register. It is on stable storage, with the names of new files,
// when it returns nil.
func (b *book) save() error {
	b.MAC = mac(b.key, b.body())
	raw, err := json.Marshal(b.registered)
	if err != nil {
		return ErrUnavailable
	}
	path := filepath.Join(b.dir, registerNew)
	f, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_TRUNC, 0o600)
	if err != nil {
		return ErrUnavailable
	}
	_, err = f.Write(append(raw, '\n'))
	if err = errors.Join(err, f.Sync(), f.Close()); err != nil {
		return ErrUnavailable
	}
	if os.Rename(path, filepath.Join(b.dir, registerFile)) != nil || b.folder.Sync() != nil {
		return ErrUnavailable
	}
	return nil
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
func (w *Writer) Gap(ctx context.Context, a Approved) error {
	return locked(ctx, w.dir, w.key, func(b *book) error {
		if _, err := b.survey(); err != nil {
			return err
		}
		if a.SHA256 == b.Approval && len(b.Lost) == 0 {
			return nil // another edge, or another scope, was first
		}
		if a.SHA256 == "" || len(a.Ledgers) == 0 || a.Journal != b.State {
			return ErrSpent
		}
		var err error
		if b.State, err = identity(); err != nil {
			return err
		}
		b.Lost, b.Approval, b.Ledgers, b.OpenedAt = []string{}, a.SHA256, a.Ledgers, map[string]time.Time{}
		return b.save()
	})
}

// Reapproved durably records that one scope was verified under the approval, at
// this time of the database's clock. The first edge's time stands.
func (w *Writer) Reapproved(ctx context.Context, approval, scope string, at time.Time) error {
	return locked(ctx, w.dir, w.key, func(b *book) error {
		if _, err := b.survey(); err != nil {
			return err
		}
		if approval == "" || approval != b.Approval || len(b.Lost) > 0 {
			return ErrSpent
		}
		if !b.Opened(approval, scope).IsZero() {
			return nil
		}
		b.OpenedAt[scope] = at.UTC()
		return b.save()
	})
}
