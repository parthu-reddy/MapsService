package businessplaces

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"net/url"
	"slices"
	"strings"
	"testing"
	"time"
)

// platform is the feed as marketplace-service gives it: lines in the order of their numbers, some to a page.
type platform struct {
	lines     []map[string]any
	size      int
	startOver bool
	down      bool
	// forgotten: a removal before this number is known no more, so whoever asks from there must start over.
	forgotten int64
	raw       string
	asked     []string
}

func (p *platform) tell(n int, id, name string, more map[string]any) {
	l := map[string]any{"number": n, "placeId": id, "kind": "SERVICE", "removed": false, "name": name, "categories": []string{"PLUMBER"}, "lat": 12.97, "lon": 77.59,
		"timeZone": "Asia/Kolkata", "hours": []map[string]any{{"day": 1, "opens": "09:00", "closes": "18:00"}}, "openPlaceId": nil}
	for k, v := range more {
		l[k] = v
	}
	p.lines = slices.DeleteFunc(p.lines, func(o map[string]any) bool { return o["placeId"] == id })
	p.lines = append(p.lines, l)
}
func (p *platform) remove(n int, id string) {
	p.tell(n, id, "", map[string]any{"removed": true, "name": nil, "categories": nil, "lat": nil, "lon": nil, "timeZone": nil, "hours": nil})
}

func (p *platform) Get(_ context.Context, target string) (*http.Response, error) {
	p.asked = append(p.asked, target)
	if p.down {
		return nil, errors.New("no way there")
	}
	u, _ := url.Parse(target)
	after, whole := int64(0), !u.Query().Has("after") || u.Query().Get("whole") == "true"
	_, _ = fmt.Sscan(u.Query().Get("after"), &after)
	data := map[string]any{"lines": []any{}, "upTo": 0, "more": false, "startOver": (p.startOver || after < p.forgotten) && !whole}
	if data["startOver"] == false {
		lines, last := []map[string]any{}, int64(0)
		for _, l := range p.lines {
			n := int64(l["number"].(int))
			last = max(last, n)
			if n > after {
				lines = append(lines, l)
			}
		}
		if data["upTo"] = last; p.size > 0 && len(lines) > p.size {
			lines = lines[:p.size]
			data["upTo"], data["more"] = lines[p.size-1]["number"], true
		}
		data["lines"] = lines
	}
	raw, _ := json.Marshal(map[string]any{"success": true, "message": "Places", "data": data, "timestamp": "2026-12-31T10:00:00"})
	if p.raw != "" {
		raw = []byte(p.raw)
	}
	return &http.Response{StatusCode: 200, Header: http.Header{}, Body: io.NopCloser(bytes.NewReader(raw))}, nil
}

// table is the shared copy in memory, with the rules of the SQL one.
type table struct {
	rows  map[string]Place
	state State
	asked time.Time
	down  bool
}

func newTable() *table {
	return &table{rows: map[string]Place{}, state: State{Heard: time.Unix(0, 0), Whole: time.Unix(0, 0)}}
}

var errTable = errors.New("table away")

func (s *table) Claim(_ context.Context, now time.Time, wait time.Duration) (State, bool, error) {
	if s.down {
		return State{}, false, errTable
	}
	if now.Sub(s.asked) < wait {
		return s.state, false, nil
	}
	s.asked = now
	return s.state, true, nil
}
func (s *table) State(context.Context) (State, error) {
	if s.down {
		return State{}, errTable
	}
	return s.state, nil
}
func (s *table) All(context.Context) ([]Place, State, error) {
	if s.down {
		return nil, State{}, errTable
	}
	out := []Place{}
	for _, p := range s.rows {
		out = append(out, p)
	}
	slices.SortFunc(out, func(a, b Place) int { return strings.Compare(a.ID, b.ID) })
	return out, s.state, nil
}
func (s *table) Change(_ context.Context, from int64, put []Place, gone []string, upTo int64, now time.Time) error {
	if s.state.Number != from {
		return nil
	}
	for _, id := range gone {
		delete(s.rows, id)
	}
	for _, p := range put {
		s.rows[p.ID] = p
	}
	if s.state.Number = upTo; s.state.Refused == nil {
		s.state.Heard = now
	}
	if len(put)+len(gone) > 0 {
		s.state.Revision++
	}
	return nil
}
func (s *table) Replace(_ context.Context, places []Place, upTo int64, now time.Time, fits func(int) bool) (bool, error) {
	if !fits(len(s.rows)) {
		s.state.Refused = &now
		return false, nil
	}
	clear(s.rows)
	for _, p := range places {
		s.rows[p.ID] = p
	}
	s.state = State{Number: upTo, Revision: s.state.Revision + 1, Heard: now, Whole: now}
	return true, nil
}

type fixture struct {
	*Keeper
	from  *platform
	table *table
	at    time.Time
	log   *bytes.Buffer
}

func newFixture(t *testing.T) *fixture {
	t.Helper()
	f := &fixture{from: &platform{}, table: newTable(), at: time.Date(2026, 12, 31, 9, 0, 0, 0, time.UTC), log: &bytes.Buffer{}}
	f.Keeper = New(f.from, f.table)
	f.now, f.pause = func() time.Time { return f.at }, 0
	before := slog.Default()
	slog.SetDefault(slog.New(slog.NewJSONHandler(f.log, nil)))
	t.Cleanup(func() { slog.SetDefault(before) })
	return f
}

// round goes on by half a minute and asks once.
func (f *fixture) round() { f.after(Every) }
func (f *fixture) after(d time.Duration) {
	f.at = f.at.Add(d)
	f.step(context.Background())
}
func (f *fixture) get(t *testing.T, query string) (int, Answer) {
	t.Helper()
	w := httptest.NewRecorder()
	f.ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/marketplace/map-places"+query, nil))
	var a Answer
	_ = json.Unmarshal(w.Body.Bytes(), &a)
	return w.Code, a
}
func (f *fixture) names(t *testing.T, query string) string {
	t.Helper()
	status, a := f.get(t, query)
	if status != 200 {
		t.Fatal("status", status, query)
	}
	out := []string{}
	for _, p := range a.Places {
		out = append(out, p.Name)
	}
	return strings.Join(out, ",")
}
func number(n int) string { return fmt.Sprintf("00000000-0000-4000-8000-%012d", n) }

const here = "?bbox=77.5,12.9,77.7,13.1"

func TestChangesAndRemovalsReachTheMap(t *testing.T) {
	f := newFixture(t)
	f.from.tell(1, number(1), "Ravi Repairs", nil)
	f.from.tell(2, number(2), "Asha Clinic", map[string]any{"openPlaceId": "osm:node:7"})
	f.round()
	if got := f.names(t, here); got != "Ravi Repairs,Asha Clinic" {
		t.Fatal(got)
	}
	f.from.tell(3, number(1), "Ravi and Sons", nil)
	f.from.remove(4, number(2))
	f.round()
	if got := f.names(t, here); got != "Ravi and Sons" {
		t.Fatal(got)
	}
	if last := f.from.asked[len(f.from.asked)-1]; last != feedPath+"?after=2" {
		t.Fatal("it asked again for what it has", last)
	}
}

func TestManyPagesAreReadToTheEnd(t *testing.T) {
	f := newFixture(t)
	f.from.size = 2
	for i := 1; i <= 7; i++ {
		f.from.tell(i, number(i), fmt.Sprint("P", i), nil)
	}
	f.round()
	if _, a := f.get(t, here); a.Total != 7 {
		t.Fatal("first list", a.Total)
	}
	for i := 8; i <= 12; i++ {
		f.from.tell(i, number(i), fmt.Sprint("P", i), nil)
	}
	f.round()
	if _, a := f.get(t, here); a.Total != 12 {
		t.Fatal("changes", a.Total)
	}
}

func TestALongListIsReadToTheEndThoughRemovalsWereForgotten(t *testing.T) {
	f := newFixture(t)
	f.from.size, f.from.forgotten = 2, 100
	for i := 1; i <= 5; i++ {
		f.from.tell(i, number(i), fmt.Sprint("P", i), nil)
	}
	f.round()
	if _, a := f.get(t, here); a.Total != 5 {
		t.Fatal("the list stopped at a page", a.Total)
	}
}

func TestPagesAreAskedForSlowly(t *testing.T) {
	f := newFixture(t)
	f.from.size, f.pause = 2, 20*time.Millisecond
	for i := 1; i <= 7; i++ {
		f.from.tell(i, number(i), fmt.Sprint("P", i), nil)
	}
	started := time.Now()
	f.round()
	if took := time.Since(started); took < 60*time.Millisecond || len(f.from.asked) != 4 {
		t.Fatal("the door would refuse the thirtieth page", took, f.from.asked)
	}
	if New(nil, nil).pause != between || between < 200*time.Millisecond {
		t.Fatal("the door gives five a second")
	}
}

func TestMorePlacesThanFitAreAskedForOnceAnHour(t *testing.T) {
	f := newFixture(t)
	f.from.size = 1
	for i := 1; i <= mostPages+1; i++ {
		f.from.tell(i, number(i), "One", nil)
	}
	f.round()
	asked := len(f.from.asked)
	f.round()
	if len(f.from.asked) != asked || !strings.Contains(f.log.String(), `"level":"ERROR"`) || !strings.Contains(f.log.String(), "too_many_places") {
		t.Fatal("everything is read again each round", asked, len(f.from.asked), f.log)
	}
	f.after(time.Hour)
	if len(f.from.asked) == asked {
		t.Fatal("it never tries again")
	}
}

func TestAPlaceThatChangesWhileTheListIsReadIsThereOnce(t *testing.T) {
	put, gone := sorted([]line{{PlaceID: number(1), Removed: true}, {PlaceID: number(1), Kind: "SERVICE", Name: "Back", Lat: new(float64), Lon: new(float64), TimeZone: "Asia/Kolkata"}})
	if len(put) != 1 || len(gone) != 0 {
		t.Fatal("the last word about a place does not count", put, gone)
	}
}

func TestTheWholeListIsComparedOnceANight(t *testing.T) {
	f := newFixture(t)
	f.from.tell(1, number(1), "One", nil)
	f.from.tell(2, number(2), "Two", nil)
	f.round()
	// A row that the platform does not know, as after a missed change.
	f.table.rows[number(9)] = Place{ID: number(9), Name: "Ghost", Point: [2]float64{77.59, 12.97}}
	f.table.state.Revision++
	f.round()
	if got := f.names(t, here); got != "One,Two,Ghost" {
		t.Fatal(got)
	}
	f.at = time.Date(2026, 12, 31, 21, 0, 0, 0, time.UTC)
	f.round()
	if got := f.names(t, here); got != "One,Two" {
		t.Fatal("the night did not repair the copy", got)
	}
	asked := len(f.from.asked)
	f.round()
	if len(f.from.asked) != asked+1 {
		t.Fatal("the whole list is read more than once a night")
	}
}

func TestS244AListThatIsSuddenlyShortIsNotTaken(t *testing.T) {
	for name, left := range map[string]int{"empty": 0, "less than half": 1} {
		t.Run(name, func(t *testing.T) {
			f := newFixture(t)
			for i := 1; i <= 4; i++ {
				f.from.tell(i, number(i), fmt.Sprint("P", i), nil)
			}
			f.round()
			f.from.lines, f.from.startOver = f.from.lines[:left], true
			f.round()
			status, a := f.get(t, here)
			if status != 200 || a.Total != 4 || a.State != "list_kept" || !strings.Contains(f.log.String(), `"error_kind":"list_suddenly_short","duration_seconds"`) || !strings.Contains(f.log.String(), `"level":"ERROR"`) {
				t.Fatal("the old copy did not stay with an alarm", status, a, f.log)
			}
			asked := len(f.from.asked)
			f.round()
			if len(f.from.asked) != asked+1 {
				t.Fatal("a refused list is read again at once")
			}
			// Nobody can see the copy after a day, so the short list is better than none.
			f.after(25 * time.Hour)
			if status, a = f.get(t, here); status != 200 || a.Total != left || a.State != "current" {
				t.Fatal("the copy never recovers", status, a)
			}
		})
	}
	f := newFixture(t)
	for i := 1; i <= 4; i++ {
		f.from.tell(i, number(i), fmt.Sprint("P", i), nil)
	}
	f.round()
	f.from.lines, f.from.startOver = f.from.lines[:2], true
	f.round()
	if _, a := f.get(t, here); a.Total != 2 || a.State != "current" {
		t.Fatal("half as long is still a list", a)
	}
}

// marketplace_db was made anew, and its numbers have passed ours before Maps asked again: nothing tells of it but the list.
func TestS244AFeedThatWasMadeAnewRepairsTheCopyWithinTwoDays(t *testing.T) {
	f := newFixture(t)
	for i := 1; i <= 10; i++ {
		f.from.tell(i, number(i), "Ghost", nil)
	}
	f.round()
	f.from.lines = nil
	for i := 1; i <= 3; i++ {
		f.from.tell(9+i, number(50+i), fmt.Sprint("P", i), nil)
	}
	for hour := range 49 {
		// Somebody changes something all the time.
		f.from.tell(20+hour, number(51), "P1", nil)
		f.after(time.Hour)
	}
	if _, a := f.get(t, here); a.Total != 3 || a.State != "current" || a.Places[0].Name == "Ghost" {
		t.Fatal("places that are long gone stay on the map", a.Total, a.State)
	}
}

func TestADoorThatWasNeverOpenIsNotADayWithoutNews(t *testing.T) {
	f := newFixture(t)
	f.from.down = true
	f.round()
	if log := f.log.String(); !strings.Contains(log, "never_heard") || strings.Contains(log, "no_news_for_a_day") {
		t.Fatal(log)
	}
}

func TestS243ADayWithoutNewsHidesOurPlaces(t *testing.T) {
	f := newFixture(t)
	f.from.tell(1, number(1), "One", nil)
	f.round()
	f.from.down = true
	f.after(23 * time.Hour)
	if got := f.names(t, here); got != "One" {
		t.Fatal("a short trouble hides the places", got)
	}
	f.after(2 * time.Hour)
	f.round()
	if status, a := f.get(t, here); status != 503 || len(a.Places) != 0 {
		t.Fatal("old places are still shown", status)
	}
	if strings.Count(f.log.String(), "no_news_for_a_day") != 1 {
		t.Fatal("the alarm did not come once", f.log)
	}
	f.from.down = false
	f.round()
	if got := f.names(t, here); got != "One" {
		t.Fatal(got)
	}
}

func TestADatabaseThatIsAwayDoesNotEmptyTheMap(t *testing.T) {
	f := newFixture(t)
	f.from.tell(1, number(1), "One", nil)
	f.round()
	f.table.down = true
	f.round()
	if got := f.names(t, here); got != "One" {
		t.Fatal(got)
	}
	f.after(25 * time.Hour)
	if status, _ := f.get(t, here); status != 503 {
		t.Fatal("without the database nobody knows whether the copy is right", status)
	}
}

func TestOnlyOneEdgeAsksAndBothShowTheSame(t *testing.T) {
	f := newFixture(t)
	f.from.tell(1, number(1), "One", nil)
	other := New(f.from, f.table)
	other.now = f.now
	f.round()
	asked := len(f.from.asked)
	other.step(context.Background())
	if len(f.from.asked) != asked {
		t.Fatal("both edges ask")
	}
	if have := other.view.Load(); have == nil || len(have.places) != 1 {
		t.Fatal("the other edge does not take what the first one brought")
	}
}

func TestOddAnswersChangeNothing(t *testing.T) {
	f := newFixture(t)
	f.from.tell(5, number(1), "One", nil)
	f.round()
	for _, raw := range []string{"<html>", `{"success":false}`, `{"success":true}`, `{"success":true,"data":{"lines":[],"upTo":3,"more":false}}`,
		`{"success":true,"data":{"lines":[],"upTo":5,"more":true}}`, `{"success":true,"data":{"lines":[{"placeId":"` + number(1) + `","removed":true}],"upTo":"x"}}`} {
		f.from.raw = raw
		f.round()
		if got := f.names(t, here); got != "One" || f.table.state.Number != 5 {
			t.Fatal("an odd answer was taken", raw)
		}
	}
}

func TestOneOddLineDoesNotStopTheOthers(t *testing.T) {
	bad := []map[string]any{{"lat": 91}, {"lon": nil}, {"name": " "}, {"name": "a\u0007b"}, {"name": strings.Repeat("a", 201)}, {"kind": "service"}, {"categories": []string{"<b>"}}, {"timeZone": "A B"},
		{"hours": []map[string]any{{"day": 8, "opens": "09:00", "closes": "18:00"}}}, {"hours": []map[string]any{{"day": 1, "opens": "24:00", "closes": "18:00"}}}, {"openPlaceId": "javascript:1"}}
	for _, one := range bad {
		f := newFixture(t)
		f.from.tell(1, number(1), "Good", nil)
		f.from.tell(2, number(2), "Bad", nil)
		f.round()
		f.from.tell(3, number(2), "Bad", one)
		f.from.tell(4, number(3), "Later", nil)
		f.round()
		if got := f.names(t, here); got != "Good,Later" {
			t.Fatal("line", one, got)
		}
	}
}
