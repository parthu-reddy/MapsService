package access

import (
	"context"
	"errors"
	"go/ast"
	"go/parser"
	"go/token"
	"io/fs"
	"path/filepath"
	"sort"
	"strings"
	"testing"
	"time"
)

type testPrincipal struct {
	issuer, subject string
	mfa             bool
	expires         time.Time
	next            Identity
	err             error
	renewals        *int
}

func (p testPrincipal) Authority() (string, string, bool, time.Time) {
	return p.issuer, p.subject, p.mfa, p.expires
}

type renewingPrincipal struct{ testPrincipal }

func (p renewingPrincipal) Renew(context.Context) (Identity, error) {
	*p.renewals++
	return p.next, p.err
}

// Current is the one place a short decision is renewed. The policy rows are
// distinct: each guards a way a renewal could widen or misclassify authority.
func TestCurrentRenewsOnlyAnExpiredDecisionForTheSameActor(t *testing.T) {
	now := time.Now()
	valid := testPrincipal{issuer: "i", subject: "s", mfa: true, expires: now.Add(time.Minute)}
	expired := valid
	expired.expires = now.Add(-time.Millisecond)
	renewed := func(next Identity, err error) (renewingPrincipal, *int) {
		n := 0
		p := renewingPrincipal{expired}
		p.next, p.err, p.renewals = next, err, &n
		return p, &n
	}
	other := valid
	other.subject = "other"
	otherIssuer := valid
	otherIssuer.issuer = "other"
	noMFA := valid
	noMFA.mfa = false
	stillExpired := expired

	if p, err := Current(context.Background(), nil); p != nil || err != nil {
		t.Fatal("anonymous principal changed", p, err)
	}
	anonymous := testPrincipal{expires: now.Add(-time.Hour)}
	if p, err := Current(context.Background(), anonymous); p != anonymous || err != nil {
		t.Fatal("subjectless principal refused", err)
	}
	live, n := renewed(valid, nil)
	live.expires = valid.expires
	if p, err := Current(context.Background(), live); err != nil || p != live || *n != 0 {
		t.Fatal("a current decision was renewed", err, *n)
	}
	if _, err := Current(context.Background(), expired); !errors.Is(err, ErrUnauthenticated) {
		t.Fatal("an expired principal that cannot renew was accepted", err)
	}
	for name, c := range map[string]struct {
		next Identity
		err  error
		want error
	}{
		"same actor":          {valid, nil, nil},
		"authority down":      {nil, ErrUnavailable, ErrUnavailable},
		"session ended":       {nil, ErrUnauthenticated, ErrUnauthenticated},
		"nil renewal":         {nil, nil, ErrUnauthenticated},
		"other subject":       {other, nil, ErrUnauthenticated},
		"other issuer":        {otherIssuer, nil, ErrUnauthenticated},
		"lost MFA":            {noMFA, nil, ErrUnauthenticated},
		"renewal was expired": {stillExpired, nil, ErrUnauthenticated},
	} {
		p, n := renewed(c.next, c.err)
		got, err := Current(context.Background(), p)
		if !errors.Is(err, c.want) || c.want == nil && err != nil || *n != 1 {
			t.Fatalf("%s: err=%v renewals=%d, want %v after one renewal", name, err, *n, c.want)
		}
		if c.want == nil && got != c.next {
			t.Fatalf("%s: the renewed decision was not returned", name)
		}
		if c.want != nil && got != nil {
			t.Fatalf("%s: a refused renewal returned a principal", name)
		}
	}
}

// expiryBindings are the only functions that may keep a principal's expiry.
// Each either is the renewal itself, takes it after access.Current, or binds a
// job's lifetime to the decision that created it (not a currency check).
var expiryBindings = map[string]string{
	"access/access.go Current":      "the renewal",
	"access/access.go current":      "the renewal of a transaction actor",
	"access/access.go begin":        "after Current",
	"delivery/jobs.go enqueue":      "the delivery job lifetime",
	"graphupgrade/store.go Enqueue": "the delegated_until job lifetime",
	"access/staff.go BeginStaff":    "the shared transaction of editors and publishers; Current has renewed the decision just before",
}

// actorExpiryChecks may compare a transaction actor's stored expiry: current
// renews it, and allowed runs only on an actor current has just refreshed.
var actorExpiryChecks = map[string]string{
	"access/access.go current": "the renewal of a transaction actor",
	"access/access.go allowed": "every caller renews first (TestAllowedRunsOnARenewedActor)",
}

// allowed compares the actor's expiry, so an actor that went stale during a lock
// wait would be refused as not found. Every caller must renew first in the same
// function, through current or begin (which renews after its own lock wait).
// Found by the real-chain lock-wait probe: create called allowed after begin's
// actor lock wait while begin renewed only before it, and answered 404.
func TestAllowedRunsOnARenewedActor(t *testing.T) {
	fset := token.NewFileSet()
	paths, err := filepath.Glob("*.go")
	if err != nil {
		t.Fatal(err)
	}
	var files []*ast.File
	for _, path := range paths {
		if strings.HasSuffix(path, "_test.go") {
			continue
		}
		file, err := parser.ParseFile(fset, path, nil, 0)
		if err != nil {
			t.Fatal(err)
		}
		files = append(files, file)
	}
	calls := 0
	for _, file := range files {
		for _, decl := range file.Decls {
			fn, ok := decl.(*ast.FuncDecl)
			if !ok || fn.Body == nil || fn.Name.Name == "allowed" {
				continue
			}
			renewed, lastRenewal, lastRead := token.NoPos, token.NoPos, token.NoPos
			ast.Inspect(fn.Body, func(n ast.Node) bool {
				call, ok := n.(*ast.CallExpr)
				if !ok {
					return true
				}
				name := ""
				switch f := call.Fun.(type) {
				case *ast.Ident:
					name = f.Name
				case *ast.SelectorExpr:
					name = f.Sel.Name
				}
				switch name {
				case "QueryRow", "Query", "Exec":
					lastRead = call.Pos()
				case "current", "begin":
					if renewed == token.NoPos {
						renewed = call.Pos()
					}
					lastRenewal = call.Pos()
				case "allowed":
					calls++
					if renewed == token.NoPos || renewed > call.Pos() {
						t.Errorf("%s: %s calls allowed without renewing the actor first", fset.Position(call.Pos()), fn.Name.Name)
					}
				}
				return true
			})
			if fn.Name.Name == "begin" && (lastRenewal == token.NoPos || lastRenewal < lastRead) {
				t.Errorf("begin can wait on a lock after its last renewal; renew after the actor read")
			}
		}
	}
	if calls == 0 {
		t.Fatal("no allowed calls found; the check no longer inspects anything")
	}
}

// A decision that is compared with the clock outside access.Current turns a slow
// valid request into 401, and an unreachable authority into a sign-in prompt.
// This fails when product code binds the expiry of Authority() anywhere else.
func TestDecisionExpiryIsCheckedOnlyThroughCurrent(t *testing.T) {
	root := filepath.Join("..", "..")
	var violations []string
	seen := map[string]bool{}
	for _, dir := range []string{"internal", "cmd"} {
		err := filepath.WalkDir(filepath.Join(root, dir), func(path string, d fs.DirEntry, err error) error {
			if err != nil || d.IsDir() || !strings.HasSuffix(path, ".go") || strings.HasSuffix(path, "_test.go") {
				return err
			}
			file, err := parser.ParseFile(token.NewFileSet(), path, nil, 0)
			if err != nil {
				return err
			}
			rel, _ := filepath.Rel(filepath.Join(root, "internal"), path)
			for _, decl := range file.Decls {
				fn, ok := decl.(*ast.FuncDecl)
				if !ok || fn.Body == nil {
					continue
				}
				key := filepath.ToSlash(rel) + " " + fn.Name.Name
				ast.Inspect(fn.Body, func(n ast.Node) bool {
					// A transaction actor's stored decision expiry compared with the clock.
					if call, ok := n.(*ast.CallExpr); ok && len(call.Args) == 1 {
						if fun, ok := call.Fun.(*ast.SelectorExpr); ok && (fun.Sel.Name == "Before" || fun.Sel.Name == "After") {
							if arg, ok := call.Args[0].(*ast.SelectorExpr); ok && strings.EqualFold(arg.Sel.Name, "expires") {
								if x, ok := arg.X.(*ast.Ident); ok && x.Name == "a" {
									if _, ok := actorExpiryChecks[key]; !ok {
										violations = append(violations, key+" (actor expiry)")
									}
								}
							}
						}
					}
					assign, ok := n.(*ast.AssignStmt)
					if !ok || len(assign.Lhs) != 4 || len(assign.Rhs) != 1 {
						return true
					}
					call, ok := assign.Rhs[0].(*ast.CallExpr)
					if !ok {
						return true
					}
					sel, ok := call.Fun.(*ast.SelectorExpr)
					if !ok || sel.Sel.Name != "Authority" || len(call.Args) != 0 {
						return true
					}
					if id, ok := assign.Lhs[3].(*ast.Ident); ok && id.Name == "_" {
						return true
					}
					seen[key] = true
					if _, ok := expiryBindings[key]; !ok {
						violations = append(violations, key)
					}
					return true
				})
			}
			return nil
		})
		if err != nil {
			t.Fatal(err)
		}
	}
	sort.Strings(violations)
	if len(violations) > 0 {
		t.Fatalf("decision expiry read outside access.Current: %v", violations)
	}
	for key := range expiryBindings {
		if !seen[key] {
			t.Fatalf("allowed binding %q no longer exists; remove it", key)
		}
	}
}
