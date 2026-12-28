package metadata

import (
	"errors"
	"mapsservice.local/maps/internal/access"
	"strings"
	"testing"
	"time"
)

func TestMetadataEffectiveBoundaryAndExactTags(t *testing.T) {
	d := mustRecord(t, strings.TrimSuffix(record(`{"unknown":null,"false":false,"zero":0}`), "}")+`,"valid_from":"2026-10-21T00:00:00.000000001Z","valid_to":"2026-10-22T00:00:00Z"}`)
	for _, c := range []struct {
		at   string
		want bool
	}{{"2026-10-21T00:00:00Z", false}, {"2026-10-21T00:00:00.000000001Z", true}, {"2026-10-21T23:59:59.999999999Z", true}, {"2026-10-22T00:00:00Z", false}} {
		at, _ := time.Parse(time.RFC3339Nano, c.at)
		if d.Effective(at) != c.want {
			t.Fatal(c)
		}
	}
	id := "00000000-0000-4000-8000-000000000101"
	tag := ETag(id, 7)
	if n, e := ParseETag(id, tag); e != nil || n != 7 {
		t.Fatal(n, e)
	}
	for _, bad := range []string{"", `*`, `W/` + tag, tag + "," + tag, ETag(id, 0), strings.Replace(tag, ":7", ":07", 1), ETag("other", 7)} {
		_, e := ParseETag(id, bad)
		if bad == "" {
			if !errors.Is(e, access.ErrPreconditionRequired) {
				t.Fatal(e)
			}
		} else if e == nil {
			t.Fatal(bad)
		}
	}
	for _, r := range []string{"", " ", strings.Repeat("x", 1025), "x\x00y", string([]byte{255})} {
		if access.ValidReason(r) {
			t.Fatal("invalid reason")
		}
	}
	if !access.ValidReason("Corrected inspection date ಕನ್ನಡ") {
		t.Fatal("valid reason")
	}
}
