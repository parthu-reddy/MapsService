package routinggraph

import (
	"net/http"
	"time"
)

// engineClient is the client every pool uses to reach its engine: the pool's own transport and a redirect returned,
// never followed. The engine runs as one replica (tests/deploy/test_national_services.py derives the count from
// CountryEngineSlots and the engine's worker threads), so one keep-alive connection per slot is all it needs.
func engineClient(transport *http.Transport, timeout time.Duration) *http.Client {
	return &http.Client{Transport: transport, Timeout: timeout, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
}
