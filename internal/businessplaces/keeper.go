package businessplaces

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"math"
	"net/http"
	"slices"
	"strconv"
	"strings"
	"sync/atomic"
	"time"

	"mapsservice.local/maps/internal/suggest"
)

const (
	// Every is how often changes are asked for.
	Every = 30 * time.Second
	// tooOld is when a copy without news is no longer shown (S-243).
	tooOld = 24 * time.Hour
	// tryAgain is the wait after a whole list that was not taken.
	tryAgain = time.Hour
	// mostPages of 500 lines: 25,000 places. Each edge holds the copy in memory, twice while it is loaded: about 32 MB.
	mostPages = 50
	// between two pages: the door takes 30 questions at once and then 5 a second.
	between     = 200 * time.Millisecond
	pageBytes   = 4 << 20
	askingLimit = 3 * time.Second
	feedPath    = "/api/v1/marketplace/map-places"
)

var (
	errAnswer  = errors.New("feed answer")
	errTooMany = errors.New("feed too long")
)

// Source asks the platform; marketplace.Door is one.
type Source interface {
	Get(ctx context.Context, pathAndQuery string) (*http.Response, error)
}

// view is the copy as this edge has it in memory.
type view struct {
	places []shown
	state  State
}
type shown struct {
	Place
	words string // the name as it is searched, with a space before each word
}

// Keeper follows the platform and answers from memory, so that neither a view of the map nor a slow platform waits for
// the other.
type Keeper struct {
	source Source
	store  Store
	now    func() time.Time
	pause  time.Duration
	// tooMany is when the list last had more places than fit.
	tooMany time.Time
	view    atomic.Pointer[view]
	silent  atomic.Bool // the alarm about an old copy was given
}

func New(source Source, store Store) *Keeper {
	return &Keeper{source: source, store: store, now: time.Now, pause: between}
}

// Run asks until the context ends. A Maps without a services door has no Keeper.
func (k *Keeper) Run(ctx context.Context) {
	if k == nil {
		return
	}
	ticker := time.NewTicker(Every)
	defer ticker.Stop()
	for {
		k.step(ctx)
		select {
		case <-ctx.Done():
			return
		case <-ticker.C:
		}
	}
}

func report(level slog.Level, stage, kind string, started time.Time, more ...any) {
	slog.Log(context.Background(), level, "business_places", append([]any{"operation", "business_places", "stage", stage, "error_kind", kind,
		"duration_seconds", time.Since(started).Seconds()}, more...)...)
}

// step is one round: ask when it is our turn, then take what is new into memory.
func (k *Keeper) step(ctx context.Context) {
	started := time.Now()
	state, mine, err := k.store.Claim(ctx, k.now(), Every-5*time.Second)
	if err != nil {
		report(slog.LevelWarn, "claim", "database_unavailable", started)
	} else if mine {
		if err = k.follow(ctx, state); err != nil && ctx.Err() == nil {
			report(slog.LevelWarn, "ask", cause(err), started)
		}
	}
	if err = k.load(ctx); err != nil && ctx.Err() == nil {
		report(slog.LevelWarn, "load", "database_unavailable", started)
	}
	old := k.view.Load() != nil && k.old()
	if old && !k.silent.Load() {
		kind := "no_news_for_a_day"
		if k.view.Load().state.Heard.Unix() <= 0 {
			kind = "never_heard"
		}
		report(slog.LevelError, "alarm", kind, started)
	}
	k.silent.Store(old)
}

func cause(err error) string {
	switch {
	case errors.Is(err, errTooMany):
		return "too_many_places"
	case errors.Is(err, errAnswer):
		return "answer_invalid"
	}
	return "platform_unavailable"
}

// follow takes the changes and, once a night or when told so, the whole list.
func (k *Keeper) follow(ctx context.Context, state State) error {
	startOver := state.Whole.Unix() <= 0
	for asked := 0; !startOver; asked++ {
		if asked == mostPages {
			return errTooMany
		}
		page, err := k.ask(ctx, "?after="+strconv.FormatInt(state.Number, 10))
		if err != nil {
			return err
		}
		if page.StartOver {
			startOver = true
			break
		}
		if page.UpTo < state.Number || page.More && page.UpTo == state.Number {
			return errAnswer
		}
		put, gone := sorted(page.Lines)
		if err = k.store.Change(ctx, state.Number, put, gone, page.UpTo, k.now()); err != nil {
			return err
		}
		if state.Number = page.UpTo; !page.More {
			break
		}
		if err = k.wait(ctx); err != nil {
			return err
		}
	}
	if !startOver && !state.Whole.Before(lastNight(k.now())) || state.Refused != nil && k.now().Sub(*state.Refused) < tryAgain || k.now().Sub(k.tooMany) < tryAgain {
		return nil
	}
	places, upTo, err := k.whole(ctx)
	if errors.Is(err, errTooMany) {
		k.tooMany = k.now()
		report(slog.LevelError, "alarm", cause(err), k.tooMany)
		return nil
	}
	if err != nil {
		return err
	}
	// A copy that nobody sees any more protects nothing: then every list is better.
	hidden := k.now().Sub(state.Heard) > tooOld
	started, had := time.Now(), 0
	taken, err := k.store.Replace(ctx, places, upTo, k.now(), func(old int) bool {
		had = old
		return hidden || old == 0 || len(places) > 0 && 2*len(places) >= old
	})
	if err == nil && !taken {
		report(slog.LevelError, "alarm", "list_suddenly_short", started, "had", had, "got", len(places))
	}
	return err
}

// lastNight is the last 02:30 in India, when few people look at the map.
func lastNight(now time.Time) time.Time {
	night := now.UTC().Truncate(24 * time.Hour).Add(21 * time.Hour)
	if night.After(now) {
		night = night.Add(-24 * time.Hour)
	}
	return night
}

// whole reads every page. A place that changes meanwhile comes again on a later page.
func (k *Keeper) whole(ctx context.Context) ([]Place, int64, error) {
	all, query := map[string]Place{}, ""
	from := int64(-1)
	for range mostPages {
		page, err := k.ask(ctx, query)
		if err != nil {
			return nil, 0, err
		}
		if page.StartOver || page.UpTo < 0 || page.More && page.UpTo <= from {
			return nil, 0, errAnswer
		}
		put, gone := sorted(page.Lines)
		for _, one := range put {
			all[one.ID] = one
		}
		for _, id := range gone {
			delete(all, id)
		}
		if from = page.UpTo; !page.More {
			places := make([]Place, 0, len(all))
			for _, one := range all {
				places = append(places, one)
			}
			return places, page.UpTo, nil
		}
		if err = k.wait(ctx); err != nil {
			return nil, 0, err
		}
		query = "?after=" + strconv.FormatInt(page.UpTo, 10) + "&whole=true"
	}
	return nil, 0, errTooMany
}

func (k *Keeper) wait(ctx context.Context) error {
	select {
	case <-ctx.Done():
		return ctx.Err()
	case <-time.After(k.pause):
		return nil
	}
}

// sorted splits a page into places and removals; the last line about a place counts. An odd line takes its place away,
// because what the copy says about it is no longer true.
func sorted(lines []line) (put []Place, gone []string) {
	last, odd := map[string]int{}, 0
	for i, l := range lines {
		last[l.PlaceID] = i
	}
	for i, l := range lines {
		if last[l.PlaceID] != i {
			continue
		}
		if !placeID.MatchString(l.PlaceID) {
			odd++
			continue
		}
		if one, ok := l.place(); !l.Removed && ok {
			put = append(put, one)
			continue
		} else if !l.Removed {
			odd++
		}
		gone = append(gone, l.PlaceID)
	}
	if odd > 0 {
		report(slog.LevelWarn, "read", "odd_lines", time.Now(), "lines", odd)
	}
	return put, gone
}

func (k *Keeper) ask(ctx context.Context, query string) (page, error) {
	ctx, cancel := context.WithTimeout(ctx, askingLimit)
	defer cancel()
	response, err := k.source.Get(ctx, feedPath+query)
	if err != nil {
		return page{}, err
	}
	defer response.Body.Close()
	raw, err := io.ReadAll(io.LimitReader(response.Body, pageBytes+1))
	if err != nil {
		return page{}, err
	}
	if response.StatusCode != http.StatusOK {
		return page{}, errors.New("feed status")
	}
	// Unknown fields are left alone here, unlike in an answer about a person: the platform may add a fact at any time.
	var answer struct {
		Success bool  `json:"success"`
		Data    *page `json:"data"`
	}
	if len(raw) > pageBytes || json.Unmarshal(raw, &answer) != nil || !answer.Success || answer.Data == nil {
		return page{}, errAnswer
	}
	return *answer.Data, nil
}

// load takes the shared copy into memory when it changed.
func (k *Keeper) load(ctx context.Context) error {
	have := k.view.Load()
	if have != nil {
		state, err := k.store.State(ctx)
		if err != nil {
			return err
		}
		if state.Revision == have.state.Revision {
			k.view.Store(&view{have.places, state})
			return nil
		}
	}
	places, state, err := k.store.All(ctx)
	if err != nil {
		return err
	}
	next := &view{make([]shown, len(places)), state}
	for i, one := range places {
		next.places[i] = shown{one, " " + suggest.Normalize(one.Name)}
	}
	k.view.Store(next)
	return nil
}

func (k *Keeper) old() bool {
	have := k.view.Load()
	return have == nil || k.now().Sub(have.state.Heard) > tooOld
}

// inBox returns at most limit places of a part of the map, and how many there are. The order is that of the ids: it says
// nothing about a place, and moving the map does not shuffle the pins.
func (v *view) inBox(box suggest.Box, limit int) ([]Place, int) {
	found, total := []Place{}, 0
	for _, one := range v.places {
		if lon, lat := one.Point[0], one.Point[1]; lon >= box.West && lon <= box.East && lat >= box.South && lat <= box.North {
			if total++; total <= limit {
				found = append(found, one.Place)
			}
		}
	}
	return found, total
}

// named returns the places in whose name every word of the question begins a word: first a name that begins with the
// question, then the nearest.
func (v *view) named(question string, near *[2]float64, limit int) ([]Place, int) {
	words := strings.Fields(suggest.Normalize(question))
	type match struct {
		place Place
		rank  int
		far   float64
	}
	found := []match{}
	for _, one := range v.places {
		if len(words) == 0 || slices.ContainsFunc(words, func(word string) bool { return !strings.Contains(one.words, " "+word) }) {
			continue
		}
		m := match{place: one.Place, rank: 1}
		if strings.HasPrefix(one.words, " "+strings.Join(words, " ")) {
			m.rank = 0
		}
		if near != nil {
			m.far = math.Hypot((one.Point[0]-near[0])*math.Cos(near[1]*math.Pi/180), one.Point[1]-near[1])
		}
		found = append(found, m)
	}
	slices.SortFunc(found, func(a, b match) int {
		switch {
		case a.rank != b.rank:
			return a.rank - b.rank
		case a.far < b.far:
			return -1
		case a.far > b.far:
			return 1
		}
		return strings.Compare(a.place.Name+a.place.ID, b.place.Name+b.place.ID)
	})
	places := []Place{}
	for _, m := range found[:min(limit, len(found))] {
		places = append(places, m.place)
	}
	return places, len(found)
}

func (v *view) linked(open string) []Place {
	for _, one := range v.places {
		if one.OpenPlaceID == open {
			return []Place{one.Place}
		}
	}
	return []Place{}
}
