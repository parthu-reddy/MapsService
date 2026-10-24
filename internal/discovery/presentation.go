package discovery

import (
	"regexp"
	"sort"
	"strings"
	"unicode"
)

// Language is an ordered, bounded presentation preference, never a relevance
// score or a claim that the search corpus supports that language. The accepted
// syntax is a deliberate subset: primary language plus optional script/region.
var languageTag = regexp.MustCompile(`^[a-z]{2,3}(?:-[a-z]{4})?(?:-(?:[a-z]{2}|[0-9]{3}))?$`)

func Languages(raw string) ([]string, error) {
	if raw == "" {
		return nil, nil
	}
	if len(raw) > 47 {
		return nil, problem(400, "INVALID_LANGUAGE")
	}
	parts := strings.Split(strings.ToLower(raw), ",")
	if len(parts) > 3 {
		return nil, problem(400, "INVALID_LANGUAGE")
	}
	seen := map[string]bool{}
	for _, p := range parts {
		if !languageTag.MatchString(p) || seen[p] {
			return nil, problem(400, "INVALID_LANGUAGE")
		}
		seen[p] = true
	}
	return parts, nil
}

type Label struct {
	Text     string  `json:"text"`
	Language *string `json:"language"`
	Basis    string  `json:"basis"`
}

type Interpretation struct {
	Method          string `json:"method"`
	Confidence      string `json:"confidence"`
	AddressVerified bool   `json:"address_verified"`
	Ambiguity       string `json:"ambiguity"`
	CoverageRule    string `json:"coverage_rule"`
}

func named(s string) bool {
	if strings.TrimSpace(s) == "" {
		return false
	}
	for _, r := range s {
		if unicode.IsControl(r) {
			return false
		}
	}
	return true
}

func label(f Feature, prefs []string) Label {
	// Match language tags without rewriting or modifying original source names.
	keys := make([]string, 0, len(f.Names))
	for k := range f.Names {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	for _, pref := range prefs {
		for tag := pref; tag != ""; {
			for _, k := range keys {
				if strings.EqualFold(k, "name:"+tag) && named(f.Names[k]) {
					text := f.Names[k]
					lang := tag
					return Label{text, &lang, "preferred_name"}
				}
			}
			i := strings.LastIndexByte(tag, '-')
			if i < 0 {
				break
			}
			tag = tag[:i]
		}
	}
	if f.Name != nil && named(*f.Name) {
		return Label{*f.Name, nil, "source_name"}
	}
	// An alternate name with no requested language still has deterministic order.
	for _, k := range keys {
		if strings.HasPrefix(k, "name:") && named(f.Names[k]) {
			lang := strings.ToLower(strings.TrimPrefix(k, "name:"))
			if languageTag.MatchString(lang) {
				return Label{f.Names[k], &lang, "alternate_name"}
			}
		}
	}
	return Label{"Unnamed feature (" + f.ID + ")", nil, "typed_identity"}
}

func present(v any, prefs []string, method string) any {
	p, ok := v.(Page)
	if !ok {
		return v
	}
	p.Interpretation = &Interpretation{method, "unassessed", false, "not_resolved", "full_canonical_geometry"}
	for i := range p.Features {
		l := label(p.Features[i], prefs)
		p.Features[i].Label = &l
	}
	return p
}
