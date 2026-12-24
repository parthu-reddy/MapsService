package securityrecovery

import (
	"context"
	"crypto/ed25519"
	"crypto/sha512"
	"encoding/base64"
	"encoding/binary"
	"encoding/json"
	"encoding/pem"
	"errors"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/recoveryfence"
	"mapsservice.local/maps/internal/securityjournal"
)

func packed(parts ...[]byte) []byte {
	var out []byte
	for _, p := range parts {
		out = append(binary.BigEndian.AppendUint32(out, uint32(len(p))), p...)
	}
	return out
}

type signer struct {
	public  string
	private ed25519.PrivateKey
	blob    []byte
}

func newSigner(t *testing.T) signer {
	t.Helper()
	public, private, err := ed25519.GenerateKey(nil)
	if err != nil {
		t.Fatal(err)
	}
	blob := packed([]byte("ssh-ed25519"), public)
	return signer{"ssh-ed25519 " + base64.StdEncoding.EncodeToString(blob) + " approver", private, blob}
}

func (s signer) sign(message string) string {
	sum := sha512.Sum512([]byte(message))
	body := append([]byte("SSHSIG"), packed([]byte(approvalNamespace), nil, []byte("sha512"), sum[:])...)
	raw := append([]byte("SSHSIG\x00\x00\x00\x01"), packed(s.blob, []byte(approvalNamespace), nil, []byte("sha512"), packed([]byte("ssh-ed25519"), ed25519.Sign(s.private, body)))...)
	return string(pem.EncodeToMemory(&pem.Block{Type: "SSH SIGNATURE", Bytes: raw}))
}

func TestSignatureMadeBySSHKeygen(t *testing.T) {
	read := func(name string) string {
		raw, err := os.ReadFile(filepath.Join("testdata", name))
		if err != nil {
			t.Fatal(err)
		}
		return string(raw)
	}
	approver, message := read("approver.pub"), []byte("signed by ssh-keygen")
	if !signedBy(approver, message, read("message.sig")) {
		t.Fatal("ssh-keygen's own signature refused")
	}
	for name, accepted := range map[string]bool{
		"other message": signedBy(approver, []byte("signed by ssh-keygen "), read("message.sig")),
		"other key":     signedBy(newSigner(t).public, message, read("message.sig")),
		"other purpose": signedBy(approver, message, read("other-purpose.sig")),
		"no approver":   signedBy("", message, read("message.sig")),
		"trailing data": signedBy(approver, message, read("message.sig")+read("message.sig")),
		"unsigned":      signedBy(approver, message, ""),
		"cut signature": signedBy(approver, message, string(pem.EncodeToMemory(&pem.Block{Type: "SSH SIGNATURE", Bytes: []byte("SSHSIG\x00\x00\x00\x01\x00\x00\xff\xff")}))),
	} {
		if accepted {
			t.Error("accepted:", name)
		}
	}
}

func TestApprovalIsBoundedAndComplete(t *testing.T) {
	s := newSigner(t)
	load := func(change func(map[string]any)) (*Approval, error) {
		now := time.Now().UTC()
		value := map[string]any{"schema_version": 1, "created_at": now, "expires_at": now.Add(time.Hour), "scopes": []string{"areas", "roads", "controls", "jobs"},
			"journal": "state", "ledgers": map[string]any{}, "accounts": []any{}, "items": []any{}}
		change(value)
		statement, _ := json.Marshal(value)
		raw, _ := json.Marshal(map[string]string{"statement": string(statement), "signature": s.sign(string(statement))})
		path := filepath.Join(t.TempDir(), "approval.json")
		if err := os.WriteFile(path, raw, 0o600); err != nil {
			t.Fatal(err)
		}
		return LoadApproval(path, s.public)
	}
	a, err := load(func(map[string]any) {})
	if err != nil || !a.names(recoveryfence.Jobs) || len(a.digest) != 64 {
		t.Fatal(err)
	}
	item := map[string]any{"schema": "spatial", "id": "x", "kind": "area", "revision": 1, "by": map[string]string{"issuer": "i", "subject": "s"}, "decision": "keep"}
	for name, change := range map[string]func(map[string]any){
		"longer than a day":     func(v map[string]any) { v["expires_at"] = time.Now().Add(25 * time.Hour) },
		"no scope":              func(v map[string]any) { v["scopes"] = []string{} },
		"unknown scope":         func(v map[string]any) { v["scopes"] = []string{"everything"} },
		"scope twice":           func(v map[string]any) { v["scopes"] = []string{"areas", "areas"} },
		"jobs without the rest": func(v map[string]any) { v["scopes"] = []string{"areas", "jobs"} },
		"unknown field":         func(v map[string]any) { v["force"] = true },
		"undecided item": func(v map[string]any) {
			undecided := map[string]any{}
			for k, x := range item {
				undecided[k] = x
			}
			undecided["decision"] = ""
			v["items"] = []any{undecided}
		},
		"no journal named":       func(v map[string]any) { v["journal"] = "" },
		"another schema version": func(v map[string]any) { v["schema_version"] = 2 },
	} {
		if _, err := load(change); !errors.Is(err, ErrApproval) {
			t.Error(name, err)
		}
	}
	if _, err := load(func(v map[string]any) { v["items"] = []any{item} }); err != nil {
		t.Fatal("a decided item", err)
	}
	if _, err := LoadApproval(filepath.Join(t.TempDir(), "none"), s.public); !errors.Is(err, ErrApproval) {
		t.Fatal(err)
	}
	if strings.Contains(ErrApproval.Error(), "ssh-ed25519") {
		t.Fatal("key in error text")
	}
}

// ledgerDB answers the reads of one restored ledger, so the rules about what an
// approval must cover are tested without a database. The SQL itself is tested by
// TestNativeMutationControls/ASignedApprovalStandsInForLostHistory.
type ledgerDB struct {
	events   int64
	digest   string
	newest   time.Time
	now      time.Time
	since    map[string]time.Time // kinds changed after the reviewed events, and when first
	accounts []Account
	open     []Item
	newer    map[string]bool
}

type ledgerTx struct {
	pgx.Tx
	db *ledgerDB
}

type ledgerRows struct {
	pgx.Rows
	rows [][]any
	at   int
}

func (db *ledgerDB) Begin(context.Context) (pgx.Tx, error) { return ledgerTx{db: db}, nil }
func (ledgerTx) Rollback(context.Context) error            { return nil }
func (r *ledgerRows) Next() bool                           { r.at++; return r.at <= len(r.rows) }
func (r *ledgerRows) Close()                               {}
func (r *ledgerRows) Err() error                           { return nil }
func (r *ledgerRows) Scan(into ...any) error {
	row := r.rows[r.at-1]
	if len(row) != len(into) {
		return errors.New("column count")
	}
	for i := range into {
		reflect.ValueOf(into[i]).Elem().Set(reflect.ValueOf(row[i]))
	}
	return nil
}

func (tx ledgerTx) QueryRow(_ context.Context, query string, _ ...any) pgx.Row {
	row := []any{&tx.db.newest}
	if strings.Contains(query, "string_agg") {
		row = []any{tx.db.events, tx.db.digest}
	} else if strings.Contains(query, "clock_timestamp") {
		row = []any{tx.db.now}
	}
	return &ledgerRows{rows: [][]any{row}, at: 1}
}

func (tx ledgerTx) Query(_ context.Context, query string, _ ...any) (pgx.Rows, error) {
	out := &ledgerRows{}
	if strings.Contains(query, "actor_authorities") {
		for _, a := range tx.db.accounts {
			out.rows = append(out.rows, []any{a.Issuer, a.Subject, a.Role})
		}
		return out, nil
	}
	if strings.Contains(query, "min(e.recorded_at)") {
		for kind, at := range tx.db.since {
			out.rows = append(out.rows, []any{kind, at})
		}
		return out, nil
	}
	for _, i := range tx.db.open {
		var issuer, subject *string
		if i.Grantee != nil {
			issuer, subject = &i.Grantee.Issuer, &i.Grantee.Subject
		}
		out.rows = append(out.rows, []any{i.ID, i.Kind, i.Revision, issuer, subject, i.Permissions, tx.db.newer[i.ID]})
	}
	return out, nil
}

func lostLedger(t *testing.T, db *ledgerDB, a *Approval) *Reconciler {
	t.Helper()
	dir := t.TempDir()
	key := []byte("p15-t031-security-journal-key-32")
	w, err := securityjournal.Open(context.Background(), dir, "edge-1", key)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { w.Close() })
	if h, err := securityjournal.Load(context.Background(), dir, key); err != nil {
		t.Fatal(err)
	} else if a != nil {
		a.Journal = h.State
	}
	return &Reconciler{Dir: dir, Key: key, Journal: w, Approval: a, Domains: []*Domain{{Schema: "spatial", Authority: access.Store{DB: db},
		Scope: func(string) recoveryfence.Scope { return recoveryfence.Areas }}}}
}

func TestAnApprovalMustMatchTheWholeRestoredLedger(t *testing.T) {
	owner, viewer := Party{"i", "owner"}, Party{"i", "viewer"}
	grant := Item{Schema: "spatial", ID: "a", Kind: "area", Revision: 1, Grantee: &viewer, Permissions: []string{"read", "export"}}
	state := func() *ledgerDB {
		return &ledgerDB{events: 7, digest: "reviewed", accounts: []Account{{"spatial", owner, "publisher"}}, open: []Item{grant}, newer: map[string]bool{}}
	}
	approval := func() *Approval {
		kept := grant
		kept.Permissions, kept.Decision = []string{"export", "read"}, "keep"
		return &Approval{ExpiresAt: time.Now().Add(time.Hour), Scopes: []string{"areas"}, Ledgers: map[string]Ledger{"spatial": {Events: 7, SHA256: "reviewed"}},
			Accounts: []Account{{"spatial", owner, "publisher"}}, Items: []Item{kept}, digest: "approval"}
	}
	// Refused, and the journal records nothing: no gap is marked for a refusal.
	for name, c := range map[string]struct {
		change func(*ledgerDB, *Approval)
		cause  error
	}{
		"another history of the same length": {func(d *ledgerDB, _ *Approval) { d.digest = "other" }, ErrLedger},
		"a shorter history":                  {func(d *ledgerDB, _ *Approval) { d.events = 6 }, ErrLedger},
		"a ledger nobody reviewed":           {func(_ *ledgerDB, a *Approval) { a.Ledgers = nil }, ErrLedger},
		"a ledger this edge does not have":   {func(_ *ledgerDB, a *Approval) { a.Ledgers["routing"] = Ledger{} }, ErrLedger},
		"a change after the review":          {func(d *ledgerDB, _ *Approval) { d.since = map[string]time.Time{"area": time.Now()} }, ErrLedger},
		"a grant that is not listed":         {func(_ *ledgerDB, a *Approval) { a.Items = nil }, ErrUnreviewed},
		"a publication that is not listed": {func(d *ledgerDB, _ *Approval) {
			d.open = append(d.open, Item{ID: "n", Kind: "metadata", Revision: 2})
		}, ErrUnreviewed},
		"more permissions than listed":      {func(d *ledgerDB, _ *Approval) { d.open[0].Permissions = []string{"read", "export", "edit"} }, ErrUnreviewed},
		"an approved account not listed":    {func(d *ledgerDB, _ *Approval) { d.accounts = append(d.accounts, Account{"spatial", viewer, "editor"}) }, ErrUnreviewed},
		"an account listed with other role": {func(_ *ledgerDB, a *Approval) { a.Accounts[0].Role = "viewer" }, ErrUnreviewed},
		"an item listed twice":              {func(_ *ledgerDB, a *Approval) { a.Items = append(a.Items, a.Items[0]) }, ErrApproval},
		"expired":                           {func(_ *ledgerDB, a *Approval) { a.ExpiresAt = time.Now().Add(-time.Second) }, ErrExpired},
	} {
		db, a := state(), approval()
		c.change(db, a)
		r := lostLedger(t, db, a)
		if err := r.reapprove(context.Background(), recoveryfence.Areas); !errors.Is(err, c.cause) {
			t.Errorf("%s: %v", name, err)
		}
		if h, err := securityjournal.Load(context.Background(), r.Dir, r.Key); err != nil || h.Unproven("areas") {
			t.Errorf("%s: a refusal marked the journal: %v", name, err)
		}
	}

	db, a := state(), approval()
	db.now = time.Now()
	r := lostLedger(t, db, a)
	if err := r.reapprove(context.Background(), recoveryfence.Areas); err != nil {
		t.Fatal("the matching approval", err)
	}
	if h, err := securityjournal.Load(context.Background(), r.Dir, r.Key); err != nil || !h.Unproven("areas") {
		t.Fatal("the gap is not in the journal before the scope is verified", err)
	}
	// Something open that the approval does not keep: not verified, still unproven.
	db.open = append(db.open, Item{ID: "x", Kind: "area", Revision: 1, Grantee: &viewer, Permissions: []string{"read"}})
	if err := r.verifyReapproved(context.Background(), recoveryfence.Areas); !errors.Is(err, ErrState) {
		t.Fatal("an open grant that is not kept", err)
	}
	db.open = db.open[:1]
	if err := r.verifyReapproved(context.Background(), recoveryfence.Areas); err != nil {
		t.Fatal(err)
	}
	if h, err := securityjournal.Load(context.Background(), r.Dir, r.Key); err != nil || h.Unproven("areas") || !h.Unproven("roads") {
		t.Fatal("only the verified scope is proven", err)
	}
	// Work done since that moment, on this edge or another, is not on the list.
	db.open = append(db.open, Item{ID: "since", Kind: "area", Revision: 1, Grantee: &viewer, Permissions: []string{"read"}})
	db.newer["since"], db.since = true, map[string]time.Time{"area": db.now.Add(time.Microsecond)}
	for name, step := range map[string]func(context.Context, recoveryfence.Scope) error{"another edge": r.reapprove, "its check": r.verifyReapproved, "no approval": r.reconcile} {
		if err := step(context.Background(), recoveryfence.Areas); err != nil {
			t.Error(name, err)
		}
	}
	// The same change from before it is another copy's, with or without the approval.
	db.since["area"] = db.now.Add(-time.Microsecond)
	if err := r.reapprove(context.Background(), recoveryfence.Areas); !errors.Is(err, ErrLedger) {
		t.Error("another copy, with the approval", err)
	}
	if err := r.reconcile(context.Background(), recoveryfence.Areas); !errors.Is(err, ErrCoverage) {
		t.Error("another copy, without the approval", err)
	}
	// An earlier copy does not have the reviewed events.
	db.since, db.digest = nil, "earlier"
	if err := r.reconcile(context.Background(), recoveryfence.Areas); !errors.Is(err, ErrCoverage) {
		t.Error("an earlier copy", err)
	}
}

func TestChangesSinceALossDoNotProveTheLostHistory(t *testing.T) {
	db := &ledgerDB{newest: time.Now().Add(time.Hour), events: 7, digest: "reviewed"} // the journal looks older than the newest change
	r := lostLedger(t, db, nil)
	if err := r.reconcile(context.Background(), recoveryfence.Areas); err != nil {
		t.Fatal("a whole journal", err)
	}
	h, err := securityjournal.Load(context.Background(), r.Dir, r.Key)
	if err != nil {
		t.Fatal(err)
	}
	gap := securityjournal.Approved{SHA256: "approval", Journal: h.State, Ledgers: map[string]Ledger{"spatial": {Events: 7, SHA256: "reviewed"}}}
	if r.Journal.Gap(context.Background(), gap) != nil || r.Journal.Reapproved(context.Background(), "approval", "areas", time.Now()) != nil {
		t.Fatal("not recorded")
	}
	if err := r.reconcile(context.Background(), recoveryfence.Areas); err != nil {
		t.Fatal("the reapproved scope", err)
	}
	if err := r.reconcile(context.Background(), recoveryfence.Roads); !errors.Is(err, ErrCoverage) {
		t.Fatal("a scope nobody approved", err)
	}
}

// What the journal holds is applied again under an approval too. A journal that
// cannot be read, or whose change cannot be applied, opens nothing.
func TestAnApprovalDoesNotReplaceTheJournalThatIsThere(t *testing.T) {
	db := &ledgerDB{events: 7, digest: "reviewed"}
	a := &Approval{ExpiresAt: time.Now().Add(time.Hour), Scopes: []string{"areas"}, Ledgers: map[string]Ledger{"spatial": {Events: 7, SHA256: "reviewed"}}, digest: "approval"}
	r := lostLedger(t, db, a)
	entry := access.Journaled{Routing: true, Command: access.Mutation{Action: "revoke"}} // no such ledger here
	if err := r.Journal.Record(context.Background(), entry); err != nil {
		t.Fatal(err)
	}
	if err := r.reapprove(context.Background(), recoveryfence.Areas); !errors.Is(err, ErrUnsupported) {
		t.Fatal("a journaled change was passed over", err)
	}
	r.Approval.digest, a.Journal = "approval 2", "another journal"
	if err := r.reapprove(context.Background(), recoveryfence.Areas); !errors.Is(err, securityjournal.ErrSpent) || Kind(err) != "approval_spent" {
		t.Fatal("an approval made for another journal", err)
	}
	if err := os.WriteFile(filepath.Join(r.Dir, "edge-2.jsonl"), []byte("x\n"), 0o600); err != nil {
		t.Fatal(err)
	}
	if err := r.reapprove(context.Background(), recoveryfence.Areas); !errors.Is(err, securityjournal.ErrIntegrity) {
		t.Fatal("an unreadable journal was passed over", err)
	}
}

// The file scripts/recovery/reapprove.py writes; tests/deploy/test_reapprove.py
// checks that it still writes these exact words.
func TestTheOperatorCommandsFileLoads(t *testing.T) {
	approver, err := os.ReadFile(filepath.Join("testdata", "approval-approver.pub"))
	if err != nil {
		t.Fatal(err)
	}
	a, err := LoadApproval(filepath.Join("testdata", "approval.json"), string(approver))
	if err != nil {
		t.Fatal(err)
	}
	if len(a.Scopes) != 4 || a.Ledgers["spatial"].Events != 7 || a.Journal != "loss-mac" || len(a.Accounts) != 2 || a.Accounts[0].Role != "publisher" || len(a.Items) != 2 {
		t.Fatalf("%+v", a)
	}
	grant, note := a.Items[0], a.Items[1]
	if grant.Grantee == nil || grant.Grantee.Subject != "viewer" || len(grant.Permissions) != 2 || grant.Decision != "close" || grant.By.Subject != "owner" {
		t.Fatalf("%+v", grant)
	}
	if note.Schema != "routing" || note.Grantee != nil || note.Revision != 3 || note.Decision != "keep" {
		t.Fatalf("%+v", note)
	}
}
