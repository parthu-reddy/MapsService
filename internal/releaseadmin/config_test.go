package releaseadmin

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestReleaseAdminConfigurationNamesTheArtifactModeExplicitly(t *testing.T) {
	root, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	path := filepath.Join(root, "release-admin.json")
	write := func(s string) {
		t.Helper()
		if os.WriteFile(path, []byte(s), 0600) != nil {
			t.Fatal("fixture")
		}
	}
	for _, mode := range []string{"true", "false"} {
		write(`{"version":1,"database_file":"` + filepath.Join(root, "dsn") + `","synthetic_artifacts":` + mode + `,"public_url":"https://maps.example/"}`)
		c, err := Load(path)
		if err != nil || c.SyntheticArtifacts == nil || *c.SyntheticArtifacts != (mode == "true") {
			t.Fatalf("explicit synthetic_artifacts=%s refused or misread", mode)
		}
	}
	valid := `{"version":1,"database_file":"` + filepath.Join(root, "dsn") + `","synthetic_artifacts":true,"public_url":"https://maps.example/"}`
	for _, bad := range []string{
		`{"version":1,"database_file":"` + filepath.Join(root, "dsn") + `","public_url":"https://maps.example/"}`,
		strings.Replace(valid, `,"public_url":"https://maps.example/"`, ``, 1),
		strings.Replace(valid, `"https://maps.example/"`, `"https://maps.example"`, 1),
		strings.Replace(valid, `"https://maps.example/"`, `"https://maps.example/?release=x"`, 1),
		strings.Replace(valid, `"https://maps.example/"`, `"https://user:pass@maps.example/"`, 1),
		strings.Replace(valid, `"https://maps.example/"`, `"https://maps.example/a/../"`, 1),
		strings.Replace(valid, `"https://maps.example/"`, `"ftp://maps.example/"`, 1),
		strings.Replace(valid, `"synthetic_artifacts":true`, `"synthetic_artifacts":null`, 1),
		strings.Replace(valid, `"version":1`, `"version":2`, 1),
		strings.Replace(valid, `"version":1`, `"version":1,"version":1`, 1),
		strings.Replace(valid, `"database_file":"`, `"database_file":"relative/`, 1),
		strings.Replace(valid, `"synthetic_artifacts":true`, `"synthetic_artifacts":true,"artifact_directory":"/srv"`, 1),
	} {
		write(bad)
		if _, err := Load(path); err == nil {
			t.Fatalf("invalid release administration configuration admitted: %s", bad)
		}
	}
}
