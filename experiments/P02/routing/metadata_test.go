package routing

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
)

func sampleRecord(attributes string) Record {
	return Record{ID: "record-a", SubjectKind: "saved_route", SubjectID: "route-a", SubjectRevision: "path-v1", Attributes: json.RawMessage(attributes), Publication: "private_draft"}
}
func expectMetadataError(t *testing.T, e error, code string, status int) {
	t.Helper()
	var v *MetadataError
	if !errors.As(e, &v) || v.Code != code || v.HTTPStatus != status {
		t.Fatalf("got %v, want %d %s", e, status, code)
	}
}
func TestArbitraryMetadataPersistsTypesNullUnicodeAndScope(t *testing.T) {
	dir := t.TempDir()
	store, e := OpenStore(dir)
	if e != nil {
		t.Fatal(e)
	}
	record := sampleRecord(`{"inspector":"optional","surface":{"condition":"good","verified":true},"score":1.5,"nullable":null,"array":[1,"two",false],"ಕನ್ನಡ":"हिन्दी","costing":"descriptive","exclude_polygons":"descriptive","role":"descriptive","url":"https://never-fetch.invalid/"}`)
	if e = store.Put(record); e != nil {
		t.Fatal(e)
	}
	reopened, e := OpenStore(dir)
	if e != nil {
		t.Fatal(e)
	}
	actual, e := reopened.Get(record.ID)
	if e != nil {
		t.Fatal(e)
	}
	if string(actual.Attributes) != string(record.Attributes) || actual.SubjectID != record.SubjectID || actual.SubjectRevision != record.SubjectRevision || actual.Publication != "private_draft" {
		t.Fatal("Values or subject changed", actual)
	}
	var values map[string]any
	d := json.NewDecoder(strings.NewReader(string(actual.Attributes)))
	d.UseNumber()
	_ = d.Decode(&values)
	if values["nullable"] != nil || values["score"].(json.Number).String() != "1.5" || values["ಕನ್ನಡ"] != "हिन्दी" {
		t.Fatal(values)
	}
	if e = store.Put(record); e != nil {
		t.Fatal(e)
	}
	conflict := record
	conflict.SubjectRevision = "path-v2"
	if !errors.Is(store.Put(conflict), ErrConflict) {
		t.Fatal("Identity overwritten")
	}
	if v, e := store.Get(record.ID); e != nil || v.SubjectRevision != "path-v1" {
		t.Fatal("Original revision lost")
	}
}
func TestMetadataBoundaryBudgets(t *testing.T) {
	for _, n := range []int{63, 64, 65} {
		m := map[string]bool{}
		for i := 0; i < n; i++ {
			m[fmt.Sprint(i)] = true
		}
		raw, _ := json.Marshal(m)
		e := ValidateRecord(sampleRecord(string(raw)))
		if n <= 64 && e != nil {
			t.Fatal(e)
		}
		if n == 65 {
			expectMetadataError(t, e, "TOO_COMPLEX", 422)
		}
	}
	for _, n := range []int{1023, 1024, 1025} {
		values := make([]bool, n)
		raw, _ := json.Marshal(map[string]any{"array": values})
		e := ValidateRecord(sampleRecord(string(raw)))
		if n <= 1024 && e != nil {
			t.Fatal(e)
		}
		if n == 1025 {
			expectMetadataError(t, e, "TOO_COMPLEX", 422)
		}
	}
	for _, depth := range []int{7, 8, 9} {
		value := "true"
		for i := 0; i < depth; i++ {
			value = `{"nested":` + value + `}`
		}
		e := ValidateRecord(sampleRecord(`{"value":` + value + `}`))
		if depth <= 8 && e != nil {
			t.Fatal(e)
		}
		if depth == 9 {
			expectMetadataError(t, e, "TOO_COMPLEX", 422)
		}
	}
	for _, n := range []int{16383, 16384, 16385} {
		text := strings.Repeat("ಕ", n/3) + strings.Repeat("x", n%3)
		for _, key := range []bool{false, true} {
			m := map[string]string{"text": text}
			if key {
				m = map[string]string{text: "value"}
			}
			raw, _ := json.Marshal(m)
			e := ValidateRecord(sampleRecord(string(raw)))
			if n <= 16384 && e != nil {
				t.Fatal(e)
			}
			if n == 16385 {
				expectMetadataError(t, e, "TOO_COMPLEX", 422)
			}
		}
	}
	// Keep every individual string under its own limit while varying whole bytes.
	for _, size := range []int{65535, 65536, 65537} {
		m := map[string]string{"a": strings.Repeat("a", 16384), "b": strings.Repeat("b", 16384), "c": strings.Repeat("c", 16384), "d": ""}
		raw, _ := json.Marshal(m)
		record := sampleRecord(string(raw))
		base, _ := json.Marshal(record)
		m["d"] = strings.Repeat("d", size-len(base))
		raw, _ = json.Marshal(m)
		record.Attributes = raw
		encoded, _ := json.Marshal(record)
		if len(encoded) != size {
			t.Fatal("Incorrect independent byte fixture")
		}
		e := ValidateRecord(record)
		if size <= 65536 && e != nil {
			t.Fatal(e)
		}
		if size == 65537 {
			expectMetadataError(t, e, "PAYLOAD_TOO_LARGE", 413)
		}
	}
}
func TestExactNumericAdmissionBeforeConversion(t *testing.T) {
	for _, value := range []string{"9007199254740992", "-9007199254740993", "9007199254740993.0", "9.007199254740993e15", "90071992547409930e-1", "1e309", "-1e309", "1.7976931348623158e308", "1e999999999999999999999999999"} {
		expectMetadataError(t, ValidateRecord(sampleRecord(`{"n":`+value+`}`)), "UNSAFE_NUMBER", 422)
	}
	for _, value := range []string{"9007199254740991", "-9007199254740991", "9007199254740991.1", "1.5", "-0", "0e999999999999999999999999999", "1e-99999999999999999999999", "1e-309", `"9007199254740993"`} {
		if e := ValidateRecord(sampleRecord(`{"n":` + value + `}`)); e != nil {
			t.Fatal(value, e)
		}
	}
}
func TestMalformedUnicodeDuplicateAndEnvelopeReject(t *testing.T) {
	for _, raw := range []string{`{"a":1,"a":2}`, `{"a":1,"\u0061":2}`, `{"n":NaN}`, `{"n":Infinity}`, `{"text":"\ud800"}`, `{"text":"\udc00"}`, `{"a":true} {"b":false}`, `[]`, `{"a":`} {
		expectMetadataError(t, ValidateRecord(sampleRecord(raw)), "MALFORMED_REQUEST", 400)
	}
	for _, raw := range []string{`{"text":"\ud83d\ude00"}`, `{"text":"\\ud800"}`, `{"text":"�"}`} {
		if e := ValidateRecord(sampleRecord(raw)); e != nil {
			t.Fatal(e)
		}
	}
	bad := sampleRecord(`{}`)
	bad.Attributes = []byte{'{', '"', 'x', '"', ':', '"', 0xff, '"', '}'}
	expectMetadataError(t, ValidateRecord(bad), "MALFORMED_REQUEST", 400)
	for _, mutate := range []func(*Record){func(r *Record) { r.ID = "../escape" }, func(r *Record) { r.SubjectID = "" }, func(r *Record) { r.SubjectRevision = "" }, func(r *Record) { r.SubjectKind = "contractor_only" }, func(r *Record) { r.Publication = "public" }, func(r *Record) { r.Binding = &SectionBinding{} }} {
		bad := sampleRecord(`{}`)
		mutate(&bad)
		expectMetadataError(t, ValidateRecord(bad), "MALFORMED_REQUEST", 400)
	}
}
func TestConcurrentImmutableStoreAndSymlinkDenial(t *testing.T) {
	dir := t.TempDir()
	store, _ := OpenStore(dir)
	var wg sync.WaitGroup
	failures := make(chan error, 8)
	for i := 0; i < 8; i++ {
		wg.Add(1)
		go func() { defer wg.Done(); failures <- store.Put(sampleRecord(`{"synthetic":true}`)) }()
	}
	wg.Wait()
	close(failures)
	for e := range failures {
		if e != nil {
			t.Fatal(e)
		}
	}
	files, _ := os.ReadDir(dir)
	if len(files) != 1 {
		t.Fatal("Partial files or duplicates retained", files)
	}
	outside := filepath.Join(t.TempDir(), "outside.json")
	_ = os.WriteFile(outside, []byte(`{"secret":"synthetic"}`), 0600)
	_ = os.Symlink(outside, filepath.Join(dir, "link.json"))
	if _, e := store.Get("link"); e == nil {
		t.Fatal("Followed symlink")
	}
	if _, e := store.Get("../outside"); e == nil {
		t.Fatal("Path traversal accepted")
	}
}
func sampleWalk() Walk {
	return Walk{Graph: testGraph, BindingStatus: "requires_review", Edges: []Edge{{Sequence: 0, Graph: testGraph, ID: "101", WayID: "1", Forward: true, From: .1, To: .9, Metres: 100}}}
}
func sectionRecord() Record {
	r := sampleRecord(`{"inspection":{"passed":true},"anything":["x",null]}`)
	r.SubjectKind = "road_section"
	r.SubjectID = "section-a"
	r.SubjectRevision = "section-v1"
	r.Binding = &SectionBinding{Graph: testGraph, EdgeID: "101", Forward: true, From: .25, To: .75}
	return r
}
func TestDirectedIntervalEnrichmentRejectsScopeExpansion(t *testing.T) {
	for _, c := range []struct {
		name             string
		from, to         float64
		edge             string
		forward          bool
		count            int
		wantFrom, wantTo float64
	}{{"cross", .1, .9, "101", true, 1, .25, .75}, {"partial", .5, .9, "101", true, 1, .5, .75}, {"endpoint_only", .75, .9, "101", true, 0, 0, 0}, {"miss", .8, .9, "101", true, 0, 0, 0}, {"other_carriageway", .1, .9, "102", true, 0, 0, 0}, {"reverse", .1, .9, "103", false, 0, 0, 0}} {
		t.Run(c.name, func(t *testing.T) {
			w := sampleWalk()
			w.Edges[0].From = c.from
			w.Edges[0].To = c.to
			w.Edges[0].ID = c.edge
			w.Edges[0].Forward = c.forward
			s, e := VerifySelection(w, testGraph, []DirectedIdentity{{c.edge, c.forward}})
			if e != nil {
				t.Fatal(e)
			}
			out, e := Enrich(s, testGraph, []Record{sectionRecord()})
			if e != nil || len(out) != c.count {
				t.Fatal(out, e)
			}
			if c.count > 0 && (out[0].From != c.wantFrom || out[0].To != c.wantTo) {
				t.Fatal("Expanded interval", out)
			}
		})
	}
	w := sampleWalk()
	w.Edges = append(w.Edges, w.Edges[0])
	w.Edges[1].Sequence = 1
	s, e := VerifySelection(w, testGraph, []DirectedIdentity{{"101", true}, {"101", true}})
	if e != nil {
		t.Fatal(e)
	}
	out, e := Enrich(s, testGraph, []Record{sectionRecord()})
	if e != nil || len(out) != 2 || out[0].Sequence == out[1].Sequence {
		t.Fatal("Repeated traversal collapsed")
	}
}
func TestAmbiguousMismatchedAndZeroSelectionsCannotBind(t *testing.T) {
	w := sampleWalk()
	w.BindingStatus = "ambiguous"
	if _, e := VerifySelection(w, testGraph, []DirectedIdentity{{"101", true}}); !errors.Is(e, ErrAmbiguous) {
		t.Fatal(e)
	}
	w = sampleWalk()
	other := "sha256:" + strings.Repeat("b", 64)
	if _, e := VerifySelection(w, other, []DirectedIdentity{{"101", true}}); !errors.Is(e, ErrGraph) {
		t.Fatal(e)
	}
	if _, e := Enrich(Selection{}, testGraph, []Record{sectionRecord()}); e == nil {
		t.Fatal("Zero selection bound records")
	}
	s, _ := VerifySelection(w, testGraph, []DirectedIdentity{{"101", true}})
	if _, e := Enrich(s, other, []Record{sectionRecord()}); !errors.Is(e, ErrGraph) {
		t.Fatal(e)
	}
	r := sectionRecord()
	r.Binding.Graph = other
	if _, e := Enrich(s, testGraph, []Record{r}); !errors.Is(e, ErrGraph) {
		t.Fatal(e)
	}
	if _, e := VerifySelection(w, testGraph, []DirectedIdentity{{"other", true}}); e == nil {
		t.Fatal("Unexpected edge accepted")
	}
	w.Edges[0].Sequence = 2
	if _, e := VerifySelection(w, testGraph, []DirectedIdentity{{"101", true}}); e == nil {
		t.Fatal("Sequence gap accepted")
	}
}
func TestSavedRouteMetadataUsesSelectedImmutablePath(t *testing.T) {
	r := sampleRecord(`{"freeform":"route only"}`)
	records := []Record{r, sectionRecord()}
	if len(ForSavedPath("route-a", "path-v1", records)) != 1 || len(ForSavedPath("route-b", "path-v1", records)) != 0 || len(ForSavedPath("route-a", "path-v2", records)) != 0 {
		t.Fatal("Same endpoints/revised path inherited note")
	}
}
