package httpapi

import (
	"math"
	"strconv"
	"strings"
)

// MatchETag reports whether an If-None-Match header names the strong ETag of the representation about to be sent.
func MatchETag(header, etag string) bool {
	for _, s := range strings.Split(header, ",") {
		s = strings.TrimSpace(s)
		if s == "*" || strings.TrimPrefix(s, "W/") == etag {
			return true
		}
	}
	return false
}

// EncodingQuality is the weight an Accept-Encoding header gives a coding; 0 refuses it.
func EncodingQuality(header, encoding string) float64 {
	if header == "" {
		if encoding == "identity" {
			return 1
		}
		return 0
	}
	wild := -1.0
	for _, item := range strings.Split(header, ",") {
		p := strings.Split(item, ";")
		name := strings.ToLower(strings.TrimSpace(p[0]))
		q := 1.0
		if len(p) > 1 {
			v := strings.TrimSpace(p[1])
			if !strings.HasPrefix(v, "q=") {
				q = 0
			} else {
				f, e := strconv.ParseFloat(strings.TrimPrefix(v, "q="), 64)
				if e != nil || math.IsNaN(f) || math.IsInf(f, 0) || f < 0 || f > 1 {
					q = 0
				} else {
					q = f
				}
			}
		}
		if name == encoding {
			return q
		}
		if name == "*" {
			wild = q
		}
	}
	if encoding == "identity" {
		if wild == 0 {
			return 0
		}
		return 1
	}
	if wild >= 0 {
		return wild
	}
	return 0
}
