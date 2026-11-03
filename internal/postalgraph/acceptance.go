package postalgraph

import (
	"bytes"
	"encoding/json"
	"io"
	"os"
	"path/filepath"
	"regexp"
)

// SourceAcceptance binds the operator's decision to one explicit release and
// all three source roles. The decision digest is provenance, not a permission
// token: building still requires the separately provisioned maps_migrator role.
type SourceAcceptance struct {
	Release         string `json:"release_id"`
	DecisionSHA256  string `json:"decision_sha256"`
	BoundarySHA256  string `json:"boundary_sha256"`
	DirectorySHA256 string `json:"directory_sha256"`
	CoverageSHA256  string `json:"coverage_sha256"`
}

var sourceDigest = regexp.MustCompile(`^[0-9a-f]{64}$`)

func (a SourceAcceptance) valid(release string) bool {
	if !ValidRelease(release) || a.Release != release {
		return false
	}
	for _, value := range []string{a.DecisionSHA256, a.BoundarySHA256, a.DirectorySHA256, a.CoverageSHA256} {
		if !sourceDigest.MatchString(value) {
			return false
		}
	}
	return true
}

// ReadAcceptance refuses aliases, unbounded documents and ambiguous JSON.
func ReadAcceptance(path, release string) (SourceAcceptance, error) {
	var a SourceAcceptance
	fail := func() (SourceAcceptance, error) { return a, Issue("SOURCE_ACCEPTANCE_INVALID") }
	resolved, err := filepath.EvalSymlinks(path)
	if err != nil || !filepath.IsAbs(path) || filepath.Clean(path) != path || resolved != path {
		return fail()
	}
	f, err := os.Open(path)
	if err != nil {
		return fail()
	}
	defer f.Close()
	info, err := f.Stat()
	if err != nil || !info.Mode().IsRegular() || info.Size() > 4096 {
		return fail()
	}
	raw, err := io.ReadAll(io.LimitReader(f, 4097))
	if err != nil || len(raw) > 4096 {
		return fail()
	}
	// Decode the exact field inventory first so duplicate keys cannot be hidden.
	d := json.NewDecoder(bytes.NewReader(raw))
	token, err := d.Token()
	if err != nil || token != json.Delim('{') {
		return fail()
	}
	seen := map[string]bool{}
	for d.More() {
		key, err := d.Token()
		if err != nil {
			return fail()
		}
		name, ok := key.(string)
		if !ok || seen[name] {
			return fail()
		}
		seen[name] = true
		var value string
		if d.Decode(&value) != nil {
			return fail()
		}
	}
	if _, err = d.Token(); err != nil {
		return fail()
	}
	var extra any
	if d.Decode(&extra) != io.EOF || len(seen) != 5 {
		return fail()
	}
	d = json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(&a) != nil || !a.valid(release) {
		return fail()
	}
	return a, nil
}
