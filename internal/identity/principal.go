package identity

import (
	"context"
	"net/http"
	"sync"
	"time"

	"mapsservice.local/maps/internal/access"
)

// Principal has no JSON constructor or exported authority fields. Only a
// current BFF session yields a subject; request headers/body/provider role
// claims cannot populate it. Resolve again for every protected request.
type Principal struct {
	issuer, subject string
	mfa             bool
	expires         time.Time
	// renewal is shared by every copy of a Java decision, so a renewed decision is
	// reused rather than taken again. It is nil for a principal that cannot renew.
	renewal *renewal
	// pass is there only for a request that ForServices marked.
	pass servicesPass
}

// renewalSpacing is the least time between two Java checks for one decision.
// A renewal happens only once the previous decision expired (about 750 ms), so
// a normal request never waits; a decision Java returns already near expiry
// cannot make a caller loop on Java. The request deadline bounds the total.
const renewalSpacing = 250 * time.Millisecond

type renewal struct {
	adapter            *JavaAdapter
	relayID, sessionID string
	mu                 sync.Mutex
	current            Principal
	checked            time.Time
}

func (p Principal) Authority() (string, string, bool, time.Time) {
	return p.issuer, p.subject, p.mfa, p.expires
}

// latest returns the newest decision shared with p.
func (p Principal) latest() Principal {
	if p.renewal == nil {
		return p
	}
	p.renewal.mu.Lock()
	defer p.renewal.mu.Unlock()
	return p.renewal.current
}

// renewable binds a Java decision to the relay and session it was taken for.
func (a *JavaAdapter) renewable(p Principal, relayID, sessionID string) Principal {
	if p.subject == "" {
		return p
	}
	p.renewal = &renewal{adapter: a, relayID: relayID, sessionID: sessionID, checked: a.now()}
	p.renewal.current = p
	return p
}

// Renew implements access.Renewer. It returns the shared decision while that is
// still valid, otherwise takes one fresh Java decision for the same relay. The
// fresh decision must name the same subject and session; a session that ended
// is ErrUnauthenticated and an unreachable Java is ErrUnavailable. Renewal is not
// charged to the actor quota again: the request was admitted once.
func (p Principal) Renew(ctx context.Context) (access.Identity, error) {
	r := p.renewal
	if r == nil {
		return nil, access.ErrUnauthenticated
	}
	r.mu.Lock()
	defer r.mu.Unlock()
	a := r.adapter
	if a.now().Before(r.current.expires) {
		return r.current, nil
	}
	if wait := renewalSpacing - a.now().Sub(r.checked); wait > 0 {
		pause := time.NewTimer(wait)
		select {
		case <-pause.C:
		case <-ctx.Done():
			pause.Stop()
			return nil, access.ErrUnavailable
		}
	}
	r.checked = a.now()
	started, stage := time.Now(), "relay_load"
	ctx, cancel := context.WithTimeout(ctx, javaCallLimit)
	defer cancel()
	current, principal, err := a.currentRelay(ctx, r.relayID, &stage)
	if err == nil && (principal.subject != r.current.subject || current.SessionID != r.sessionID) {
		err = access.ErrUnauthenticated
	}
	javaDiagnostic(ctx, "renew", stage, javaCause(err), started)
	if err != nil {
		return nil, err
	}
	principal.renewal = r
	r.current = principal
	return principal, nil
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
	return Principal{issuer: b.config.Issuer, subject: s.subject, mfa: s.mfa, expires: expires}, nil
}
