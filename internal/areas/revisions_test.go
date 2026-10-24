package areas

import "testing"

func TestResourceBoundStrongRevisionTags(t *testing.T) {
	const id = "10000000-0000-4000-8000-000000000001"
	for _, n := range []int64{1, 2, 9223372036854775807} {
		x := RevisionInfo{ID: id, Revision: n}
		got, e := ParseETag(id, x.ETag())
		if e != nil || got != n {
			t.Fatal(got, e)
		}
	}
	for _, tag := range []string{`*`, `W/"area:` + id + `:1"`, `"area:20000000-0000-4000-8000-000000000001:1"`, `"area:` + id + `:01"`, `"area:` + id + `:0"`, `"area:` + id + `:9223372036854775808"`, `"area:` + id + `:1", "area:` + id + `:2"`} {
		if _, e := ParseETag(id, tag); e == nil {
			t.Fatal("accepted", tag)
		}
	}
	if _, e := ParseETag(id, ""); e == nil {
		t.Fatal("missing precondition accepted")
	}
}
