package nationalrelease

import (
	"context"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"strings"
	"testing"
)

// searchOne turns the engine's answer of ten places into this API's, without a network between them.
func searchOne(t testing.TB) func() {
	rows := make([]string, 10)
	for i := range rows {
		rows[i] = fmt.Sprintf(`{"osm_type":"way","osm_id":%d,"lat":"17.42","lon":"78.34","category":"amenity","type":"school","name":"School %d","display_name":"School %d, Gachibowli, Hyderabad, India","address":{"suburb":"Gachibowli","city":"Hyderabad"}}`, i+1, i, i)
	}
	answer := "[" + strings.Join(rows, ",") + "]"
	g := &geocoder{engine: &url.URL{Scheme: "http", Host: "engine"}, client: &http.Client{Transport: roundTrip(func(*http.Request) (*http.Response, error) {
		return &http.Response{StatusCode: 200, Header: http.Header{"Content-Type": {"application/json"}}, Body: io.NopCloser(strings.NewReader(answer))}, nil
	})}}
	return func() {
		if page, err := g.Search(context.Background(), "school", "en", 10); err != nil || len(page.Features) != 10 {
			t.Fatal(len(page.Features), err)
		}
	}
}

func BenchmarkSearchAnswer(b *testing.B) {
	for search := searchOne(b); b.Loop(); {
		search()
	}
}

// Unlike time, the number of allocations does not depend on the machine. The limit is about 15 % above today's.
func TestSearchAnswerKeepsItsAllocations(t *testing.T) {
	if n := testing.AllocsPerRun(100, searchOne(t)); n > 380 {
		t.Fatalf("%.0f allocations", n)
	}
}
