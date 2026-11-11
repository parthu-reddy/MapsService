package relations

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"strings"
	"testing"
	"time"
)

const polygon = `{"type":"Polygon","coordinates":[[[77,12],[77.001,12],[77.001,12.001],[77,12.001],[77,12]]]}`

func request() Request {
	return Request{CRS: "EPSG:4326", Target: Shape{"target", json.RawMessage(polygon)}, Candidates: []Shape{{"other", json.RawMessage(polygon)}}, Limit: 1}
}
func wantIssue(t *testing.T, err error, status int, code string) {
	t.Helper()
	var issue *Issue
	if !errors.As(err, &issue) || issue.Status != status || issue.Code != code {
		t.Fatalf("want %d %s got %v", status, code, err)
	}
}

func TestStrictGeometryAndRequest(t *testing.T) {
	q := request()
	raw, _ := json.Marshal(q)
	if _, e := Decode(bytes.NewReader(raw)); e != nil {
		t.Fatal(e)
	}
	for _, c := range []struct {
		raw    string
		status int
		code   string
	}{
		{`{"type":"Polygon","coordinates":[[["77",12],[78,12],[78,13],["77",12]]]}`, 400, "MALFORMED_REQUEST"},
		{`{"type":"Polygon","coordinates":[[[1e309,12],[78,12],[78,13],[1e309,12]]]}`, 422, "UNSAFE_NUMBER"},
		{strings.Replace(polygon, "[77,12]", "[181,12]", -1), 422, "INVALID_GEOMETRY"},
		{strings.Replace(polygon, "[77,12]", "[77,12,0]", -1), 400, "MALFORMED_REQUEST"},
		{`{"type":"Polygon","coordinates":[]}`, 422, "INVALID_GEOMETRY"},
		{`{"type":"Point","coordinates":[77,12]}`, 400, "MALFORMED_REQUEST"},
		{strings.TrimSuffix(polygon, "}") + `,"crs":{"name":"EPSG:3857"}}`, 400, "MALFORMED_REQUEST"},
	} {
		t.Run(c.code+c.raw[:min(24, len(c.raw))], func(t *testing.T) { b := complexity{}; wantIssue(t, geometry([]byte(c.raw), &b), c.status, c.code) })
	}
	for _, bad := range []string{string(raw) + ` {}`, `{"actor":{"id":"admin"}}`, `null`} {
		_, e := Decode(strings.NewReader(bad))
		if e == nil {
			t.Fatal("bad envelope accepted")
		}
	}
	q = request()
	q.CRS = "EPSG:3857"
	wantIssue(t, q.validate(), 400, "UNSUPPORTED_CRS")
	q = request()
	q.Candidates[0].ID = "target"
	wantIssue(t, q.validate(), 400, "MALFORMED_REQUEST")
}
func TestInclusiveAdmissionBudgets(t *testing.T) {
	q := request()
	raw, _ := json.Marshal(q)
	for _, n := range []int{ByteLimit - 1, ByteLimit, ByteLimit + 1} {
		body := append(append([]byte{}, raw...), bytes.Repeat([]byte(" "), n-len(raw))...)
		_, err := Decode(bytes.NewReader(body))
		if n <= ByteLimit && err != nil {
			t.Fatal(n, err)
		}
		if n > ByteLimit {
			wantIssue(t, err, 413, "PAYLOAD_TOO_LARGE")
		}
	}
	for _, n := range []int{CandidateLimit - 1, CandidateLimit, CandidateLimit + 1} {
		q = request()
		q.Candidates = nil
		for i := 0; i < n; i++ {
			q.Candidates = append(q.Candidates, Shape{fmt.Sprintf("s%d", i), json.RawMessage(polygon)})
		}
		e := q.validate()
		if n <= CandidateLimit && e != nil {
			t.Fatal(e)
		}
		if n > CandidateLimit {
			wantIssue(t, e, 422, "TOO_COMPLEX")
		}
	}
	for _, c := range []struct {
		limit int
		field string
	}{{VertexLimit, "vertices"}, {PartLimit, "parts"}, {HoleLimit, "holes"}} {
		for _, n := range []int{c.limit - 1, c.limit, c.limit + 1} {
			b := complexity{}
			switch c.field {
			case "vertices":
				b.vertices = n
			case "parts":
				b.parts = n
			case "holes":
				b.holes = n
			}
			e := b.check()
			if n <= c.limit && e != nil {
				t.Fatal(e)
			}
			if n > c.limit {
				wantIssue(t, e, 422, "TOO_COMPLEX")
			}
		}
	}
}
func TestActorAndSourceAdmission(t *testing.T) {
	var a *Analyzer
	q := request()
	_, e := a.Analyze(context.Background(), Actor{}, q)
	wantIssue(t, e, 401, "AUTHENTICATION_REQUIRED")
	_, e = a.Analyze(context.Background(), Actor{"B", false}, q)
	wantIssue(t, e, 403, "FORBIDDEN")
	q.Candidates = nil
	q.Selection = &Selection{Source: "areas", Country: "IN", Codes: []string{"A-private"}}
	_, e = a.Analyze(context.Background(), Actor{"B", true}, q)
	wantIssue(t, e, 404, "SOURCE_UNAVAILABLE")
	q.Selection = &Selection{Source: "postal", Country: "IN", Release: "00000000-0000-4000-8000-000000000001", Boundary: "00000000-0000-4000-8000-000000000001"}
	wantIssue(t, q.validate(), 422, "TOO_COMPLEX")
	q.Selection.Codes = []string{"*"}
	wantIssue(t, q.validate(), 400, "MALFORMED_REQUEST")
}
func TestCursorIntegrity(t *testing.T) {
	a := &Analyzer{key: bytes.Repeat([]byte{1}, 32)}
	c := cursor{"request", 1, time.Now().Add(time.Minute).Unix()}
	token := a.seal(c)
	if n, e := a.open(token, "request"); e != nil || n != 1 {
		t.Fatal(n, e)
	}
	_, e := a.open(token, "another actor or geometry")
	wantIssue(t, e, 409, "RELEASE_MISMATCH")
	for _, bad := range []string{token + "a", "", a.seal(cursor{"request", 1, time.Now().Add(-time.Second).Unix()}), a.seal(cursor{"request", 0, c.Expires})} {
		_, e := a.open(bad, "request")
		wantIssue(t, e, 400, "INVALID_CURSOR")
	}
}

func TestPrivateSelectionIsDistinctBoundedAndCurrentOnly(t *testing.T){
 ref:=AreaReference{"00000000-0000-4000-8000-000000000001",1}
 other:=AreaReference{"00000000-0000-4000-8000-000000000002",2}
 q:=Request{CRS:"EPSG:4326",Private:&PrivateSelection{ref,[]AreaReference{other}},Limit:1}
 if err:=q.validate();err!=nil{t.Fatal("Valid private references refused",err)}
 var a *Analyzer
 _,err:=a.Analyze(context.Background(),Actor{"legacy",true},q);wantIssue(t,err,404,"SOURCE_UNAVAILABLE")
 for _,bad:=range []Request{
  {CRS:q.CRS,Private:q.Private,Target:request().Target,Limit:1},
  {CRS:q.CRS,Private:&PrivateSelection{ref,[]AreaReference{ref}},Limit:1},
  {CRS:q.CRS,Private:&PrivateSelection{ref,[]AreaReference{{other.ID,0}}},Limit:1},
  {CRS:q.CRS,Private:q.Private,Candidates:request().Candidates,Limit:1},
 }{if bad.validate()==nil{t.Fatal("Mixed or invalid private selection accepted")}}
 for _,n:=range []int{0,48,49}{
  q.Private=&PrivateSelection{Target:ref}
  for i:=0;i<n;i++{q.Private.Candidates=append(q.Private.Candidates,AreaReference{fmt.Sprintf("10000000-0000-4000-8000-%012d",i),1})}
  err=q.validate();if n==48&&err!=nil{t.Fatal(err)};if n!=48{wantIssue(t,err,422,"TOO_COMPLEX")}
 }
}
