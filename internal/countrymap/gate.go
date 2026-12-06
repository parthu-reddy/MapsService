package countrymap

import (
	"net/http"
	"time"
)

// admit bounds concurrent native tile reads: four in flight, sixteen queued for at most two seconds.
func (p *Preview) admit(r *http.Request, fail func(int, string)) bool {
	select {
	case p.pending <- struct{}{}:
	default:
		fail(503, "PREVIEW_BUSY")
		return false
	}
	timer := time.NewTimer(2 * time.Second)
	defer timer.Stop()
	select {
	case p.gate <- struct{}{}:
		return true
	case <-r.Context().Done():
		<-p.pending
		fail(503, "PREVIEW_CANCELLED")
	case <-timer.C:
		<-p.pending
		fail(503, "PREVIEW_BUSY")
	}
	return false
}

func (p *Preview) release() { <-p.gate; <-p.pending }
