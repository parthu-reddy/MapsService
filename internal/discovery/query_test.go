package discovery

import (
	"context"
	"errors"
	"net/http/httptest"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
)

func code(t *testing.T, e error, want string) {
	t.Helper()
	var i *Issue
	if !errors.As(e, &i) || i.Code != want {
		t.Fatalf("want %s got %v", want, e)
	}
}
func TestExactGrammarAndUTF8Budget(t *testing.T) {
	for _, c := range []struct {
		raw, kind, text string
		lon, lat        float64
	}{
		{" lonlat: +77.6, 12.98 ", "coordinate", "", 77.6, 12.98}, {"latlon:12.98,77.6", "coordinate", "", 77.6, 12.98}, {"lonlat:-180,-90", "coordinate", "", -180, -90}, {"lonlat:180,90", "coordinate", "", 180, 90},
		{" 012345 ", "pin", "012345", 0, 0}, {"pin:000001", "pin", "000001", 0, 0}, {"address: 7 Main Road, Town", "address", "7 Main Road, Town", 0, 0}, {"content:owned note", "content", "owned note", 0, 0}, {"ಪರೀಕ್ಷೆ", "place", "ಪರೀಕ್ಷೆ", 0, 0},
	} {
		p, e := Parse(c.raw)
		if e != nil || p.Kind != c.kind || p.Text != c.text || p.Lon != c.lon || p.Lat != c.lat {
			t.Fatalf("%q got %+v %v", c.raw, p, e)
		}
	}
	for _, c := range []struct{ q, code string }{{"77.6,12.98", "AMBIGUOUS_COORDINATES"}, {"12,77", "AMBIGUOUS_COORDINATES"}, {"lonlat:NaN,1", "INVALID_COORDINATES"}, {"lonlat:1e2,1", "INVALID_COORDINATES"}, {"lonlat:1,90.000000001", "INVALID_COORDINATES"}, {"latlon:77,190", "INVALID_COORDINATES"}, {"lonlat:1,2,3", "INVALID_COORDINATES"}, {"lon:1 lat:2", "INVALID_COORDINATES"}, {"pin:12345", "INVALID_PIN"}, {"1234567", "INVALID_PIN"}, {"", "INVALID_QUERY"}, {"line\nname", "INVALID_QUERY"}, {string([]byte{0xff}), "INVALID_QUERY"}} {
		_, e := Parse(c.q)
		code(t, e, c.code)
	}
	for _, n := range []int{127, 128} {
		if _, e := Parse(strings.Repeat("a", n)); e != nil {
			t.Fatal(e)
		}
	}
	_, e := Parse(strings.Repeat("a", 129))
	code(t, e, "TOO_COMPLEX")
	if _, e := Parse(strings.Repeat("é", 64)); e != nil {
		t.Fatal(e)
	}
	_, e = Parse(strings.Repeat("é", 65))
	code(t, e, "TOO_COMPLEX")
}
func TestPOIQueryAndCursorBinding(t *testing.T) {
	pool, e := pgxpool.New(context.Background(), "postgres://unused@localhost/maps?sslmode=disable")
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	s, e := New(pool, "00000000-0000-4000-8000-000000000001", "sha256:"+strings.Repeat("a", 64), []byte(strings.Repeat("k", 32)))
	if e != nil {
		t.Fatal(e)
	}
	q := POIQuery{Category: "amenity:cafe", Center: &[2]float64{77.6, 12.98}, Radius: 25000, Limit: 50}
	if e = q.validate(); e != nil {
		t.Fatal(e)
	}
	token, e := s.next(q, "osm:node:1")
	if e != nil {
		t.Fatal(e)
	}
	q.Cursor = *token
	a, e := s.after(q)
	if e != nil || a != "osm:node:1" {
		t.Fatal(a, e)
	}
	q.Radius = 24999
	_, e = s.after(q)
	code(t, e, "STALE_SEARCH_CONTEXT")
	q.Radius = 25000
	q.Cursor = (*token)[:len(*token)-3] + "xyz"
	_, e = s.after(q)
	code(t, e, "INVALID_CURSOR")
	q.Cursor = ""
	q.Cursor = *token
	now := time.Now()
	s.now = func() time.Time { return now.Add(6 * time.Minute) }
	_, e = s.after(q)
	code(t, e, "STALE_SEARCH_CONTEXT")
	s.now = time.Now
	q.Cursor = ""
	q.Radius = 25001
	code(t, q.validate(), "TOO_COMPLEX")
	q.Radius = 25000
	q.Limit = 51
	code(t, q.validate(), "TOO_COMPLEX")
	q.Limit = 1
	q.BBox = &[4]float64{77, 12, 78, 13}
	code(t, q.validate(), "INVALID_POI_QUERY")
}

type fakePostal struct {
	ctx   func(context.Context)
	calls []string
	mu    sync.Mutex
}

func (f *fakePostal) Lookup(ctx context.Context, s string) (any, error) {
	if f.ctx != nil {
		f.ctx(ctx)
	}
	f.mu.Lock()
	f.calls = append(f.calls, s)
	f.mu.Unlock()
	return s, nil
}
func (f *fakePostal) AtPoint(ctx context.Context, x, y float64) (any, error) {
	if f.ctx != nil {
		f.ctx(ctx)
	}
	return []float64{x, y}, nil
}
func TestIndependentDispatchAndPrivateFailClosed(t *testing.T) {
	p := &fakePostal{}
	s := Service{Postal: p}
	for _, q := range []string{"012345", "lonlat:77.6,12.98"} {
		if _, e := s.Search(context.Background(), q, 10); e != nil {
			t.Fatal(e)
		}
	}
	_, e := s.Search(context.Background(), "content:private", 10)
	code(t, e, "PRIVATE_SEARCH_UNAVAILABLE")
	_, e = s.Search(context.Background(), "place:cafe", 10)
	code(t, e, "SEARCH_UNAVAILABLE")
	if len(p.calls) != 1 || p.calls[0] != "012345" {
		t.Fatal(p.calls)
	}
	h := Handler(s)
	for _, path := range []string{"/api/v1/search?q=x&q=y", "/api/v1/search?q=x&native_url=http://evil", "/api/v1/pois?category=amenity:cafe&bbox=1,2,3,4&lon=1&lat=2&radius_m=3"} {
		r := httptest.NewRecorder()
		h.ServeHTTP(r, httptest.NewRequest("GET", path, nil))
		if r.Code != 400 {
			t.Fatal(path, r.Code, r.Body.String())
		}
	}
}
func TestHandlerCapacityCancellationRecovers(t *testing.T) {
	entered := make(chan struct{}, 4)
	release := make(chan struct{})
	p := &fakePostal{ctx: func(ctx context.Context) {
		entered <- struct{}{}
		select {
		case <-release:
		case <-ctx.Done():
		}
	}}
	h := Handler(Service{Postal: p})
	var wg sync.WaitGroup
	for i := 0; i < 4; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			h.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest("GET", "/api/v1/search?q=012345", nil))
		}()
	}
	for i := 0; i < 4; i++ {
		<-entered
	}
	r := httptest.NewRecorder()
	h.ServeHTTP(r, httptest.NewRequest("GET", "/api/v1/search?q=012345", nil))
	if r.Code != 429 {
		t.Fatal(r.Code)
	}
	close(release)
	wg.Wait()
	p.ctx = nil
	r = httptest.NewRecorder()
	h.ServeHTTP(r, httptest.NewRequest("GET", "/api/v1/search?q=012345", nil))
	if r.Code != 200 {
		t.Fatal(r.Code, r.Body.String())
	}
}

// Distinct native protocol fault: recognized non-OSM reference fallback is not
// an owned feature; malformed/missing typed identities must still be refused.
func TestNativeReferenceFallbackNeverInventsIdentity(t *testing.T) {
	for _, c := range []struct {
		raw         string
		reverse, ok bool
		count       int
	}{
		{`{"osm_type":"node","osm_id":101}`, true, true, 1},
		{`{"category":"place","type":"country","place_rank":4}`, true, true, 0},
		{`{"category":"place","type":"country","place_rank":4}`, false, false, 0},
		{`{"category":"place","type":"city","place_rank":4}`, true, false, 0},
		{`{"category":"place","type":"country","place_rank":8}`, true, false, 0},
		{`{"osm_type":"unknown","osm_id":101}`, true, false, 0},
		{`{}`, true, false, 0},
		{`{"error":"Unable to geocode"}`, true, true, 0},
		{`[{"osm_type":"node","osm_id":101},{"osm_type":"node","osm_id":101}]`, false, false, 0},
	} {
		ids, e := nativeIdentities([]byte(c.raw), c.reverse, 1)
		if (e == nil) != c.ok || e == nil && len(ids) != c.count {
			t.Fatalf("native identity classification: %+v %v %v", c, ids, e)
		}
	}
}
