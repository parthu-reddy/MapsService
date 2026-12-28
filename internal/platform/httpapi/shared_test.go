package httpapi

import "testing"

func TestAnETagHeaderNamesATagInAnyOfItsForms(t *testing.T) {
	for header, want := range map[string]bool{`"a"`: true, `W/"a"`: true, `"b", "a"`: true, `"b",W/"a" `: true, `*`: true, ``: false, `"b"`: false, `a`: false, `"ab"`: false, `"a" "b"`: false} {
		if MatchesETag(header, `"a"`) != want {
			t.Errorf("%s: want %v", header, want)
		}
	}
}

func TestOnlyWholeEscapesAndPairedSurrogatesAreValid(t *testing.T) {
	for text, want := range map[string]bool{
		`"plain"`: true, `"\n\\u12"`: true, `"\u0041"`: true, `"\ud83d\ude00"`: true, `"\uD83D\uDE00 and \u00e9"`: true,
		`\`: false, `"\u12`: false, `"\u12g4"`: false, `"\ude00"`: false, `"\ud83d"`: false, `"\ud83dx\ude00"`: false, `"\ud83d\n12345"`: false,
		`"\ud83d\u0041"`: false, `"\ud83d\ud83d"`: false, `"\ud83d\uzzzz"`: false, `"\ud83d\ude0`: false,
	} {
		if ValidEscapes([]byte(text)) != want {
			t.Errorf("%s: want %v", text, want)
		}
	}
}
