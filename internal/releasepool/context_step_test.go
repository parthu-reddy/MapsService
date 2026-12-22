package releasepool

import (
	"encoding/json"
	"testing"
	"time"
)

// The startup document carries this context, so an expiry that moved on every request would give it a new ETag every
// time. The expiry moves in steps instead, and is never later than the session window allows.
func TestContextExpiryMovesInSteps(t *testing.T) {
	m, _, ss := setup(t)
	warm(t, m, ss[0])
	h, err := m.Handler("/api/v1/release/")
	if err != nil {
		t.Fatal(err)
	}
	step := m.window / 24
	start := time.Now().Truncate(step).Add(step)
	expiry := func(at time.Time) time.Time {
		t.Helper()
		m.clock = func() time.Time { return at }
		w := get(t, h, "/api/v1/release/v1/context")
		var v struct {
			Expires time.Time `json:"expires_at_utc"`
		}
		if w.Code != 200 || json.Unmarshal(w.Body.Bytes(), &v) != nil {
			t.Fatal(w.Code, w.Body)
		}
		if v.Expires.After(at.Add(m.window)) || !v.Expires.After(at.Add(m.window-step)) {
			t.Fatal("expiry outside its step", at, v.Expires)
		}
		return v.Expires
	}
	first := expiry(start)
	if !first.Equal(expiry(start.Add(step - time.Nanosecond))) {
		t.Fatal("the expiry moved within one step")
	}
	if !expiry(start.Add(step)).Equal(first.Add(step)) {
		t.Fatal("the expiry did not move with the next step")
	}
}
