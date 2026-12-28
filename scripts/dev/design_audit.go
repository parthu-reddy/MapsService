//go:build ignore

// Counts what config/design-budget.json limits, as one JSON object: functions over a complexity, and functions whose
// bodies are identical. A function is named by folder, receiver and name, never by line, so moving code inside a
// package changes nothing. Run from the repository root: go run scripts/dev/design_audit.go [folder...]
package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"go/ast"
	"go/parser"
	"go/printer"
	"go/token"
	"io/fs"
	"os"
	"path/filepath"
	"sort"
	"strings"
)

type function struct {
	Complexity int    `json:"complexity"`
	Lines      int    `json:"lines"`
	Where      string `json:"where"`
	name       string
}

// named is "folder Receiver.Function". A name that a package declares more than once (init, or one per platform) is one
// name: the budget holds its largest.
func named(path string, fn *ast.FuncDecl) string {
	receiver := ""
	if fn.Recv != nil && len(fn.Recv.List) == 1 {
		kind := fn.Recv.List[0].Type
		if star, ok := kind.(*ast.StarExpr); ok {
			kind = star.X
		}
		switch generic := kind.(type) {
		case *ast.IndexExpr:
			kind = generic.X
		case *ast.IndexListExpr:
			kind = generic.X
		}
		if id, ok := kind.(*ast.Ident); ok {
			receiver = id.Name + "."
		}
	}
	return filepath.ToSlash(filepath.Dir(path)) + " " + receiver + fn.Name.Name
}

func complexity(body ast.Node) int {
	n := 1
	ast.Inspect(body, func(x ast.Node) bool {
		switch y := x.(type) {
		case *ast.IfStmt, *ast.ForStmt, *ast.RangeStmt, *ast.CaseClause, *ast.CommClause:
			n++
		case *ast.BinaryExpr:
			if y.Op == token.LAND || y.Op == token.LOR {
				n++
			}
		}
		return true
	})
	return n
}

func main() {
	set, all, bodies := token.NewFileSet(), []function{}, map[string][]string{}
	roots := os.Args[1:]
	if len(roots) == 0 {
		roots = []string{"internal", "cmd", "proxy"}
	}
	for _, root := range roots {
		err := filepath.WalkDir(root, func(path string, d fs.DirEntry, err error) error {
			if err != nil || d.IsDir() || !strings.HasSuffix(path, ".go") || strings.HasSuffix(path, "_test.go") || strings.HasSuffix(path, ".pb.go") {
				return err
			}
			file, err := parser.ParseFile(set, path, nil, 0)
			if err != nil {
				return err
			}
			for _, d := range file.Decls {
				fn, ok := d.(*ast.FuncDecl)
				if !ok || fn.Body == nil {
					continue
				}
				from, to := set.Position(fn.Pos()), set.Position(fn.End())
				where := fmt.Sprintf("%s:%d %s", path, from.Line, fn.Name.Name)
				all = append(all, function{complexity(fn.Body), to.Line - from.Line + 1, where, named(path, fn)})
				// A fresh file set drops positions, so only the code itself is compared.
				var text bytes.Buffer
				if err := printer.Fprint(&text, token.NewFileSet(), fn.Body); err != nil {
					return err
				}
				if to.Line-from.Line >= 3 || text.Len() > 90 {
					bodies[text.String()] = append(bodies[text.String()], named(path, fn))
				}
			}
			return nil
		})
		if err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
	}
	sort.Slice(all, func(a, b int) bool { return all[a].Complexity > all[b].Complexity })
	over := func(limit int) (n int) {
		for _, f := range all {
			if f.Complexity > limit {
				n++
			}
		}
		return n
	}
	same := [][]string{}
	for _, where := range bodies {
		if len(where) > 1 {
			sort.Strings(where)
			same = append(same, where)
		}
	}
	sort.Slice(same, func(a, b int) bool { return strings.Join(same[a], "\n") < strings.Join(same[b], "\n") })
	complex := map[string]int{}
	for _, f := range all {
		if f.Complexity > 30 {
			complex[f.name] = max(complex[f.name], f.Complexity)
		}
	}
	out := json.NewEncoder(os.Stdout)
	out.SetEscapeHTML(false)
	out.SetIndent("", " ")
	_ = out.Encode(map[string]any{"functions": len(all), "over_30": over(30), "over_60": over(60), "worst": all[:min(20, len(all))], "complex": complex, "identical_groups": len(same), "identical": same})
}
