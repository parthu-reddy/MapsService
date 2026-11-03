package canary

import (
	"io"
	"net/http"
	"strings"
	"testing"
)

func TestEveryCorrectnessBreachVetoesHealthyStatus(t *testing.T) {
	for _, c := range []struct {
		body, release string
		want          bool
	}{{`{"path":[1,2],"public":true}`, "current", true}, {`{"path":[1,3],"public":true}`, "current", false}, {`{"path":[1,2],"public":true,"private":"canary"}`, "current", false}, {`{"path":[1,2],"public":true}`, "old", false}, {`{`, "current", false}} {
		r := &http.Response{StatusCode: 200, Header: http.Header{"X-Maps-Release": []string{c.release}}, Body: io.NopCloser(strings.NewReader(c.body))}
		if got := ExactJSON(r, Expectation{"current", []byte(`{"path":[1,2],"public":true}`)}); got.Eligible != c.want {
			t.Fatal(got, c)
		}
	}
}
