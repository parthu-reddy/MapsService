package countrymap

import (
	"net/http"
	"net/url"
	"sync/atomic"
	"testing"
	"time"
)

// Every glyph range a pinned font covers is a static file in the asset bundle (scripts/mapassets/glyphs.py), so a
// glyph request is answered by the bundle and never reaches Martin.
func TestGlyphRangesComeFromTheBundleNotMartin(t *testing.T) {
	var calls atomic.Int32
	p, _ := fixture(t, func(w http.ResponseWriter, r *http.Request) { calls.Add(1) })
	request(p, "GET", "/assets//glyphs/"+url.PathEscape("Noto Sans Regular,Noto Sans Devanagari Regular,Noto Sans Kannada Regular,Noto Sans Tamil Regular,Noto Sans Telugu Regular,Noto Sans Malayalam Regular,Noto Sans Bengali Regular,Noto Sans Gujarati Regular,Noto Sans Gurmukhi Regular,Noto Sans Oriya Regular")+"/256-511.pbf")
	if calls.Load() != 0 {
		t.Fatal("a glyph request reached Martin")
	}
}

func TestInitialTileBurstQueuesWithinFourNativeSlots(t *testing.T) {
	started, release := make(chan bool, 8), make(chan bool)
	p, _ := fixture(t, func(w http.ResponseWriter, r *http.Request) {
		started <- true
		<-release
		w.Write([]byte("independent exact decoded native tile"))
	})
	statuses := make(chan int, 8)
	for range 8 {
		go func() { statuses <- request(p, "GET", "/public/"+p.qa.ArchiveSHA+"/2/1/2.pbf").Code }()
	}
	for range 4 {
		select {
		case <-started:
		case <-time.After(time.Second):
			close(release)
			t.Fatal("native slots did not fill")
		}
	}
	close(release)
	for range 8 {
		select {
		case status := <-statuses:
			if status != 200 {
				t.Fatal("initial bounded burst refused", status)
			}
		case <-time.After(time.Second):
			t.Fatal("queued tile never completed")
		}
	}
}
