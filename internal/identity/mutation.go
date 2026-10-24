package identity

import "net/http"

// AuthorizeMutation verifies current cookie session, exact configured origin
// and the session-bound CSRF proof. It confers no domain scope or resource grant.
func (b *BFF) AuthorizeMutation(r *http.Request) bool {
	s, ok, err := b.current(r)
	return err == nil && ok && r.Header.Get("Origin") == b.config.PublicOrigin && equal(s.csrf, r.Header.Get("X-CSRF-Token"))
}
