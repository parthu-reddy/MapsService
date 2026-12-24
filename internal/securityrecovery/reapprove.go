package securityrecovery

import (
	"bytes"
	"context"
	"crypto/ed25519"
	"crypto/sha256"
	"crypto/sha512"
	"encoding/base64"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"encoding/pem"
	"errors"
	"fmt"
	"io"
	"os"
	"slices"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/recoveryfence"
	"mapsservice.local/maps/internal/securityjournal"
)

var (
	ErrApproval   = errors.New("recovery approval is not a valid statement signed by the approver")
	ErrExpired    = errors.New("recovery approval has expired")
	ErrLedger     = errors.New("recovery approval was made for another database state")
	ErrUnreviewed = errors.New("recovery approval does not cover every open grant, publication and account")
)

const (
	approvalNamespace = "maps-recovery-approval"
	approvalBytes     = 4 << 20
	approvalLife      = 24 * time.Hour
	closeReason       = "Closed: not reapproved after recovery"
)

// Party is one account of the identity authority.
type Party struct {
	Issuer  string `json:"issuer"`
	Subject string `json:"subject"`
}

// Account is one approved account of a ledger. Its role comes from the restored
// database, so the approver confirms it with the rest.
type Account struct {
	Schema string `json:"schema"`
	Party
	Role string `json:"role"`
}

// Item is one thing other people can reach in the restored database: a
// publication, or a grant to Grantee. Decision is "keep" or "close". By is the
// account whose current authority the close uses, as its own action would.
type Item struct {
	Schema      string   `json:"schema"`
	ID          string   `json:"id"`
	Kind        string   `json:"kind"`
	Revision    int64    `json:"revision"`
	Grantee     *Party   `json:"grantee,omitempty"`
	Permissions []string `json:"permissions,omitempty"`
	By          Party    `json:"by"`
	Decision    string   `json:"decision"`
}

// Ledger names the exact database state that was reviewed.
type Ledger = securityjournal.Ledger

// Journal names the security journal of the plan: its register, and the files
// that were already missing.
type Journal struct {
	Register string   `json:"register"`
	Missing  []string `json:"missing"`
}

// Approval is the administrator's decision when security history is lost. The
// signature is made with ssh-keygen by a key that never reaches the server.
type Approval struct {
	Schema    int               `json:"schema_version"`
	CreatedAt time.Time         `json:"created_at"`
	ExpiresAt time.Time         `json:"expires_at"`
	Scopes    []string          `json:"scopes"`
	Journal   Journal           `json:"journal"`
	Ledgers   map[string]Ledger `json:"ledgers"`
	Accounts  []Account         `json:"accounts"`
	Items     []Item            `json:"items"`

	digest string
}

func (a *Approval) names(s recoveryfence.Scope) bool { return slices.Contains(a.Scopes, s.String()) }

func strict(raw []byte, into any) error {
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(into) != nil || d.Decode(&struct{}{}) != io.EOF {
		return ErrApproval
	}
	return nil
}

// LoadApproval reads {"statement": "...", "signature": "..."} and accepts it only
// when approver, one "ssh-ed25519 ..." public key line, signed those exact bytes.
func LoadApproval(path, approver string) (*Approval, error) {
	info, err := os.Stat(path)
	if err != nil || !info.Mode().IsRegular() || info.Size() > approvalBytes {
		return nil, ErrApproval
	}
	raw, err := os.ReadFile(path)
	if err != nil {
		return nil, ErrApproval
	}
	var signed struct {
		Statement string `json:"statement"`
		Signature string `json:"signature"`
	}
	if strict(raw, &signed) != nil || !signedBy(approver, []byte(signed.Statement), signed.Signature) {
		return nil, ErrApproval
	}
	a := &Approval{}
	if strict([]byte(signed.Statement), a) != nil || a.Schema != 1 || len(a.Scopes) == 0 || a.Journal.Register == "" || !a.ExpiresAt.After(a.CreatedAt) || a.ExpiresAt.Sub(a.CreatedAt) > approvalLife {
		return nil, ErrApproval
	}
	for i, s := range a.Scopes {
		if !slices.Contains([]string{"areas", "roads", "controls", "jobs"}, s) || slices.Contains(a.Scopes[:i], s) {
			return nil, ErrApproval
		}
	}
	// Jobs reads both ledgers, so it opens only together with everything else.
	if a.names(recoveryfence.Jobs) && len(a.Scopes) != 4 {
		return nil, ErrApproval
	}
	for _, it := range a.Items {
		if it.Decision != "keep" && it.Decision != "close" || it.Revision < 1 || it.Schema != "spatial" && it.Schema != "routing" || it.Grantee != nil && len(it.Permissions) == 0 {
			return nil, ErrApproval
		}
	}
	sum := sha256.Sum256([]byte(signed.Statement))
	a.digest = hex.EncodeToString(sum[:])
	return a, nil
}

// signedBy checks an OpenSSH signature (PROTOCOL.sshsig) by one Ed25519 key.
func signedBy(approver string, message []byte, armored string) bool {
	parts := strings.Fields(approver)
	if len(parts) < 2 || parts[0] != "ssh-ed25519" {
		return false
	}
	want, err := base64.StdEncoding.DecodeString(parts[1])
	block, rest := pem.Decode([]byte(armored))
	if err != nil || block == nil || block.Type != "SSH SIGNATURE" || len(bytes.TrimSpace(rest)) != 0 {
		return false
	}
	body, ok := bytes.CutPrefix(block.Bytes, []byte("SSHSIG\x00\x00\x00\x01"))
	fields, whole := sshStrings(body, 5)
	if !ok || !whole || !bytes.Equal(fields[0], want) || string(fields[1]) != approvalNamespace {
		return false
	}
	key, whole := sshStrings(fields[0], 2)
	if !whole || string(key[0]) != "ssh-ed25519" || len(key[1]) != ed25519.PublicKeySize {
		return false
	}
	signature, whole := sshStrings(fields[4], 2)
	if !whole || string(signature[0]) != "ssh-ed25519" || len(signature[1]) != ed25519.SignatureSize {
		return false
	}
	var sum []byte
	switch string(fields[3]) {
	case "sha512":
		h := sha512.Sum512(message)
		sum = h[:]
	case "sha256":
		h := sha256.Sum256(message)
		sum = h[:]
	default:
		return false
	}
	signed := []byte("SSHSIG")
	for _, part := range [][]byte{fields[1], fields[2], fields[3], sum} {
		signed = append(binary.BigEndian.AppendUint32(signed, uint32(len(part))), part...)
	}
	return ed25519.Verify(ed25519.PublicKey(key[1]), signed, signature[1])
}

// sshStrings splits raw into exactly n length-prefixed strings.
func sshStrings(raw []byte, n int) ([][]byte, bool) {
	out := make([][]byte, n)
	for i := range out {
		if len(raw) < 4 {
			return nil, false
		}
		size := binary.BigEndian.Uint32(raw)
		if raw = raw[4:]; uint64(size) > uint64(len(raw)) {
			return nil, false
		}
		out[i], raw = raw[:size], raw[size:]
	}
	return out, len(raw) == 0
}

func (r *Reconciler) concerns(d *Domain, kind string, scope recoveryfence.Scope) bool {
	return scope == recoveryfence.Jobs || d.Scope(kind) == scope
}

func (i Item) label() string {
	raw, _ := json.Marshal([]any{i.Schema, i.ID, i.Grantee})
	return string(raw)
}

// same compares what is open, not who decided or how.
func (i Item) same(o Item) bool {
	a, b := slices.Clone(i.Permissions), slices.Clone(o.Permissions)
	slices.Sort(a)
	slices.Sort(b)
	return i.label() == o.label() && i.Kind == o.Kind && slices.Equal(a, b)
}

// opened lists what other people can reach now in one ledger. newer says that a
// grant or publish happened on that resource after the reviewed state; descends
// has shown that such work was done since the reopening.
func (r *Reconciler) opened(ctx context.Context, d *Domain, reviewed Ledger, visit func(item Item, newer bool) error) error {
	return r.query(ctx, d, func(tx pgx.Tx) error {
		rows, err := tx.Query(ctx, strings.ReplaceAll(`WITH newer AS (
				SELECT DISTINCT resource_id FROM (SELECT resource_id,operation FROM ledger.permission_events ORDER BY recorded_at,id OFFSET $1) e WHERE operation IN ('grant','publish'))
			SELECT a.id::text,a.kind,a.revision,NULL::text,NULL::text,'{}'::text[],EXISTS(SELECT FROM newer n WHERE n.resource_id=a.id)
				FROM ledger.resource_authorities a WHERE a.publication='published' OR a.visibility='public'
			UNION ALL SELECT a.id::text,a.kind,a.revision,g.issuer,g.subject,g.permissions,EXISTS(SELECT FROM newer n WHERE n.resource_id=a.id)
				FROM ledger.resource_grants g JOIN ledger.resource_authorities a ON a.id=g.resource_id`, "ledger.", d.Schema+"."), reviewed.Events)
		if err != nil {
			return access.ErrUnavailable
		}
		defer rows.Close()
		for rows.Next() {
			item := Item{Schema: d.Schema}
			var issuer, subject *string
			var newer bool
			if rows.Scan(&item.ID, &item.Kind, &item.Revision, &issuer, &subject, &item.Permissions, &newer) != nil {
				return access.ErrUnavailable
			}
			if issuer != nil && subject != nil {
				item.Grantee = &Party{*issuer, *subject}
			}
			if err := visit(item, newer); err != nil {
				return err
			}
		}
		if rows.Err() != nil {
			return access.ErrUnavailable
		}
		return nil
	})
}

// descends refuses a database that is not the reviewed state plus work done since
// the approval opened it. After the reviewed events only two things can follow:
// closures, and changes made once the changed resource's own scope was open.
// Anything else comes from another copy.
func (r *Reconciler) descends(ctx context.Context, d *Domain, reviewed Ledger, opened func(scope string) time.Time) error {
	return r.query(ctx, d, func(tx pgx.Tx) error {
		var events int64
		var digest string
		if tx.QueryRow(ctx, `SELECT count(*),encode(sha256(convert_to(COALESCE(string_agg(id::text,',' ORDER BY recorded_at,id),''),'UTF8')),'hex')
			FROM (SELECT id,recorded_at FROM `+d.Schema+`.permission_events ORDER BY recorded_at,id LIMIT $1) e`, reviewed.Events).Scan(&events, &digest) != nil {
			return access.ErrUnavailable
		}
		if events != reviewed.Events || digest != reviewed.SHA256 {
			return ErrLedger
		}
		rows, err := tx.Query(ctx, `SELECT a.kind,min(e.recorded_at) FROM (SELECT resource_id,operation,recorded_at FROM `+d.Schema+`.permission_events ORDER BY recorded_at,id OFFSET $1) e
			JOIN `+d.Schema+`.resource_authorities a ON a.id=e.resource_id WHERE e.operation NOT IN ('revoke','withdraw') GROUP BY a.kind`, reviewed.Events)
		if err != nil {
			return access.ErrUnavailable
		}
		defer rows.Close()
		for rows.Next() {
			var kind string
			var first time.Time
			if rows.Scan(&kind, &first) != nil {
				return access.ErrUnavailable
			}
			if since := opened(d.Scope(kind).String()); since.IsZero() || first.Before(since) {
				return ErrLedger
			}
		}
		if rows.Err() != nil {
			return access.ErrUnavailable
		}
		return nil
	})
}

// accounted refuses an approval that does not list every approved account.
func (r *Reconciler) accounted(ctx context.Context, d *Domain) error {
	return r.query(ctx, d, func(tx pgx.Tx) error {
		rows, err := tx.Query(ctx, `SELECT issuer,subject,role FROM `+d.Schema+`.actor_authorities WHERE approved AND active`)
		if err != nil {
			return access.ErrUnavailable
		}
		defer rows.Close()
		for rows.Next() {
			account := Account{Schema: d.Schema}
			if rows.Scan(&account.Issuer, &account.Subject, &account.Role) != nil {
				return access.ErrUnavailable
			}
			if !slices.Contains(r.Approval.Accounts, account) {
				return ErrUnreviewed
			}
		}
		if rows.Err() != nil {
			return access.ErrUnavailable
		}
		return nil
	})
}

// reapprove applies the approval to one scope. Before anything changes, the
// database must be the reviewed one and every open grant and publication of the
// scope must be on the signed list. Then what the journal does hold is applied
// again, as after any restore, and each item marked "close" is withdrawn or
// revoked through its owning domain. The keys come from the approval, so a retry
// or another edge replays the same receipt.
func (r *Reconciler) reapprove(ctx context.Context, scope recoveryfence.Scope) error {
	if r.Journal == nil {
		return ErrApproval
	}
	if !time.Now().Before(r.Approval.ExpiresAt) {
		return ErrExpired
	}
	r.closing.Lock()
	defer r.closing.Unlock()
	listed := map[string]Item{}
	for _, it := range r.Approval.Items {
		if _, twice := listed[it.label()]; twice {
			return ErrApproval
		}
		listed[it.label()] = it
	}
	h, err := securityjournal.Load(r.Dir, r.Key)
	if err != nil {
		return err
	}
	// Every ledger is checked for every scope, so this edge must have exactly the
	// ledgers that were reviewed.
	if len(r.Domains) == 0 || len(r.Domains) != len(r.Approval.Ledgers) {
		return ErrLedger
	}
	for _, d := range r.Domains {
		ledger, ok := r.Approval.Ledgers[d.Schema]
		if !ok {
			return ErrLedger
		}
		if err := r.descends(ctx, d, ledger, func(s string) time.Time { return h.Opened(r.Approval.digest, s) }); err != nil {
			return err
		}
		if err := r.accounted(ctx, d); err != nil {
			return err
		}
		if err := r.opened(ctx, d, ledger, func(open Item, newer bool) error {
			it, ok := listed[open.label()]
			if r.concerns(d, open.Kind, scope) && !newer && (!ok || !it.same(open)) {
				return ErrUnreviewed
			}
			return nil
		}); err != nil {
			return err
		}
	}
	if err := r.Journal.Gap(securityjournal.Approved{SHA256: r.Approval.digest, Ledgers: r.Approval.Ledgers, Register: r.Approval.Journal.Register, Missing: r.Approval.Journal.Missing}); err != nil {
		return err
	}
	outcomes, report, err := r.replay(ctx, scope, h)
	if err != nil {
		return err
	}
	if r.closed == nil {
		r.closed = map[string]outcome{}
	}
	// Withdrawals first: a publisher may need the grant that a revoke removes.
	withdrawn := map[string]bool{}
	for _, publications := range []bool{true, false} {
		for _, it := range r.Approval.Items {
			d := r.domain(it.Schema == "routing")
			if it.Decision != "close" || (it.Grantee == nil) != publications || d == nil || !r.concerns(d, it.Kind, scope) {
				continue
			}
			if publications {
				withdrawn[it.Schema+it.ID] = true
			}
			done, ok := r.closed[it.label()]
			if !ok {
				var err error
				if done, err = r.closeItem(ctx, d, it, withdrawn[it.Schema+it.ID]); err != nil {
					return err
				}
				r.closed[it.label()] = done
			}
			outcomes = append(outcomes, done)
		}
	}
	r.store(scope, outcomes, report)
	return nil
}

func (r *Reconciler) closeItem(ctx context.Context, d *Domain, it Item, withdrawn bool) (outcome, error) {
	sum := sha256.Sum256([]byte(r.Approval.digest + it.label()))
	c := access.Mutation{Key: "reapproval-" + hex.EncodeToString(sum[:]), ID: it.ID, Expected: it.Revision}
	who := actor{it.By.Issuer, it.By.Subject}
	var receipt access.Receipt
	var err error
	if it.Grantee == nil {
		replay := d.Withdraw[it.Kind]
		if replay == nil {
			return outcome{}, ErrUnsupported
		}
		c.Action = "withdraw"
		// Each owning domain's own withdrawal body.
		if d.Schema == "spatial" {
			c.Body, _ = json.Marshal([]any{nil, closeReason})
		} else {
			c.Body, _ = json.Marshal(closeReason)
		}
		receipt, err = replay(ctx, who, c)
	} else {
		c.Action, c.GranteeIssuer, c.GranteeSubject = "revoke", it.Grantee.Issuer, it.Grantee.Subject
		if withdrawn {
			c.Expected++ // its own withdrawal above made one revision
		}
		receipt, err = d.Authority.Mutate(ctx, who, c, nil)
	}
	if err != nil || receipt.ResourceID != it.ID || receipt.EventID == "" {
		return outcome{}, fmt.Errorf("%w: %s", ErrReplay, c.Action)
	}
	return outcome{d, c, receipt, it.Kind, true}, nil
}

// verifyReapproved reads the state again: every closure holds, and only kept items
// and work done since the first edge reopened may be open. Then the journal
// records the scope as proven.
func (r *Reconciler) verifyReapproved(ctx context.Context, scope recoveryfence.Scope) error {
	var now time.Time
	if err := r.query(ctx, r.Domains[0], func(tx pgx.Tx) error { return tx.QueryRow(ctx, `SELECT clock_timestamp()`).Scan(&now) }); err != nil {
		return access.ErrUnavailable
	}
	if err := r.settled(ctx, scope); err != nil {
		return err
	}
	kept := map[string]Item{}
	for _, it := range r.Approval.Items {
		if it.Decision == "keep" {
			kept[it.label()] = it
		}
	}
	open := 0
	for _, d := range r.Domains {
		if err := r.opened(ctx, d, r.Approval.Ledgers[d.Schema], func(now Item, newer bool) error {
			if !r.concerns(d, now.Kind, scope) || newer {
				return nil
			}
			if it, ok := kept[now.label()]; !ok || !it.same(now) {
				return ErrState
			}
			open++
			return nil
		}); err != nil {
			return err
		}
	}
	if err := r.Journal.Reapproved(r.Approval.digest, scope.String(), now); err != nil {
		return err
	}
	if r.Logger != nil {
		r.Logger.Info("recovery_reapproved", "operation", "recovery_reconcile", "stage", "verified", "scope", scope.String(), "approval_sha256", r.Approval.digest, "kept", open, "applied", len(r.current(scope)), "error_kind", "none")
	}
	return nil
}
