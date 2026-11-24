package identity

import (
	"net/http"
	"testing"
)

// EdgeFixture exposes the in-memory trusted-gateway fixture to the external
// identity_test package. Those tests compose the real internal/edge handlers,
// and edge imports identity, so they cannot live in package identity itself.
type EdgeFixture struct {
	Adapter *JavaAdapter
	// Cookie is a signed-in relay session; pass "" for an anonymous request.
	Cookie string
	CSRF   string
	f      *javaFixture
}

func NewEdgeFixture(t *testing.T) EdgeFixture {
	f, a, _, cookie, state := adapterFixture(t)
	return EdgeFixture{Adapter: a, Cookie: cookie, CSRF: state.CSRF, f: f}
}

// Request builds a request that arrives over the verified gateway mTLS peer.
func (e EdgeFixture) Request(method, path, cookie string) *http.Request {
	return peerRequest(e.f, e.Adapter, method, path, cookie)
}

// AuthorityCalls counts current-identity decisions made by the Java fixture.
func (e EdgeFixture) AuthorityCalls() int32 { return e.f.calls.Load() }
