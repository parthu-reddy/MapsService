package edge

import (
	"go/ast"
	"go/parser"
	"go/token"
	"path/filepath"
	"runtime"
	"testing"
)

// Every Java-guarded domain that reads a request body must resolve identity after
// the read and use that identity for its work. A Java decision lives at most one
// second, and JavaAdapter.Resolve takes a fresh one only when it is called after
// the upload: a principal kept from before a slow upload expires, and the write
// then answers 401 to a valid session.
//
// The handlers that reach a write are tested natively against PostgreSQL, so no
// unit fake records which identity a write received. This check runs over the
// source: in each listed file, every body read must be followed, in the same
// function, by an identity resolve, re-read a body an earlier read already
// buffered before a resolve, or be the argument of a helper that resolves.
// Behaviour is tested in internal/identity (Resolve renewal, saved-area composition).
func TestBodyDomainsResolveIdentityAfterTheUpload(t *testing.T) {
	_, self, _, _ := runtime.Caller(0)
	root := filepath.Join(filepath.Dir(self), "..", "..")
	reads := map[string]bool{"MaxBytesReader": true, "BoundBody": true, "DecodeObject": true, "DecodeObjectLimit": true, "DecodeRoadObject": true}
	resolves := map[string]bool{"resolve": true, "Resolve": true, "current": true}
	for _, file := range []string{
		"internal/areas/saved_http.go",
		"internal/areas/replace_http.go",
		"internal/areas/repair_http.go",
		"internal/areapublication/http.go",
		"internal/metadata/http.go",
		"internal/savedroutes/write_http.go",
		"internal/roads/http.go",
		"internal/delivery/grants.go",
		"internal/relations/handler.go",
		"internal/routingcontrols/http.go",
	} {
		parsed, err := parser.ParseFile(token.NewFileSet(), filepath.Join(root, file), nil, 0)
		if err != nil {
			t.Fatal(err)
		}
		found := 0
		// Inspect each function body on its own; nested literals are their own scope.
		var visit func(body *ast.BlockStmt)
		visit = func(body *ast.BlockStmt) {
			var readAt []token.Pos
			var resolvedAt []token.Pos
			resolvingHelpers := map[string]bool{}
			wrapped := map[token.Pos]bool{}
			ast.Inspect(body, func(n ast.Node) bool {
				switch n := n.(type) {
				case *ast.FuncLit:
					if n.Body != body {
						visit(n.Body)
					}
					return false
				case *ast.AssignStmt:
					// name := func(...) { ... resolve(r) ... } marks a resolving helper.
					if len(n.Lhs) == 1 && len(n.Rhs) == 1 {
						if lit, ok := n.Rhs[0].(*ast.FuncLit); ok && callsAny(lit.Body, resolves) {
							if id, ok := n.Lhs[0].(*ast.Ident); ok {
								resolvingHelpers[id.Name] = true
							}
						}
					}
				case *ast.CallExpr:
					name := callName(n)
					if resolvingHelpers[name] {
						for _, arg := range n.Args {
							if inner, ok := arg.(*ast.CallExpr); ok {
								wrapped[inner.Pos()] = true
							}
						}
					}
					if reads[name] {
						readAt = append(readAt, n.Pos())
					}
					if resolves[name] {
						resolvedAt = append(resolvedAt, n.Pos())
					}
				}
				return true
			})
			for _, read := range readAt {
				found++
				if wrapped[read] {
					continue
				}
				// Covered when a resolve follows this read, or when an earlier read
				// already had a resolve after it (a re-decode of the buffered body).
				covered := false
				for _, resolve := range resolvedAt {
					covered = covered || resolve > read
					for _, earlier := range readAt {
						covered = covered || earlier < resolve && resolve < read
					}
				}
				if !covered {
					t.Errorf("%s: a body read has no identity resolve after it in the same function", file)
				}
			}
		}
		for _, decl := range parsed.Decls {
			if fn, ok := decl.(*ast.FuncDecl); ok && fn.Body != nil {
				visit(fn.Body)
			}
		}
		if found == 0 {
			t.Errorf("%s: no body read found; update this list with the domain's current reader", file)
		}
	}
}

func callName(call *ast.CallExpr) string {
	switch fn := call.Fun.(type) {
	case *ast.Ident:
		return fn.Name
	case *ast.SelectorExpr:
		return fn.Sel.Name
	}
	return ""
}

func callsAny(body *ast.BlockStmt, names map[string]bool) bool {
	found := false
	ast.Inspect(body, func(n ast.Node) bool {
		if call, ok := n.(*ast.CallExpr); ok && names[callName(call)] {
			found = true
		}
		return !found
	})
	return found
}
