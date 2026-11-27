package identity

import (
	"net/http"
	"time"
)

// Principal has no JSON constructor or exported authority fields. Only a
// current BFF session yields a subject; request headers/body/provider role
// claims cannot populate it. Resolve again for every protected request.
type Principal struct {
	issuer, subject string
	mfa             bool
	expires         time.Time
}

func (p Principal) Authority() (string, string, bool, time.Time) {
	return p.issuer, p.subject, p.mfa, p.expires
}
func (b *BFF) Resolve(r *http.Request) (Principal, error) {
	s, ok, err := b.current(r)
	if err != nil {
		return Principal{}, err
	}
	if !ok {
		return Principal{}, nil
	}
	expires := s.expires
	if idle := s.lastRead.Add(IdleTTL); idle.Before(expires) {
		expires = idle
	}
	return Principal{b.config.Issuer, s.subject, s.mfa, expires}, nil
}
