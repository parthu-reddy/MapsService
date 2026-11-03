package postalgraph

import (
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestBudgetAndArguments(t *testing.T) {
	for _, v := range [][3]int{{CodeLimit - 1, 1, 0}, {CodeLimit, 1, 0}, {1, VertexLimit - 1, 0}, {1, VertexLimit, 0}, {1, 1, PairLimit - 1}, {1, 1, PairLimit}} {
		if budget(v[0], v[1], v[2]) != nil {
			t.Fatal(v)
		}
	}
	for _, v := range [][3]int{{CodeLimit + 1, 1, 0}, {1, VertexLimit + 1, 0}, {1, 1, PairLimit + 1}} {
		if budget(v[0], v[1], v[2]) != Issue("TOO_COMPLEX") {
			t.Fatal(v)
		}
	}
	if _, err := Build(context.Background(), nil, "invalid"); err != Issue("INVALID_ARGUMENT") {
		t.Fatal(err)
	}
}

func TestAcceptedSourceDocumentAndReleaseBinding(t *testing.T) {
	root, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	a := SourceAcceptance{Release: "00000000-0000-4000-8000-000000000001", DecisionSHA256: strings.Repeat("a", 64), BoundarySHA256: strings.Repeat("b", 64), DirectorySHA256: strings.Repeat("c", 64), CoverageSHA256: strings.Repeat("d", 64)}
	raw, _ := json.Marshal(a)
	path := filepath.Join(root, "decision.json")
	if os.WriteFile(path, raw, 0600) != nil {
		t.Fatal("write")
	}
	got, err := ReadAcceptance(path, a.Release)
	if err != nil || got != a {
		t.Fatal(got, err)
	}
	if _, err = ReadAcceptance(path, "00000000-0000-4000-8000-000000000002"); err == nil {
		t.Fatal("wrong release accepted")
	}
	for _, bad := range []string{`{}`, string(raw) + `{}`, strings.Replace(string(raw), `"release_id":`, `"unknown":`, 1), strings.Replace(string(raw), `"decision_sha256":`, `"release_id":"duplicate","decision_sha256":`, 1), strings.Replace(string(raw), strings.Repeat("b", 64), "bad", 1), strings.Repeat(" ", 4097)} {
		_ = os.WriteFile(path, []byte(bad), 0600)
		if _, err = ReadAcceptance(path, a.Release); err == nil {
			t.Fatal("ambiguous or changed acceptance accepted")
		}
	}
	_ = os.WriteFile(path, raw, 0600)
	alias := filepath.Join(root, "alias")
	if os.Symlink(path, alias) != nil {
		t.Fatal("symlink")
	}
	if _, err = ReadAcceptance(alias, a.Release); err == nil {
		t.Fatal("symlink accepted")
	}
	a.DecisionSHA256 = ""
	if _, err = BuildAccepted(context.Background(), nil, a.Release, a); err != Issue("SOURCE_ACCEPTANCE_INVALID") {
		t.Fatal(err)
	}
}
