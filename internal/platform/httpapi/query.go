package httpapi

import (
	"net/http"
	"net/url"
)

func ParseQuery(r *http.Request) (url.Values, error) { return url.ParseQuery(r.URL.RawQuery) }
