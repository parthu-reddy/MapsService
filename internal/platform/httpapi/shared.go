package httpapi

import (
	"encoding/json"
	"net/http"
	"strconv"
	"strings"
)

// MatchesETag says whether an If-None-Match or If-Match header names etag; a weak tag counts as its strong one.
func MatchesETag(raw, etag string) bool {
	for _, v := range strings.Split(raw, ",") {
		v = strings.TrimSpace(v)
		if v == "*" || strings.TrimPrefix(v, "W/") == etag {
			return true
		}
	}
	return false
}

// ValidEscapes says whether every \u escape of a JSON text is whole and every surrogate has its partner. Go's decoder would put a replacement character there.
func ValidEscapes(raw []byte) bool {
	for i := 0; i < len(raw); i++ {
		if raw[i] != '\\' {
			continue
		}
		i++
		if i >= len(raw) {
			return false
		}
		if raw[i] != 'u' {
			continue
		}
		if i+4 >= len(raw) {
			return false
		}
		n, e := strconv.ParseUint(string(raw[i+1:i+5]), 16, 16)
		if e != nil {
			return false
		}
		i += 4
		if n >= 0xdc00 && n <= 0xdfff {
			return false
		}
		if n >= 0xd800 && n <= 0xdbff {
			if i+6 >= len(raw) || raw[i+1] != '\\' || raw[i+2] != 'u' {
				return false
			}
			low, e := strconv.ParseUint(string(raw[i+3:i+7]), 16, 16)
			if e != nil || low < 0xdc00 || low > 0xdfff {
				return false
			}
			i += 6
		}
	}
	return true
}

// Reply answers 200 with a document that no cache may keep.
func Reply(w http.ResponseWriter, value any) {
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(value)
}

// StatusCause names a failed answer for the log: its own error code, or else a word for its status.
func StatusCause(code string, status int) string {
	switch {
	case code != "":
		return code
	case status == http.StatusTooManyRequests:
		return "capacity_busy"
	case status >= 500:
		return "dependency_unavailable"
	}
	return "request_rejected"
}
