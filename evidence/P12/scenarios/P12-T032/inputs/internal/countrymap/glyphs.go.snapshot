package countrymap

import (
	"context"
	"encoding/json"
	"io"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"time"

	"google.golang.org/protobuf/encoding/protowire"
)

const fontStack = "Noto Sans Regular,Noto Sans Devanagari Regular,Noto Sans Kannada Regular"

type fontPin struct {
	file *os.File
	info os.FileInfo
	path string
}

func (p *Preview) pinFonts(ctx context.Context) error {
	f, _, e := openRegular(filepath.Join(p.c.AssetsDirectory, "manifest.json"), 65536)
	if e != nil {
		return e
	}
	raw, e := io.ReadAll(io.LimitReader(f, 65537))
	f.Close()
	var manifest struct {
		Files map[string]struct {
			SHA string `json:"sha256"`
		} `json:"files"`
	}
	if e != nil || len(raw) > 65536 || json.Unmarshal(raw, &manifest) != nil {
		return ErrInvalid
	}
	tileJSON := p.c.PublicURL + "public/" + p.qa.ArchiveSHA + "/basemap.json"
	bound := append(append(append([]byte{}, raw...), []byte("\n"+tileJSON)...), []byte("\n"+p.c.PublicURL)...)
	if sha(bound) != p.assets.Revision() {
		return ErrInvalid
	}
	for _, name := range []string{"NotoSans-Regular.ttf", "NotoSansDevanagari-Regular.ttf", "NotoSansKannada-Regular.ttf"} {
		path := filepath.Join(p.c.AssetsDirectory, "fonts", name)
		file, info, e := openRegular(path, 1<<20)
		if e != nil {
			return e
		}
		p.fontFiles = append(p.fontFiles, fontPin{file, info, path})
		if !verify(ctx, file, manifest.Files["fonts/"+name].SHA) {
			return ErrInvalid
		}
	}
	return nil
}

func (p *Preview) admit(r *http.Request, fail func(int, string)) bool {
	select {
	case p.pending <- struct{}{}:
	default:
		fail(503, "PREVIEW_BUSY")
		return false
	}
	timer := time.NewTimer(2 * time.Second)
	defer timer.Stop()
	select {
	case p.gate <- struct{}{}:
		return true
	case <-r.Context().Done():
		<-p.pending
		fail(503, "PREVIEW_CANCELLED")
	case <-timer.C:
		<-p.pending
		fail(503, "PREVIEW_BUSY")
	}
	return false
}

func (p *Preview) release() { <-p.gate; <-p.pending }

func protoFields(raw []byte, field func(protowire.Number, protowire.Type, []byte, uint64) bool) bool {
	for len(raw) > 0 {
		n, kind, count := protowire.ConsumeTag(raw)
		if count < 0 {
			return false
		}
		raw = raw[count:]
		var data []byte
		var value uint64
		switch kind {
		case protowire.BytesType:
			data, count = protowire.ConsumeBytes(raw)
		case protowire.VarintType:
			value, count = protowire.ConsumeVarint(raw)
		default:
			return false
		}
		if count < 0 || !field(n, kind, data, value) {
			return false
		}
		raw = raw[count:]
	}
	return true
}

func glyphRecords(raw []byte, start int) (map[uint64][]byte, bool) {
	stacks, glyphs := 0, map[uint64]bool{}
	records := map[uint64][]byte{}
	valid := protoFields(raw, func(n protowire.Number, kind protowire.Type, stack []byte, _ uint64) bool {
		if n != 1 || kind != protowire.BytesType || stacks > 0 {
			return false
		}
		stacks++
		return protoFields(stack, func(n protowire.Number, kind protowire.Type, data []byte, _ uint64) bool {
			if n == 1 || n == 2 {
				return kind == protowire.BytesType && len(data) <= 200
			}
			if n != 3 || kind != protowire.BytesType || len(glyphs) >= 256 {
				return false
			}
			values, bitmap, seen := map[protowire.Number]uint64{}, []byte(nil), map[protowire.Number]bool{}
			if !protoFields(data, func(n protowire.Number, kind protowire.Type, bytes []byte, value uint64) bool {
				if n < 1 || n > 7 || seen[n] || n == 2 && kind != protowire.BytesType || n != 2 && kind != protowire.VarintType {
					return false
				}
				seen[n] = true
				if n == 2 {
					bitmap = bytes
				} else {
					values[n] = value
				}
				return true
			}) {
				return false
			}
			id, width, height := values[1], values[3], values[4]
			if !seen[1] || id < uint64(start) || id > uint64(start+255) || glyphs[id] || width > 256 || height > 256 || values[7] > 1024 || len(bitmap) != int((width+6)*(height+6)) {
				return false
			}
			glyphs[id] = true
			records[id] = data
			return true
		})
	}) && stacks == 1
	return records, valid
}

func validGlyphs(raw []byte, start int) bool {
	_, valid := glyphRecords(raw, start)
	return valid
}

// Read each pinned font independently: the pinned Martin composite response
// includes duplicate IDs. Preserve the declared first-font fallback order while
// still rejecting duplicate IDs within any individual font response.
func combineGlyphs(blocks [][]byte, start int) ([]byte, bool) {
	if len(blocks) != 3 {
		return nil, false
	}
	records := map[uint64][]byte{}
	for _, block := range blocks {
		glyphs, valid := glyphRecords(block, start)
		if !valid {
			return nil, false
		}
		for id, glyph := range glyphs {
			if _, exists := records[id]; !exists {
				records[id] = glyph
			}
		}
	}
	field := func(n protowire.Number, b []byte) []byte {
		return protowire.AppendBytes(protowire.AppendTag(nil, n, protowire.BytesType), b)
	}
	stack := append(field(1, []byte(fontStack)), field(2, []byte(strconv.Itoa(start)+"-"+strconv.Itoa(start+255)))...)
	ids := make([]int, 0, len(records))
	for id := range records {
		ids = append(ids, int(id))
	}
	sort.Ints(ids)
	for _, id := range ids {
		stack = append(stack, field(3, records[uint64(id)])...)
	}
	return field(1, stack), true
}

// The original17-file fixture asset cap stays intact. Additional glyph blocks
// come only from the same three hash-pinned/OFL fonts through pinned local
// Martin. No remote fonts, new font claims or arbitrary font/file names.
func (p *Preview) glyph(w http.ResponseWriter, r *http.Request, fail func(int, string)) bool {
	prefix := "/assets/" + p.assets.Revision() + "/glyphs/" + fontStack + "/"
	if !strings.HasPrefix(r.URL.Path, prefix) {
		return false
	}
	group := strings.TrimSuffix(strings.TrimPrefix(r.URL.Path, prefix), ".pbf")
	parts := strings.Split(group, "-")
	if !strings.HasSuffix(r.URL.Path, ".pbf") || len(parts) != 2 {
		fail(400, "INVALID_GLYPH_RANGE")
		return true
	}
	start, e := strconv.Atoi(parts[0])
	if e != nil || start < 0 || start > 65280 || start%256 != 0 || group != strconv.Itoa(start)+"-"+strconv.Itoa(start+255) {
		fail(400, "INVALID_GLYPH_RANGE")
		return true
	}
	if start == 0 || start == 2304 || start == 3072 {
		return false
	}
	if !p.admit(r, fail) {
		return true
	}
	defer p.release()
	blocks, remaining := make([][]byte, 0, 3), 1<<20
	for _, font := range strings.Split(fontStack, ",") {
		req, _ := http.NewRequestWithContext(r.Context(), "GET", p.c.MartinURL+"/font/"+url.PathEscape(font)+"/"+group, nil)
		response, e := p.client.Do(req)
		if e != nil {
			fail(503, "LOCAL_GLYPHS_UNAVAILABLE")
			return true
		}
		block, readErr := io.ReadAll(io.LimitReader(response.Body, int64(remaining+1)))
		response.Body.Close()
		if response.StatusCode != 200 || response.Header.Get("Content-Encoding") != "" {
			fail(503, "LOCAL_GLYPHS_UNAVAILABLE")
			return true
		}
		if readErr != nil || len(block) > remaining {
			fail(503, "LOCAL_GLYPHS_INVALID")
			return true
		}
		remaining -= len(block)
		blocks = append(blocks, block)
	}
	raw, valid := combineGlyphs(blocks, start)
	if !valid || len(raw) > 1<<20 || !p.unchanged() {
		fail(503, "LOCAL_GLYPHS_INVALID")
		return true
	}
	w.Header().Set("Content-Type", "application/x-protobuf")
	w.Header().Set("Cache-Control", "public, max-age=31536000, immutable")
	w.Header().Set("ETag", `"`+sha(raw)+`"`)
	if r.Header.Get("If-None-Match") == w.Header().Get("ETag") {
		w.WriteHeader(304)
		return true
	}
	w.Header().Set("Content-Length", strconv.Itoa(len(raw)))
	if r.Method == "GET" {
		_, _ = w.Write(raw)
	}
	return true
}
