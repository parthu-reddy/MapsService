package suggest

import (
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"strings"
	"unicode"
	"unicode/utf8"

	"golang.org/x/text/cases"
	"golang.org/x/text/unicode/norm"
)

// normaliseRules names the steps in normalise; change it when they change, so
// that an index built with the old ones is refused.
const normaliseRules = "nfkc,fold,drop-cf-apostrophes,drop-latin-mn,ascii-digits,letters-marks-numbers"

// soundRules names the steps in sound, for the same reason.
const soundRules = "ee-i,oo-u,th-t,doubled-once"

// Normalize returns the searchable form of a name or query.
func Normalize(s string) string {
	out := normalise(s)
	// The library's composition can mistake a rune beyond 16 bits for a smaller
	// one, and the result then needs a second pass to settle.
	if strings.ContainsFunc(s, func(r rune) bool { return r > 0xffff }) {
		out = normalise(out)
	}
	return out
}

func normalise(s string) string {
	if out, ok := plain(s); ok {
		return out
	}
	s = cases.Fold().String(norm.NFKC.String(s))
	var b strings.Builder
	latin, space := false, false
	// Decomposed, so that a mark can be judged by the letter under it.
	for _, r := range norm.NFKD.String(s) {
		// The library folds Cherokee back and forth; Unicode folds it to capitals.
		switch {
		case r >= 0xab70 && r <= 0xabbf:
			r -= 0xab70 - 0x13a0
		case r >= 0x13f8 && r <= 0x13fd:
			r -= 8
		}
		switch {
		case unicode.Is(unicode.Cf, r) || r == '\'' || r == '’' || r == 'ʼ' || r == '`':
			continue
		case unicode.Is(unicode.Mn, r):
			if latin {
				continue
			}
		case unicode.IsDigit(r):
			r, latin = asciiDigit(r), false
		case unicode.IsLetter(r) || unicode.IsNumber(r):
			latin = unicode.Is(unicode.Latin, r)
		case unicode.IsMark(r):
		default:
			latin, space = false, b.Len() > 0
			continue
		}
		if space {
			b.WriteByte(' ')
			space = false
		}
		b.WriteRune(r)
	}
	return norm.NFKC.String(b.String())
}

// plain is normalise for ASCII, which most names are; false for anything else.
func plain(s string) (string, bool) {
	out, space := make([]byte, 0, len(s)), false
	for i := 0; i < len(s); i++ {
		c := s[i]
		switch {
		case c >= utf8.RuneSelf:
			return "", false
		case c >= 'A' && c <= 'Z':
			c += 'a' - 'A'
		case c == '\'' || c == '`':
			continue
		case !(c >= 'a' && c <= 'z' || c >= '0' && c <= '9'):
			space = len(out) > 0
			continue
		}
		if space {
			out, space = append(out, ' '), false
		}
		out = append(out, c)
	}
	return string(out), true
}

// Every range of decimal digits starts at a zero and holds whole tens.
func asciiDigit(r rune) rune {
	for _, t := range unicode.Nd.R16 {
		if r >= rune(t.Lo) && r <= rune(t.Hi) {
			return '0' + (r-rune(t.Lo))%10
		}
	}
	for _, t := range unicode.Nd.R32 {
		if r >= rune(t.Lo) && r <= rune(t.Hi) {
			return '0' + (r-rune(t.Lo))%10
		}
	}
	return r
}

// Recipe identifies everything that decides which key matches which query:
// format, normalisation (with its Unicode version), ranking constants, and the groups of the places on the map.
func Recipe() string {
	h := sha256.Sum256(fmt.Appendf(nil, "%s|%s|%s|unicode %s,%s,%s|%d %d %d %d %d %d|%g %g %g %g %g|cells %g %g %g %d %d|%x",
		FormatMagic, normaliseRules, soundRules, unicode.Version, norm.Version, cases.UnicodeVersion,
		MaxQueryBytes, MaxRawBytes, MaxLimit, TopK, BlockKeys, ScanLimit,
		QualityExact, QualityStart, QualitySuffix, WeightFloor, DecayKM,
		cellDegrees, originLon, originLat, lonCells, latCells, sha256.Sum256(groupsJSON)))
	return hex.EncodeToString(h[:])
}
