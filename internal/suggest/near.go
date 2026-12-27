package suggest

import (
	"cmp"
	"context"
	"encoding/binary"
	"math/bits"
	"slices"
	"strings"
)

// The second pass: names whose words are spelled almost like the typed ones. Words are compared by their letters and
// by their sound, so "kirthi" meets "keerthi". It reads the word section, which holds every Latin word of every name by
// the first letter and the length of its sound: a typed word is compared with the few thousand that could be it.
const (
	wordLeast, wordMost = 3, 32 // letters of a word in the word section
	anchors             = 3     // typed words whose neighbours are looked up; the rarest one is read
	anchorWords         = 2048  // a word with more neighbours than this says too little to start from
)

// wrongLetters is how many letters of a typed word may be wrong. Two swapped neighbours are one mistake.
func wrongLetters(letters int) int {
	switch {
	case letters < 4:
		return 0
	case letters < 8:
		return 1
	}
	return 2
}

func latin(word string) bool {
	for i := 0; i < len(word); i++ {
		if word[i] < 'a' || word[i] > 'z' {
			return false
		}
	}
	return word != ""
}

// sound writes what Indian names spell in several ways in one: ee and i, oo and u, th and t, and doubled letters once.
func sound(word string) string {
	out := make([]byte, 0, wordMost)
	for i := 0; i < len(word); i++ {
		c := word[i]
		if i+1 < len(word) {
			switch pair := word[i : i+2]; {
			case pair == "ee":
				c, i = 'i', i+1
			case pair == "oo":
				c, i = 'u', i+1
			case pair == "th":
				i++
			}
		}
		if len(out) == 0 || out[len(out)-1] != c {
			out = append(out, c)
		}
	}
	return string(out)
}

func letters(word string) (set uint32) {
	for i := 0; i < len(word); i++ {
		set |= 1 << (word[i] - 'a')
	}
	return set
}

// mistakes counts the wrong, missing, extra and swapped letters between a typed word and another, or the start of
// another when prefix is set; false above most. Both are at most wordMost long.
func mistakes(typed, word string, most int, prefix bool) (int, bool) {
	if d := len(word) - len(typed); d < -most || d > most && !prefix {
		return 0, false
	}
	var rows [3][wordMost + 1]int
	before, last, now := &rows[0], &rows[1], &rows[2]
	for j := range len(word) + 1 {
		last[j] = j
	}
	for i := 1; i <= len(typed); i++ {
		now[0] = i
		least := i
		for j := 1; j <= len(word); j++ {
			d := last[j-1]
			if typed[i-1] != word[j-1] {
				d++
			}
			d = min(d, last[j]+1, now[j-1]+1)
			if i > 1 && j > 1 && typed[i-1] == word[j-2] && typed[i-2] == word[j-1] {
				d = min(d, before[j-2]+1)
			}
			now[j] = d
			least = min(least, d)
		}
		if least > most {
			return 0, false
		}
		before, last, now = last, now, before
	}
	d := last[len(word)]
	if prefix {
		d = slices.Min(last[:len(word)+1])
	}
	return d, d <= most
}

// typedWord is one word of a query, ready to be compared.
type typedWord struct {
	text, sound string
	most        int
	set         uint32 // letters of the sound
	open        bool   // it is still being typed, so it may be the start of a word
}

func newTypedWord(text string, open bool) typedWord {
	w := typedWord{text: text, open: open}
	if latin(text) && len(text) <= wordMost {
		w.sound, w.most = sound(text), wrongLetters(len(text))
		w.set = letters(w.sound)
	}
	return w
}

// against counts the mistakes between the typed word and a word of a name. The first letter, or the first sound, must
// be right. Anything but Latin letters must be exactly right.
func (w typedWord) against(word string) (int, bool) {
	if word == w.text || w.open && strings.HasPrefix(word, w.text) {
		return 0, true
	}
	if w.sound == "" || !latin(word) || len(word) > wordMost {
		return 0, false
	}
	return w.spelled(word, sound(word))
}

func (w typedWord) spelled(word, spoken string) (int, bool) {
	if word[0] != w.text[0] && spoken[0] != w.sound[0] {
		return 0, false
	}
	best, found := w.most+1, false
	if d, ok := mistakes(w.sound, spoken, w.most, w.open); ok {
		best, found = d, true
	}
	if d, ok := mistakes(w.text, word, w.most, w.open); ok && d < best {
		best, found = d, true
	}
	return best, found
}

// wordEnds is the size of the word section's directory: one end for each first letter and length.
const wordEnds = 26 * wordMost

// neighbours lists the words of the index that the typed word could mean; false when there are too many to help.
func (v view) neighbours(w typedWord) ([]string, bool, error) {
	out := []string{}
	least, most := max(len(w.sound)-w.most, 1), len(w.sound)+w.most
	if w.open {
		most = wordMost
	}
	letter := int(w.sound[0] - 'a')
	end := func(i int) uint64 {
		if i < 0 {
			return 0
		}
		return uint64(binary.LittleEndian.Uint32(v.words[4*i:]))
	}
	text := v.words[4*wordEnds:]
	for n := least; n <= min(most, wordMost); n++ {
		i := letter*wordMost + n - 1
		from, to := end(i-1), end(i)
		if from > to || to > uint64(len(text)) {
			return nil, false, ErrUnavailable
		}
		c := cursor{b: text[from:to]}
		for len(c.b) > 0 {
			spoken := c.take(uint64(n))
			word := c.text()
			if c.bad {
				return nil, false, ErrUnavailable
			}
			if len(word) == 0 {
				word = spoken
			}
			var set uint32
			for _, b := range spoken {
				set |= 1 << ((b - 'a') & 31)
			}
			// Each wrong letter can hide one letter of the typed word. The words themselves are compared as well, and
			// one letter there can change two of the sound.
			if bits.OnesCount32(w.set&^set) > 2*w.most {
				continue
			}
			if len(word) > wordMost || !latin(string(word)) {
				return nil, false, ErrUnavailable
			}
			if _, ok := w.spelled(string(word), string(spoken)); ok {
				if len(out) == anchorWords {
					return nil, false, nil
				}
				out = append(out, string(word))
			}
		}
	}
	return out, true, nil
}

// span is where the postings of the names with one word at some place begin and end.
func (v view) span(word string) (from, to uint64, err error) {
	// The next byte after a space bounds "word" and "word …".
	for i, edge := range []string{word, word + "!"} {
		r, e := v.seek([]byte(edge))
		if e != nil {
			return 0, 0, e
		}
		at := uint64(len(v.postings) / 4)
		for r.next() {
			if string(r.key) >= edge {
				at = r.posting
				break
			}
		}
		if r.c.bad {
			return 0, 0, ErrUnavailable
		}
		if i == 0 {
			from = at
		} else {
			to = at
		}
	}
	if from > to {
		return 0, 0, ErrUnavailable
	}
	return from, to, nil
}

// anchor is one typed word with the rows of every word it could mean.
type anchor struct {
	spans [][2]uint64
	rows  uint64
}

func (v view) anchor(w typedWord) (*anchor, error) {
	words, few, e := v.neighbours(w)
	if e != nil || !few {
		return nil, e
	}
	a := &anchor{}
	for _, word := range words {
		from, to, e := v.span(word)
		if e != nil {
			return nil, e
		}
		if from < to {
			a.spans, a.rows = append(a.spans, [2]uint64{from, to}), a.rows+to-from
		}
	}
	return a, nil
}

// misspelt is a row whose name has every typed word, nearly.
type misspelt struct {
	scored
	wrong int
}

// worth is the score, less for each wrong letter: one letter more does not send the place here behind one far away.
func (m misspelt) worth() float64 { return m.score / float64(1+m.wrong) }

// near adds to the hits the places whose name is spelled almost as typed, those worth most first. Words after the name may name the locality, as they may in find; the hits from the given one on were found
// like that, with every word spelled as typed.
func (p *picked) near(ctx context.Context, words []string, placed int) error {
	typed := make([]typedWord, len(words))
	for i, w := range words {
		typed[i] = newTypedWord(w, i == len(words)-1)
	}
	known := map[int]*anchor{} // by the word's place; nil where it is no start
	before, room := len(p.hits), p.limit
	defer func() { p.limit = room }()
	for k := len(words); k >= 1 && len(p.hits) == before; k-- {
		if k < len(words) && before >= room {
			break
		}
		if k == len(words) && before > placed {
			p.limit = before + room // some may go before those that are there
		} else {
			p.limit = room
		}
		// The longest words are the rarest, and the only ones that may hold a mistake.
		order := []int{}
		for i := range k {
			if typed[i].most > 0 {
				order = append(order, i)
			}
		}
		slices.SortStableFunc(order, func(i, j int) int { return cmp.Compare(len(words[j]), len(words[i])) })
		var start *anchor
		for _, i := range order[:min(len(order), anchors)] {
			a, asked := known[i]
			if !asked {
				var e error
				if a, e = p.v.anchor(typed[i]); e != nil {
					return e
				}
				known[i] = a
			}
			if a != nil && (start == nil || a.rows < start.rows) {
				start = a
			}
			if ctx.Err() != nil {
				return ctx.Err()
			}
		}
		if start == nil || start.rows == 0 {
			continue
		}
		var centres [][2]float64
		if k < len(words) {
			var e error
			if centres, e = p.v.centres(ctx, strings.Join(words[k:], " "), p.q.Bias); e != nil {
				return e
			}
		}
		found, e := p.v.spelledNearly(start, typed[:k], p.q.Bias)
		if e != nil {
			return e
		}
		for i := range found {
			s := &found[i]
			if k < len(words) && !said(words[k:], string(s.secondary)) && !slices.ContainsFunc(centres, func(c [2]float64) bool {
				return distanceKM(c, [2]float64{s.lon, s.lat}) <= nearKM
			}) {
				continue
			}
			if e := p.add(&s.scored, true); e != nil {
				return e
			}
			if len(p.hits) >= p.limit {
				break
			}
		}
		if k == len(words) {
			p.forward(placed, before, found)
		}
	}
	return nil
}

// forward moves the near hits, which begin at from, before the first hit since placed that is worth less.
func (p *picked) forward(placed, from int, found []misspelt) {
	worth := map[uint32]float64{}
	for _, m := range found {
		worth[m.row] = m.worth()
	}
	for i := from; i < len(p.hits); i++ {
		h := p.hits[i]
		at := slices.IndexFunc(p.hits[placed:i], func(o hit) bool { return !o.near && o.score < worth[h.row] })
		if at < 0 {
			continue
		}
		at += placed
		copy(p.hits[at+1:i+1], p.hits[at:i])
		p.hits[at] = h
	}
}

// spelledNearly reads the rows of an anchor, best first, and keeps those whose name has every typed word.
func (v view) spelledNearly(a *anchor, typed []typedWord, bias *[2]float64) ([]misspelt, error) {
	rows := make([]match, 0, a.rows)
	for _, s := range a.spans {
		for i := s[0]; i < s[1]; i++ {
			value := v.value(i)
			m := match{row: value >> 1, quality: start}
			if value&1 != 0 {
				m.quality = suffix
			}
			rows = append(rows, m)
		}
	}
	ranked, e := v.scored(rows, bias)
	if e != nil {
		return nil, e
	}
	best(ranked)
	out := []misspelt{}
	for _, s := range ranked[:min(len(ranked), named)] {
		if e := v.record(&s); e != nil {
			return nil, e
		}
		if wrong, whole, ok := s.nearly(typed); ok {
			if whole {
				s.score *= QualityExact / QualityStart // as for a name spelled as typed
			}
			out = append(out, misspelt{s, wrong})
		}
	}
	if s := out; len(s) > 1 {
		slices.SortStableFunc(s, func(a, b misspelt) int {
			return cmp.Or(cmp.Compare(b.worth(), a.worth()), cmp.Compare(a.wrong, b.wrong), a.rank.compare(b.rank))
		})
	}
	return out, nil
}

// nearly counts the wrong letters of the row's best label, and says whether that label has no other word; false when
// no label has every typed word.
func (s *scored) nearly(typed []typedWord) (int, bool, bool) {
	best, complete, found := 0, false, false
	c := s.labelBytes
	for i := uint64(0); i < s.labels; i++ {
		c.text()
		have := strings.Fields(Normalize(string(c.text())))
		wrong, all := 0, true
		for _, w := range typed {
			least, ok := 0, false
			for _, h := range have {
				if d, near := w.against(h); near && (!ok || d < least) {
					least, ok = d, true
				}
			}
			if all = ok; !all {
				break
			}
			wrong += least
		}
		if all && (!found || wrong < best) {
			best, complete, found = wrong, len(have) == len(typed), true
		}
	}
	return best, complete, found
}
