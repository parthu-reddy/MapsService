package identity

import (
	"context"
	"net/http"
	"regexp"
	"time"

	"mapsservice.local/maps/internal/access"
)

// servicesPass is the short proof, signed by IdentityService, with which the services door of the Food Delivery platform
// knows the person. Maps cannot make one and never shows it to a browser or a log.
type servicesPass struct {
	text    *string // a pointer, because printing a Principal prints every field in it
	expires time.Time
}

const (
	// passLifetime is what IdentityService gives a pass.
	passLifetime = time.Minute
	// passMargin is what must be left of a pass for the way to the door and its own check.
	passMargin = 5 * time.Second
)

var passText = regexp.MustCompile(`^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$`)

// pass reads the pass of an answer. One that was not asked for, or is missing or odd though asked for, spoils the whole
// answer, as every other surprise in it does.
func (v validationResult) pass(asked bool, now time.Time) (servicesPass, bool) {
	if !asked {
		return servicesPass{}, v.ServicesPass == nil && v.ServicesPassExpiresAt == nil
	}
	if v.ServicesPass == nil || v.ServicesPassExpiresAt == nil || len(*v.ServicesPass) > 4096 || !passText.MatchString(*v.ServicesPass) {
		return servicesPass{}, false
	}
	expires, err := time.Parse(time.RFC3339Nano, *v.ServicesPassExpiresAt)
	if err != nil || !expires.After(now) || expires.After(now.Add(passLifetime+clockSkew)) {
		return servicesPass{}, false
	}
	return servicesPass{v.ServicesPass, expires}, true
}

type servicesAskedKey struct{}

func servicesAsked(ctx context.Context) bool { return ctx.Value(servicesAskedKey{}) != nil }

func validationFields(ctx context.Context, credential string) map[string]any {
	fields := map[string]any{"credential": credential}
	if servicesAsked(ctx) {
		fields["pass_for"] = "services"
	}
	return fields
}

// ForServices asks IdentityService for a services pass together with the session check of these requests. No other request
// asks for one. It belongs outside Guard, which takes the decision.
func (a *JavaAdapter) ForServices(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		next.ServeHTTP(w, r.WithContext(context.WithValue(r.Context(), servicesAskedKey{}, true)))
	})
}

// servicesFileLimit is above the 15 s that the door gives a file: a photo is drawn anew and stored before it answers. The
// gateway gives the same path one second more (services-file in MapsGatewayConfiguration).
const servicesFileLimit = 17 * time.Second

type operationLimitKey struct{}

func operationLimit(ctx context.Context) time.Duration {
	if limit, ok := ctx.Value(operationLimitKey{}).(time.Duration); ok {
		return limit
	}
	return javaOperationLimit
}

// ForServicesFile gives a file on its way to the door the time that the door takes for it. It belongs outside Guard.
func (a *JavaAdapter) ForServicesFile(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		next.ServeHTTP(w, r.WithContext(context.WithValue(r.Context(), operationLimitKey{}, servicesFileLimit)))
	})
}

// Account names the signed-in account of a request that Guard has let through, only to count with.
func (a *JavaAdapter) Account(r *http.Request) string {
	p, err := a.Resolve(r)
	if err != nil {
		return ""
	}
	return p.subject
}

// ServicesPass returns the pass of the signed-in person. Call it after the body was read: a decision that ended during a
// slow upload is taken again, so a session that was ended meanwhile gives no pass.
func (a *JavaAdapter) ServicesPass(r *http.Request) (string, error) {
	p, err := a.Resolve(r)
	if err != nil {
		return "", err
	}
	if p.subject == "" {
		return "", access.ErrUnauthenticated
	}
	current, err := access.Current(r.Context(), p)
	if err != nil {
		return "", err
	}
	p, ok := current.(Principal)
	if !ok || p.pass.text == nil || !a.now().Add(passMargin).Before(p.pass.expires) {
		return "", access.ErrUnavailable
	}
	return *p.pass.text, nil
}
