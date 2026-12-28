//go:build ignore

// Counts what the plan's design budget limits, as one JSON object: functions over a complexity, and functions whose
// bodies are identical. Run from the repository root: go run docs/implementation-plan/QualityAndHardening/tools/analyse_go.go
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
	for _, root := range []string{"internal", "cmd", "proxy"} {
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
				all = append(all, function{complexity(fn.Body), to.Line - from.Line + 1, where})
				// A fresh file set drops positions, so only the code itself is compared.
				var text bytes.Buffer
				if err := printer.Fprint(&text, token.NewFileSet(), fn.Body); err != nil {
					return err
				}
				if to.Line-from.Line >= 3 || text.Len() > 90 {
					bodies[text.String()] = append(bodies[text.String()], where)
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
			same = append(same, where)
		}
	}
	sort.Slice(same, func(a, b int) bool { return same[a][0] < same[b][0] })
	out := json.NewEncoder(os.Stdout)
	out.SetEscapeHTML(false)
	out.SetIndent("", " ")
	_ = out.Encode(map[string]any{"functions": len(all), "over_30": over(30), "over_60": over(60), "worst": all[:20], "identical_groups": len(same), "identical": same})
}
