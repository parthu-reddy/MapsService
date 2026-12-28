package suggest

import (
	"bufio"
	"bytes"
	"cmp"
	"context"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"math"
	"os"
	"path/filepath"
	"regexp"
	"runtime"
	"slices"
	"sort"
	"strings"
	"syscall"
	"time"
	"unicode"
	"unicode/utf8"

	"mapsservice.local/maps/internal/countrysearch"
)

var (
	digestPattern = regexp.MustCompile(`^[a-f0-9]{64}$`)
	nameTag       = regexp.MustCompile(`^name:([a-z]{2,3}(?:-[A-Za-z0-9]+)*)$`)
)

// pending is a row before duplicates are collapsed; its variable parts live in
// the builder's two arenas.
type pending struct {
	record, group       uint64
	recordLen, groupLen uint32
	id                  ident
	importance          float32
	lon, lat            int32
	runes               int32
	shown               uint8 // the number of its group, 0 for none
}

type posting struct {
	key    uint32 // offset into keyText
	row    uint32
	length uint16
	suffix bool
}

type builder struct {
	records, groups, keyText []byte
	rows                     []pending
	postings                 []posting
	read, skipped            int64
}

type label struct{ language, text string }

// names returns the labels in language order and every normalised name. A row
// without a searchable name or name:<language> has no labels.
func names(tags map[string]string) (labels []label, keys []string, err error) {
	for tag, value := range tags {
		language, labelled := "", tag == "name"
		if m := nameTag.FindStringSubmatch(tag); m != nil {
			language, labelled = m[1], true
		} else if !labelled && tag != "alt_name" && tag != "old_name" && tag != "short_name" {
			continue
		}
		if !utf8.ValidString(value) {
			return nil, nil, ErrInvalid
		}
		for part := range strings.SplitSeq(value, ";") {
			key := Normalize(part)
			if key == "" || len(key) > MaxRawBytes {
				continue
			}
			keys = append(keys, key)
			if labelled {
				labels = append(labels, label{language, strings.TrimSpace(part)})
				labelled = false
			}
		}
	}
	slices.SortFunc(labels, func(a, b label) int { return strings.Compare(a.language, b.language) })
	slices.Sort(keys)
	return labels, slices.Compact(keys), nil
}

// joinInitials spells "m g road" as "mg road"; "" when there is no such run.
func joinInitials(key string) string {
	words := strings.Split(key, " ")
	initial := func(w string) bool {
		r, n := utf8.DecodeRuneInString(w)
		return n == len(w) && unicode.Is(unicode.Latin, r)
	}
	out, joined := []string{}, false
	for i := 0; i < len(words); i++ {
		word := words[i]
		if initial(word) {
			for i+1 < len(words) && initial(words[i+1]) {
				i++
				word += words[i]
				joined = true
			}
		}
		out = append(out, word)
	}
	if !joined {
		return ""
	}
	return strings.Join(out, " ")
}

func (b *builder) addKey(key string, row uint32) error {
	offset := len(b.keyText)
	if uint64(offset)+uint64(len(key)) > math.MaxUint32 {
		return ErrInvalid
	}
	b.keyText = append(b.keyText, key...)
	for i := 0; i < len(key); i++ {
		if i == 0 || key[i-1] == ' ' {
			b.postings = append(b.postings, posting{uint32(offset + i), row, uint16(len(key) - i), i > 0})
		}
	}
	return nil
}

func (b *builder) add(r Row) error {
	b.read++
	id, known := parseID(r.ID)
	finite := func(v float64) bool { return !math.IsNaN(v) && !math.IsInf(v, 0) }
	if !known || r.Category == "" || !utf8.ValidString(r.Category) || !(r.Importance >= 0 && r.Importance <= 1) || !finite(r.Lon) || !finite(r.Lat) {
		return ErrInvalid
	}
	for _, c := range r.Context {
		if !utf8.ValidString(c) {
			return ErrInvalid
		}
	}
	for _, field := range r.Details.fields() {
		if !utf8.ValidString(*field) || *field != "" && id.kind != overture {
			return ErrInvalid
		}
	}
	labels, keys, e := names(r.Names)
	if e != nil {
		return e
	}
	if len(labels) == 0 || !countrysearch.Inside(r.Lon, r.Lat) {
		b.skipped++
		return nil
	}
	// A posting holds row<<1, so rows must fit in 31 bits.
	if len(b.rows) >= math.MaxInt32 {
		return ErrInvalid
	}
	row := uint32(len(b.rows))
	seen := map[string]bool{}
	for _, key := range keys {
		seen[key] = true
	}
	context := []string{}
	for _, c := range r.Context {
		c = strings.TrimSpace(c)
		if key := Normalize(c); key != "" && !seen[key] {
			seen[key] = true
			context = append(context, c)
		}
	}
	secondary := strings.Join(context, ", ")

	p := pending{record: uint64(len(b.records)), group: uint64(len(b.groups)), id: id, importance: float32(r.Importance),
		lon: int32(math.Round(r.Lon * 1e7)), lat: int32(math.Round(r.Lat * 1e7)), runes: int32(utf8.RuneCountInString(labels[0].text)), shown: groupNumber(r.Category)}
	b.records = id.append(b.records)
	b.records = appendText(appendText(b.records, r.Category), secondary)
	b.records = binary.AppendUvarint(b.records, uint64(len(labels)))
	for _, l := range labels {
		b.records = appendText(appendText(b.records, l.language), l.text)
	}
	if id.kind == overture {
		for _, field := range r.Details.fields() {
			b.records = appendText(b.records, *field)
		}
	}
	p.recordLen = uint32(uint64(len(b.records)) - p.record)

	// Duplicates share a label, category, secondary and neighbourhood. A road is
	// many ways along its length, so it gets a wider neighbourhood.
	size := 0.05
	if strings.HasPrefix(r.Category, "highway:") {
		size = cellDegrees
	}
	b.groups = appendText(appendText(appendText(b.groups, Normalize(labels[0].text)), r.Category), secondary)
	b.groups = binary.AppendUvarint(b.groups, uint64(size*100))
	b.groups = binary.AppendUvarint(b.groups, uint64(math.Floor((r.Lat-originLat)/size)))
	b.groups = binary.AppendUvarint(b.groups, uint64(math.Floor((r.Lon-originLon)/size)))
	p.groupLen = uint32(uint64(len(b.groups)) - p.group)
	b.rows = append(b.rows, p)

	for _, key := range keys {
		if e := b.addKey(key, row); e != nil {
			return e
		}
		if joined := joinInitials(key); joined != "" {
			if e := b.addKey(joined, row); e != nil {
				return e
			}
		}
	}
	return nil
}

func (b *builder) record(p pending) []byte { return b.records[p.record : p.record+uint64(p.recordLen)] }
func (b *builder) keyOf(p posting) []byte {
	return b.keyText[p.key : uint64(p.key)+uint64(p.length)]
}

// collapse drops duplicate rows, puts the rest in their final order and
// renumbers the postings.
func (b *builder) collapse() []pending {
	order := make([]uint32, len(b.rows))
	for i := range order {
		order[i] = uint32(i)
	}
	slices.SortFunc(order, func(i, j uint32) int {
		x, y := b.rows[i], b.rows[j]
		// The record and point only make the order independent of the input's.
		return cmp.Or(cmp.Compare(y.importance, x.importance), x.id.compare(y.id),
			bytes.Compare(b.record(x), b.record(y)), cmp.Compare(x.lon, y.lon), cmp.Compare(x.lat, y.lat))
	})
	best := make([]uint32, len(order)) // by position: the position that is kept
	positions := make([]uint32, len(order))
	for i := range positions {
		best[i], positions[i] = uint32(i), uint32(i)
	}
	// merge keeps the first of each run of equal positions.
	merge := func(compare func(i, j uint32) int) {
		slices.SortFunc(positions, func(i, j uint32) int { return cmp.Or(compare(i, j), cmp.Compare(i, j)) })
		for n := 1; n < len(positions); n++ {
			if compare(positions[n-1], positions[n]) == 0 {
				best[positions[n]] = best[positions[n-1]]
			}
		}
	}
	// One id is one item, however often it arrives.
	merge(func(i, j uint32) int {
		x, y := b.rows[order[i]], b.rows[order[j]]
		return x.id.compare(y.id)
	})
	positions = slices.DeleteFunc(positions, func(i uint32) bool { return best[i] != i })
	group := func(i uint32) []byte {
		p := b.rows[order[i]]
		return b.groups[p.group : p.group+uint64(p.groupLen)]
	}
	merge(func(i, j uint32) int { return bytes.Compare(group(i), group(j)) })
	final := []pending{}
	renumber := make([]uint32, len(order)) // by input row
	for i, old := range order {
		if int(best[i]) == i {
			renumber[old] = uint32(len(final))
			final = append(final, b.rows[old])
		} else {
			renumber[old] = renumber[order[best[i]]]
		}
	}
	for i := range b.postings {
		b.postings[i].row = renumber[b.postings[i].row]
	}
	b.groups, b.rows = nil, nil
	return final
}

type key struct {
	offset, first uint32 // into keyText and into the postings
	length        uint16
}

// index sorts the postings into distinct keys, each with its row<<1|suffix list.
func (b *builder) index() ([]key, []uint32, error) {
	slices.SortFunc(b.postings, func(x, y posting) int {
		return cmp.Or(bytes.Compare(b.keyOf(x), b.keyOf(y)), cmp.Compare(x.row, y.row), boolOrder(x.suffix, y.suffix))
	})
	keys, list := []key{}, make([]uint32, 0, len(b.postings))
	var last []byte
	for _, p := range b.postings {
		text := b.keyOf(p)
		value := p.row << 1
		if p.suffix {
			value |= 1
		}
		if len(keys) == 0 || !bytes.Equal(text, last) {
			keys = append(keys, key{p.key, uint32(len(list)), p.length})
			last = text
		} else if list[len(list)-1]>>1 == p.row {
			continue // a whole name sorts first and wins over a suffix
		}
		list = append(list, value)
		if uint64(len(list)) >= math.MaxUint32 {
			return nil, nil, ErrInvalid
		}
	}
	b.postings = nil
	return keys, list, nil
}

func boolOrder(a, b bool) int {
	if a == b {
		return 0
	}
	if b {
		return -1
	}
	return 1
}

// match is a row in a table being computed.
type match struct {
	cell, row uint32
	quality   uint8
}

type ranker []pending

func (r ranker) better(a, b match) int {
	x, y := r[a.row], r[b.row]
	// Returned early: this is where a build spends most of its comparisons.
	if c := cmp.Compare(score(b.quality, y.importance), score(a.quality, x.importance)); c != 0 {
		return c
	}
	if c := (rank{x.id, int(x.runes)}).compare(rank{y.id, int(y.runes)}); c != 0 {
		return c
	}
	return cmp.Or(cmp.Compare(a.row, b.row), cmp.Compare(a.quality, b.quality))
}

// reduce keeps the best TopK distinct rows of each cell, cells ascending.
func (r ranker) reduce(in []match) []match {
	slices.SortFunc(in, func(a, b match) int { return cmp.Or(cmp.Compare(a.cell, b.cell), r.better(a, b)) })
	out := in[:0]
	from := 0 // where the current cell starts in out
	for _, m := range in {
		if len(out) > from && out[from].cell != m.cell {
			from = len(out)
		}
		if len(out)-from < TopK && !slices.ContainsFunc(out[from:], func(o match) bool { return o.row == m.row }) {
			out = append(out, m)
		}
	}
	return out
}

func (r ranker) encode(prefix []byte, cells []match) []byte {
	// The national best are each among the best of their own cell.
	national := make([]match, 0, TopK+1)
	for _, m := range cells {
		if i, _ := slices.BinarySearchFunc(national, m, r.better); i < TopK {
			national = slices.Insert(national, i, m)
			national = national[:min(len(national), TopK)]
		}
	}
	count := 0
	for i := range cells {
		if i == 0 || cells[i].cell != cells[i-1].cell {
			count++
		}
	}
	value := func(m match) uint32 {
		if m.quality == suffix {
			return m.row<<1 | 1
		}
		return m.row << 1
	}
	out := appendText(nil, prefix)
	out = binary.AppendUvarint(binary.AppendUvarint(out, uint64(len(national))), uint64(count))
	le := binary.LittleEndian
	for _, m := range national {
		out = le.AppendUint32(out, value(m))
	}
	for i := range cells {
		if i+1 == len(cells) || cells[i+1].cell != cells[i].cell {
			out = le.AppendUint32(le.AppendUint32(out, cells[i].cell), uint32(i+1))
		}
	}
	for _, m := range cells {
		out = le.AppendUint32(out, value(m))
	}
	return out
}

type frame struct {
	length, first int     // prefix bytes; the first key under it
	done          uint32  // postings before this are already in up
	up            []match // candidates of the tables below, and direct postings
}

type builtTable struct {
	prefix  string
	encoded []byte
}

// tables walks the sorted keys keeping one open frame per character boundary of
// the current key. A prefix's postings are one contiguous range, so each posting
// is read once, by the longest prefix that has a table.
func (b *builder) tables(ctx context.Context, rows ranker, keys []key, list []uint32, limit int) ([]builtTable, error) {
	cells := make([]uint32, len(rows))
	for i, r := range rows {
		cells[i] = cellOf(float64(r.lon)/1e7, float64(r.lat)/1e7)
	}
	text := func(i int) []byte { return b.keyText[keys[i].offset : uint64(keys[i].offset)+uint64(keys[i].length)] }
	end := func(i int) uint32 { // of key i's postings
		if i+1 < len(keys) {
			return keys[i+1].first
		}
		return uint32(len(list))
	}
	candidate := func(value uint32, quality uint8) match {
		row := value >> 1
		if value&1 != 0 {
			quality = suffix
		}
		return match{cells[row], row, quality}
	}
	out := []builtTable{}
	stack := []frame{}
	pop := func(until uint32) {
		f := stack[len(stack)-1]
		stack = stack[:len(stack)-1]
		from := keys[f.first].first
		if int(until-from) <= limit {
			return
		}
		for _, v := range list[f.done:until] {
			f.up = append(f.up, candidate(v, start))
		}
		f.up = rows.reduce(f.up)
		// A whole key equal to the prefix is exact here but only a start for any
		// shorter prefix, so it is boosted in the table and not passed up.
		own := f.up
		if int(keys[f.first].length) == f.length {
			own = slices.Clone(f.up)
			for _, v := range list[from:end(f.first)] {
				if v&1 == 0 {
					own = append(own, candidate(v, exact))
				}
			}
			own = rows.reduce(own)
		}
		prefix := text(f.first)[:f.length]
		out = append(out, builtTable{string(prefix), rows.encode(prefix, own)})
		if len(stack) > 0 {
			parent := &stack[len(stack)-1]
			for _, v := range list[parent.done:from] {
				parent.up = append(parent.up, candidate(v, start))
			}
			parent.up = append(parent.up, f.up...)
			parent.done = until
		}
	}
	var previous []byte
	for i := range keys {
		if i%4096 == 0 && ctx.Err() != nil {
			return nil, ctx.Err()
		}
		current := text(i)
		common := 0
		for common < len(previous) && common < len(current) && previous[common] == current[common] {
			common++
		}
		for common > 0 && common < len(current) && !utf8.RuneStart(current[common]) {
			common--
		}
		for len(stack) > 0 && stack[len(stack)-1].length > common {
			pop(keys[i].first)
		}
		for n := common + 1; n <= len(current); n++ {
			if n == len(current) || utf8.RuneStart(current[n]) {
				stack = append(stack, frame{length: n, first: i, done: keys[i].first})
			}
		}
		previous = current
	}
	for len(stack) > 0 {
		pop(uint32(len(list)))
	}
	sort.Slice(out, func(i, j int) bool { return out[i].prefix < out[j].prefix })
	return out, ctx.Err()
}

// keySections front-codes the keys and records where each block starts.
func (b *builder) keySections(keys []key, postings int) (blocks, coded []byte) {
	var previous []byte
	for i, k := range keys {
		text := b.keyText[k.offset : uint64(k.offset)+uint64(k.length)]
		shared := 0
		if i%BlockKeys == 0 {
			blocks = binary.LittleEndian.AppendUint64(blocks, uint64(len(coded)))
			blocks = binary.LittleEndian.AppendUint64(blocks, uint64(k.first))
		} else {
			for shared < len(previous) && shared < len(text) && previous[shared] == text[shared] {
				shared++
			}
		}
		end := postings
		if i+1 < len(keys) {
			end = int(keys[i+1].first)
		}
		coded = binary.AppendUvarint(coded, uint64(shared))
		coded = appendText(coded, text[shared:])
		coded = binary.AppendUvarint(coded, uint64(end-int(k.first)))
		previous = text
	}
	return blocks, coded
}

// wordSection groups the words of the names by the first letter and the length of their sound.
func (b *builder) wordSection(keys []key) (section []byte, count int64) {
	groups := make([][]byte, wordEnds)
	last := ""
	// Every word begins some key, and the keys are in order.
	for _, k := range keys {
		word, _, _ := strings.Cut(string(b.keyText[k.offset:uint64(k.offset)+uint64(k.length)]), " ")
		if word == last || len(word) < wordLeast || len(word) > wordMost || !latin(word) {
			continue
		}
		last = word
		count++
		spoken := sound(word)
		g := &groups[int(spoken[0]-'a')*wordMost+len(spoken)-1]
		*g = append(*g, spoken...)
		if spoken == word {
			word = ""
		}
		*g = appendText(*g, word)
	}
	end := uint32(0)
	for _, g := range groups {
		end += uint32(len(g))
		section = binary.LittleEndian.AppendUint32(section, end)
	}
	return append(section, slices.Concat(groups...)...), count
}

// create writes one new read-only file and syncs it. A file it could not finish
// is removed; one that was already there is left alone.
func create(path string, write func(io.Writer) error) (err error) {
	f, e := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0444)
	if e != nil {
		return ErrInvalid
	}
	defer func() {
		if e := f.Close(); err == nil && e != nil {
			err = ErrInvalid
		}
		if err != nil {
			os.Remove(path)
		}
	}()
	w := bufio.NewWriterSize(f, 1<<20)
	if write(w) != nil || w.Flush() != nil || f.Sync() != nil {
		return ErrInvalid
	}
	return nil
}

func peakRSS() int64 {
	var usage syscall.Rusage
	if syscall.Getrusage(syscall.RUSAGE_SELF, &usage) != nil {
		return 0
	}
	if runtime.GOOS == "linux" {
		return int64(usage.Maxrss) * 1024
	}
	return int64(usage.Maxrss)
}

// Build reads every row once and writes IndexFile, then ManifestFile, into the
// existing directory out. It never overwrites, and a failed build leaves no manifest.
func Build(ctx context.Context, out string, id Identity, rows func(yield func(Row) error) error, o Options) (m Manifest, err error) {
	began := time.Now()
	if ctx.Err() != nil {
		return Manifest{}, ctx.Err()
	}
	if info, e := os.Stat(out); e != nil || !info.IsDir() || !digestPattern.MatchString(id.Source) || id.Overture != "" && !digestPattern.MatchString(id.Overture) || rows == nil {
		return Manifest{}, ErrInvalid
	}
	limit := o.ScanLimit
	if limit <= 0 {
		limit = ScanLimit
	}
	b := &builder{}
	var refused error // kept in case the source drops what yield returned
	e := rows(func(r Row) error {
		if refused == nil {
			if refused = ctx.Err(); refused == nil {
				refused = b.add(r)
			}
		}
		return refused
	})
	if ctx.Err() != nil {
		return Manifest{}, ctx.Err()
	}
	if e != nil {
		return Manifest{}, e
	}
	if refused != nil {
		return Manifest{}, refused
	}
	if len(b.rows) == 0 {
		return Manifest{}, ErrInvalid
	}
	final := b.collapse()
	places := []uint32{}
	for i, r := range final {
		if r.id.kind == overture {
			places = append(places, uint32(i))
		}
	}
	// Overture places and the file they are from come together or not at all.
	if (len(places) > 0) != (id.Overture != "") {
		return Manifest{}, ErrInvalid
	}
	slices.SortFunc(places, func(i, j uint32) int { return final[i].id.compare(final[j].id) })
	keys, list, e := b.index()
	if e != nil {
		return Manifest{}, e
	}
	tables, e := b.tables(ctx, final, keys, list, limit)
	if e != nil {
		return Manifest{}, e
	}
	blocks, coded := b.keySections(keys, len(list))
	words, wordCount := b.wordSection(keys)
	view := b.placeSection(final)

	var records, tableBytes uint64
	for _, r := range final {
		records += uint64(r.recordLen)
	}
	for _, t := range tables {
		tableBytes += uint64(len(t.encoded))
	}
	le := binary.LittleEndian
	header := []byte(FormatMagic)
	for _, n := range []int{len(final), len(keys), len(blocks) / blockBytes, len(tables)} {
		header = le.AppendUint32(header, uint32(n))
	}
	at := uint64(headerBytes)
	header = le.AppendUint64(header, at)
	for _, size := range []uint64{rowBytes * uint64(len(final)), records, uint64(len(blocks)), uint64(len(coded)), 4 * uint64(len(list)), 8 * uint64(len(tables)), tableBytes, 4 * uint64(len(places)), uint64(len(words)), uint64(len(view))} {
		at += size
		header = le.AppendUint64(header, at)
	}

	index := filepath.Join(out, IndexFile)
	hash := sha256.New()
	if e = create(index, func(file io.Writer) error {
		w := io.MultiWriter(file, hash)
		var failed error
		var scratch []byte
		write := func(p []byte) {
			if failed == nil {
				_, failed = w.Write(p)
			}
		}
		write(header)
		offset := uint64(0)
		for _, r := range final {
			scratch = le.AppendUint32(scratch[:0], uint32(r.lon))
			scratch = le.AppendUint32(scratch, uint32(r.lat))
			scratch = le.AppendUint32(scratch, math.Float32bits(r.importance))
			scratch = le.AppendUint32(scratch, 0)
			write(le.AppendUint64(scratch, offset))
			offset += uint64(r.recordLen)
		}
		for _, r := range final {
			write(b.record(r))
		}
		write(blocks)
		write(coded)
		for _, v := range list {
			scratch = le.AppendUint32(scratch[:0], v)
			write(scratch)
		}
		offset = 0
		for _, t := range tables {
			scratch = le.AppendUint64(scratch[:0], offset)
			write(scratch)
			offset += uint64(len(t.encoded))
		}
		for _, t := range tables {
			write(t.encoded)
		}
		for _, v := range places {
			write(le.AppendUint32(scratch[:0], v))
		}
		write(words)
		write(view)
		return errors.Join(failed, ctx.Err())
	}); e != nil {
		return Manifest{}, cmp.Or(ctx.Err(), e)
	}
	defer func() {
		if err != nil {
			os.Remove(index)
		}
	}()
	m = Manifest{Identity: id, IndexRecipe: Recipe(), IndexSHA: hex.EncodeToString(hash.Sum(nil)), Bytes: int64(at),
		RowsRead: b.read, RowsSkipped: b.skipped, Rows: int64(len(final)), OvertureRows: int64(len(places)), Keys: int64(len(keys)), Postings: int64(len(list)), Tables: int64(len(tables)), Words: wordCount,
		BuildSeconds: time.Since(began).Seconds(), PeakRSSBytes: peakRSS()}
	raw, e := json.Marshal(m)
	if e != nil {
		return Manifest{}, ErrInvalid
	}
	if ctx.Err() != nil {
		return Manifest{}, ctx.Err()
	}
	if e = create(filepath.Join(out, ManifestFile), func(w io.Writer) error {
		_, e := w.Write(raw)
		return e
	}); e != nil {
		return Manifest{}, e
	}
	directory, e := os.Open(out)
	if e == nil {
		e = errors.Join(directory.Sync(), directory.Close())
	}
	if e != nil {
		os.Remove(filepath.Join(out, ManifestFile))
		return Manifest{}, ErrInvalid
	}
	return m, nil
}
