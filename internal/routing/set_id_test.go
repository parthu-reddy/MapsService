package routing

import (
	"go/ast"
	"go/parser"
	"go/token"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/routinggraph"
)

func TestSetIDIgnoresComputationTimeAndSaveToken(t *testing.T) {
	set := func(route, computed, token string) DirectionSet {
		return DirectionSet{Routes: []routinggraph.Direction{{ProfileRoute: routinggraph.ProfileRoute{Route: routinggraph.Route{ID: route, ComputedAt: computed}}}}, CoverageSnapshot: "c",
			CoverageSourceRelease: "s", ProfileGate: "g", SaveSelection: token}
	}
	first := SetID(set("sha256:a", "2026-12-13T05:00:00Z", "t1"))
	if !strings.HasPrefix(first, "sha256:") || len(first) != 71 {
		t.Fatalf("id shape %q", first)
	}
	if again := SetID(set("sha256:a", "2026-12-13T05:00:01.5Z", "t2")); again != first {
		t.Fatalf("same answer at another time got another id: %s %s", first, again)
	}
	other := set("sha256:a", "x", "")
	for name, change := range map[string]func(*DirectionSet){
		"route":    func(s *DirectionSet) { s.Routes[0].ID = "sha256:b" },
		"coverage": func(s *DirectionSet) { s.CoverageSnapshot = "c2" },
		"source":   func(s *DirectionSet) { s.CoverageSourceRelease = "s2" },
		"gate":     func(s *DirectionSet) { s.ProfileGate = "g2" },
	} {
		changed := other
		changed.Routes = append([]routinggraph.Direction(nil), other.Routes...)
		change(&changed)
		if SetID(changed) == first {
			t.Fatalf("%s change kept the id", name)
		}
	}
}

// Every package that builds a DirectionSet names it with SetID, so no producer hashes the computation time again.
func TestEveryDirectionSetProducerUsesSetID(t *testing.T) {
	files, _ := filepath.Glob("../*/*.go")
	producers := 0
	for _, path := range files {
		if strings.HasSuffix(path, "_test.go") {
			continue
		}
		raw, err := os.ReadFile(path)
		if err != nil {
			t.Fatal(err)
		}
		file, err := parser.ParseFile(token.NewFileSet(), path, raw, 0)
		if err != nil {
			t.Fatal(err)
		}
		builds, named := false, false
		ast.Inspect(file, func(n ast.Node) bool {
			switch n := n.(type) {
			case *ast.CompositeLit:
				if name := typeName(n.Type); name == "DirectionSet" {
					builds = true
				}
			case *ast.AssignStmt:
				for _, lhs := range n.Lhs {
					if sel, ok := lhs.(*ast.SelectorExpr); ok && sel.Sel.Name == "ID" {
						if call, ok := n.Rhs[0].(*ast.CallExpr); ok && typeName(call.Fun) == "SetID" {
							named = true
						}
					}
				}
			}
			return true
		})
		if builds {
			producers++
			if !named {
				t.Errorf("%s builds a DirectionSet without SetID", path)
			}
		}
	}
	if producers < 3 {
		t.Fatalf("found %d DirectionSet producers, want at least 3", producers)
	}
}

func typeName(e ast.Expr) string {
	switch e := e.(type) {
	case *ast.Ident:
		return e.Name
	case *ast.SelectorExpr:
		return e.Sel.Name
	}
	return ""
}
