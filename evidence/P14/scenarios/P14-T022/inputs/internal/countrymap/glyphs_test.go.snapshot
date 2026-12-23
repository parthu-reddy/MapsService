package countrymap

import (
	"net/http"
	"net/url"
	"strings"
	"sync/atomic"
	"testing"
	"time"

	"google.golang.org/protobuf/encoding/protowire"
)

func bytesField(number protowire.Number, value []byte) []byte {
	return protowire.AppendBytes(protowire.AppendTag(nil, number, protowire.BytesType), value)
}
func numberField(number protowire.Number, value uint64) []byte {
	return protowire.AppendVarint(protowire.AppendTag(nil, number, protowire.VarintType), value)
}

func TestBoundedGlyphDecoderAndOnlyExactFixedFontRange(t *testing.T) {
	glyph := append(numberField(1, 257), bytesField(2, make([]byte, 42))...)
	glyph = append(glyph, numberField(3, 1)...)
	glyph = append(glyph, numberField(4, 0)...)
	glyph = append(glyph, numberField(7, 2)...)
	stack := append(bytesField(1, []byte(fontStack)), bytesField(2, []byte("256-511"))...)
	raw := bytesField(1, append(stack, bytesField(3, glyph)...))
	if !validGlyphs(raw, 256) || validGlyphs(raw, 512) || validGlyphs(raw[:len(raw)-1], 256) {
		t.Fatal("independent glyph ID/bitmap/range/truncation contract")
	}
	bad := bytesField(1, append(stack, bytesField(3, append(glyph, numberField(1, 257)...))...))
	if validGlyphs(bad, 256) {
		t.Fatal("ambiguous glyph identity accepted")
	}
	// A later font has a different bitmap for the same ID. Declared fallback
	// order must preserve the first font, and malformed individual fonts fail.
	laterGlyph := append([]byte(nil), glyph...)
	laterGlyph[len(laterGlyph)-1] = 9
	later := bytesField(1, append(append([]byte(nil), stack...), bytesField(3, laterGlyph)...))
	combined, ok := combineGlyphs([][]byte{raw, later, raw}, 256)
	got, valid := glyphRecords(combined, 256)
	if !ok || !valid || string(got[257]) != string(glyph) {
		t.Fatal("first font fallback lost")
	}
	if _, ok := combineGlyphs([][]byte{raw, bad, raw}, 256); ok {
		t.Fatal("ambiguous single font accepted")
	}
	var calls atomic.Int32
	p, _ := fixture(t, func(w http.ResponseWriter, r *http.Request) {
		i := int(calls.Add(1)) - 1
		if i >= 3 || r.Header.Get("Cookie") != "" || r.Header.Get("Authorization") != "" || r.URL.Path != "/font/"+strings.Split(fontStack, ",")[i]+"/256-511" {
			t.Error("font source or credentials changed")
		}
		w.Write(raw)
	})
	w := request(p, "GET", "/assets//glyphs/"+url.PathEscape(fontStack)+"/256-511.pbf")
	if w.Code != 200 || w.Body.String() != string(raw) || calls.Load() != 3 {
		t.Fatal("native glyphs", w.Code, w.Body.String())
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
