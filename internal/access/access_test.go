package access

import (
	"context"
	"encoding/json"
	"github.com/jackc/pgx/v5"
	"testing"
	"time"
)

// Frozen independent expectations from permissions.v1; these are policy-unit
// checks, separate from real BFF/credential/database integration.
func TestScopeAndResourceMatrix(t *testing.T) {
	private := Resource{OwnerIssuer: "issuer", OwnerSubject: "a", Visibility: "private", Publication: "draft"}
	public := private
	public.Visibility = "public"
	public.Publication = "published"
	actors := map[string]actor{
		"anonymous": {},
		"viewer":    {issuer: "issuer", subject: "v", role: "viewer", active: true, expires: time.Now().Add(time.Hour)},
		"a":         {issuer: "issuer", subject: "a", role: "editor", approved: true, active: true, expires: time.Now().Add(time.Hour)},
		"b":         {issuer: "issuer", subject: "b", role: "editor", approved: true, active: true, expires: time.Now().Add(time.Hour)},
		"publisher": {issuer: "issuer", subject: "p", role: "publisher", approved: true, active: true, mfa: true, expires: time.Now().Add(time.Hour)},
		"operator":  {issuer: "issuer", subject: "o", role: "operator", approved: true, active: true, mfa: true, expires: time.Now().Add(time.Hour)},
	}
	// Actions: read,export,create,edit,grant,revoke,publish,withdraw.
	actions := []string{"read", "export", "create", "edit", "grant", "revoke", "publish", "withdraw"}
	for _, tc := range []struct {
		name, who, want string
		r               Resource
		grants          []string
	}{
		{"anon_private", "anonymous", "00000000", private, nil},
		{"anon_public", "anonymous", "11000000", public, nil},
		{"viewer_private", "viewer", "00000000", private, nil},
		{"viewer_granted", "viewer", "11000000", private, []string{"read", "export", "edit", "publish"}},
		{"a_owner", "a", "11111100", private, nil},
		{"b_ungranted", "b", "00100000", private, nil},
		{"b_edit_only", "b", "00110000", private, []string{"edit"}},
		{"b_all_grants", "b", "11110000", private, []string{"read", "edit", "export", "publish"}},
		{"publisher_none", "publisher", "00100000", private, nil},
		{"publisher_publish_only", "publisher", "00100000", private, []string{"publish"}},
		{"publisher_read_publish", "publisher", "10100011", private, []string{"read", "publish"}},
		{"operator_no_bypass", "operator", "00000000", private, nil},
	} {
		t.Run(tc.name, func(t *testing.T) {
			for i, action := range actions {
				if got := allowed(actors[tc.who], action, tc.r, tc.grants); got != (tc.want[i] == '1') {
					t.Errorf("%s got %v", action, got)
				}
			}
		})
	}
	for _, name := range []string{"expired", "inactive", "unapproved", "wrong_issuer", "weak_publisher"} {
		a := actors["a"]
		r := private
		switch name {
		case "expired":
			a.expires = time.Now().Add(-time.Second)
		case "inactive":
			a.active = false
		case "unapproved":
			a.approved = false
		case "wrong_issuer":
			a.issuer = "other"
		case "weak_publisher":
			a.role = "publisher"
			a.mfa = false
		}
		if allowed(a, "edit", r, nil) || allowed(a, "publish", r, nil) {
			t.Fatal(name + " mutated")
		}
	}
	if allowed(actors["a"], "approve_editor", private, nil) || allowed(actors["a"], "unknown", private, nil) {
		t.Fatal("unsupported action allowed")
	}
}

// A saved place belongs to one account, not to an editor: any active account
// writes its own, nobody writes another's, and no role shares or publishes one.
func TestAnyActiveAccountWritesOnlyItsOwnPlaces(t *testing.T) {
	own := Resource{Kind: "place", OwnerIssuer: "issuer", OwnerSubject: "a", Visibility: "private", Publication: "draft"}
	all := []string{"read", "edit", "export", "publish"}
	for _, role := range []string{"viewer", "unapproved", "editor", "publisher", "operator"} {
		for _, approved := range []bool{false, true} {
			a := actor{issuer: "issuer", subject: "a", role: role, approved: approved, active: true, expires: time.Now().Add(time.Hour)}
			for action, want := range map[string]bool{"read": true, "create": true, "edit": true, "grant": false, "revoke": false, "publish": false, "withdraw": false} {
				if allowed(a, action, own, all) != want {
					t.Error(role, approved, action, "is not", want)
				}
			}
			for name, change := range map[string]func(*actor){
				"inactive": func(a *actor) { a.active = false }, "expired": func(a *actor) { a.expires = time.Now().Add(-time.Second) },
				"other subject": func(a *actor) { a.subject = "b" }, "other issuer": func(a *actor) { a.issuer = "other" },
			} {
				other := a
				change(&other)
				if allowed(other, "edit", own, all) || allowed(other, "create", own, all) {
					t.Error(role, approved, name, "wrote a place")
				}
			}
			// The rule is about places only.
			area := own
			area.Kind = "area"
			if editor := approved && role == "editor"; allowed(a, "create", area, nil) != editor || allowed(a, "edit", area, nil) != editor {
				t.Error(role, approved, "area rule changed")
			}
		}
	}
}

// Frozen command bytes: adding trusted authorization policy must not change the
// identity of durable receipts created by an older binary.
func TestMutationPolicyPreservesDurableCommandBytes(t *testing.T) {
	const expected = `{"Key":"","Action":"edit","ID":"record","Kind":"metadata","Expected":7,"GranteeIssuer":"","GranteeSubject":"","Permissions":null,"Body":"e30="}`
	command := Mutation{Action: "edit", ID: "record", Kind: "metadata", Expected: 7, Body: []byte(`{}`)}
	for _, guard := range []Effect{nil, func(context.Context, pgx.Tx, Resource) error { t.Fatal("serialization invoked guard"); return nil }} {
		command.Guard = guard
		command.RequirePrivateRead = guard != nil
		raw, e := json.Marshal(command)
		if e != nil || string(raw) != expected {
			t.Fatalf("durable fingerprint changed: %s %v", raw, e)
		}
	}
}
