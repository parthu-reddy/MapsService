package marketplace

import (
	"bytes"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"mime"
	"net/http"
	"net/url"
	"regexp"
	"slices"
	"strconv"
	"sync"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/identity"
	"mapsservice.local/maps/internal/platform/hop"
	"mapsservice.local/maps/internal/platform/httpapi"
)

const (
	passHeader    = "X-Services-Pass"
	visitorHeader = "X-Maps-Client"
	// answerBytes bounds every answer. A file in a chat comes as a short-lived link, never through here.
	answerBytes = 2 << 20
	// filesAtOnce bounds the memory for files on their way: the edge has 128 MB in all.
	filesAtOnce = 4
	// callsAtOnce is less than the connections to the door and half of the edge's places, so that a slow door stops neither
	// signing in nor somebody's own places.
	callsAtOnce = 28
)

var (
	visitorKey = regexp.MustCompile(`^[0-9a-f]{64}$`)
	seconds    = regexp.MustCompile(`^[1-9][0-9]{0,4}$`)
)

// authority is what the relay needs of identity.JavaAdapter.
type authority interface {
	Wrap(http.Handler) http.Handler
	Guard(http.Handler) http.Handler
	ForServices(http.Handler) http.Handler
	ForServicesFile(http.Handler) http.Handler
	ServicesPass(*http.Request) (string, error)
	Account(*http.Request) string
}

var _ authority = (*identity.JavaAdapter)(nil)

// fileRoom has one place for each account and a few in all, so that one slow sender cannot keep the others out.
type fileRoom struct {
	mu   sync.Mutex
	held map[string]struct{}
}

func (f *fileRoom) enter(account string) bool {
	f.mu.Lock()
	defer f.mu.Unlock()
	if _, there := f.held[account]; there || len(f.held) >= filesAtOnce {
		return false
	}
	f.held[account] = struct{}{}
	return true
}
func (f *fileRoom) leave(account string) {
	f.mu.Lock()
	defer f.mu.Unlock()
	delete(f.held, account)
}

// Handler answers the services paths. Without a door every one of them says that services are not available now.
func Handler(auth authority, door *Door) http.Handler {
	files, calls := &fileRoom{held: map[string]struct{}{}}, make(chan struct{}, callsAtOnce)
	relayed := func(person bool) http.Handler {
		return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			one, _, _ := find(r)
			(&exchange{auth: auth, door: door, files: files, calls: calls, route: one, person: person, w: w, r: r, started: time.Now(), stage: "request", status: 200}).run()
		})
	}
	anybody, somebody := auth.Wrap(relayed(false)), auth.ForServices(auth.Guard(relayed(true)))
	sender := auth.ForServicesFile(somebody)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		httpapi.Observe(r, httpapi.ServicesRelay)
		w.Header().Set("Cache-Control", "private, no-store")
		one, ok, known := find(r)
		switch {
		case !known:
			httpapi.NotFound(w, r)
		case !ok:
			refuse(w, r, http.StatusMethodNotAllowed, "METHOD_NOT_ALLOWED")
		case !queryFits(r, one.query):
			refuse(w, r, http.StatusBadRequest, "MALFORMED_REQUEST")
		case r.ContentLength > one.limit:
			refuse(w, r, http.StatusRequestEntityTooLarge, "PAYLOAD_TOO_LARGE")
		case one.limit == fileBytes:
			sender.ServeHTTP(w, r)
		case one.person:
			somebody.ServeHTTP(w, r)
		default:
			anybody.ServeHTTP(w, r)
		}
	})
}

func refuse(w http.ResponseWriter, r *http.Request, status int, code string) {
	message := "The request is unavailable."
	if code == "SERVICES_UNAVAILABLE" {
		message = "Services are not available now."
	}
	httpapi.Fail(w, r, status, code, message)
}

// queryFits takes only the names that belong to the path, each once. A sign-in token in an address would reach a log.
func queryFits(r *http.Request, names []string) bool {
	if len(r.URL.RawQuery) > 512 {
		return false
	}
	query, err := url.ParseQuery(r.URL.RawQuery)
	if err != nil {
		return false
	}
	for name, values := range query {
		if !slices.Contains(names, name) || len(values) != 1 {
			return false
		}
	}
	return true
}

// exchange is one question on its way to the door and back.
type exchange struct {
	auth    authority
	door    *Door
	files   *fileRoom
	calls   chan struct{}
	route   route
	person  bool
	w       http.ResponseWriter
	r       *http.Request
	started time.Time
	stage   string
	status  int
	cause   string
}

func (x *exchange) refuse(status int, code, cause string) {
	x.status, x.cause = status, cause
	refuse(x.w, x.r, status, code)
}

// unavailable is the one word for a door that does not help: closed, slow, or in trouble itself.
func (x *exchange) unavailable(cause, retryAfter string) {
	if !seconds.MatchString(retryAfter) {
		retryAfter = "2"
	}
	x.w.Header().Set("Retry-After", retryAfter)
	x.refuse(http.StatusServiceUnavailable, "SERVICES_UNAVAILABLE", cause)
}

func (x *exchange) run() {
	defer func() {
		logger, request := httpapi.RequestDiagnostics(x.r.Context())
		level := slog.LevelInfo
		if x.status >= 500 {
			level = slog.LevelWarn
		}
		logger.Log(x.r.Context(), level, "services_relay", "operation", x.route.operation, "stage", x.stage, "status", x.status,
			"error_kind", x.cause, "request_id", request, "elapsed_ms", time.Since(x.started).Milliseconds())
	}()
	if x.door == nil {
		x.unavailable("not_configured", "60")
		return
	}
	x.stage = "body"
	if x.route.limit == fileBytes {
		account := x.auth.Account(x.r)
		if !x.files.enter(account) {
			x.unavailable("files_busy", "")
			return
		}
		defer x.files.leave(account)
	}
	body, media, ok := x.body()
	if !ok {
		return
	}
	pass := ""
	if x.person {
		x.stage = "pass"
		var err error
		if pass, err = x.auth.ServicesPass(x.r); err != nil {
			if errors.Is(err, access.ErrUnauthenticated) {
				x.status, x.cause = http.StatusUnauthorized, "session_ended"
				httpapi.JSON(x.w, http.StatusUnauthorized, map[string]string{"code": "SIGN_IN_REQUIRED"})
				return
			}
			x.unavailable("authority_unavailable", "")
			return
		}
	}
	x.stage = "door"
	select {
	case x.calls <- struct{}{}:
		defer func() { <-x.calls }()
	default:
		x.unavailable("door_busy", "")
		return
	}
	response, err := x.ask(body, media, pass)
	if err != nil {
		httpapi.DependencyFailure(x.r.Context(), httpapi.ServicesDoor, x.started, err)
		cause := "door_unreachable"
		if errors.Is(err, hop.ErrOpen) {
			cause = "circuit_open"
		}
		x.unavailable(cause, "")
		return
	}
	defer response.Body.Close()
	x.stage = "answer"
	x.answer(response)
}

// body reads the whole body before anything is sent, so that a slow phone costs the door no time and half a booking never
// arrives there.
func (x *exchange) body() (raw []byte, media string, ok bool) {
	raw, err := httpapi.ReadBounded(x.w, x.r, x.route.limit)
	var large *http.MaxBytesError
	switch {
	case errors.As(err, &large):
		x.refuse(http.StatusRequestEntityTooLarge, "PAYLOAD_TOO_LARGE", "refused")
		return nil, "", false
	// The upload rule has answered these two already.
	case errors.Is(err, access.ErrOverloaded):
		x.status, x.cause = http.StatusTooManyRequests, "uploads_busy"
		return nil, "", false
	case errors.Is(err, identity.ErrUploadTooSlow):
		x.status, x.cause = http.StatusRequestTimeout, "upload_too_slow"
		return nil, "", false
	case err != nil:
		x.refuse(http.StatusBadRequest, "MALFORMED_REQUEST", "body_unreadable")
		return nil, "", false
	case len(raw) == 0:
		return nil, "", true
	}
	want, media := "application/json", x.r.Header.Get("Content-Type")
	if x.route.limit == fileBytes {
		want = "multipart/form-data"
	}
	kind, parts, err := mime.ParseMediaType(media)
	if err != nil || kind != want || len(media) > 200 || len(x.r.Header.Values("Content-Type")) != 1 || want == "multipart/form-data" && parts["boundary"] == "" {
		x.refuse(http.StatusUnsupportedMediaType, "UNSUPPORTED_MEDIA_TYPE", "refused")
		return nil, "", false
	}
	return raw, media, true
}

// ask writes a new request. Nothing that the browser sent goes on but the body, its type and the checked query.
func (x *exchange) ask(body []byte, media, pass string) (*http.Response, error) {
	method, path := x.route.toDoor(x.r.URL.Path)
	target := x.door.base + path
	if query := x.r.URL.Query().Encode(); query != "" {
		target += "?" + query
	}
	var reader io.Reader
	if len(body) > 0 {
		reader = bytes.NewReader(body)
	}
	r, err := http.NewRequestWithContext(x.r.Context(), method, target, reader)
	if err != nil {
		return nil, err
	}
	r.Header.Set("Accept", "application/json")
	if media != "" {
		r.Header.Set("Content-Type", media)
	}
	if pass != "" {
		r.Header.Set(passHeader, pass)
	} else if visitor := x.r.Header.Values(visitorHeader); len(visitor) == 1 && visitorKey.MatchString(visitor[0]) {
		// The gateway's keyed pseudonym: the door counts a visitor's questions with it and learns no address.
		r.Header.Set(visitorHeader, visitor[0])
	}
	return x.door.http.Do(r)
}

// answer passes on what belongs to the browser: the status, the body, and of the headers only the few below.
func (x *exchange) answer(response *http.Response) {
	status, retry := response.StatusCode, response.Header.Get("Retry-After")
	switch {
	case status == http.StatusUnauthorized, status < 500 && doorRefusedMaps(response):
		// The session was good a moment ago. What the door has against our pass, certificate or question is our trouble.
		x.unavailable("door_refused_maps", "")
		return
	case status >= 500, status < 200, status >= 300 && status < 400:
		x.unavailable("door_"+strconv.Itoa(status/100)+"xx", retry)
		return
	}
	kind, _, err := mime.ParseMediaType(response.Header.Get("Content-Type"))
	if status != http.StatusNoContent && (err != nil || kind != "application/json") {
		x.unavailable("answer_type", "")
		return
	}
	body, err := io.ReadAll(io.LimitReader(response.Body, answerBytes+1))
	if err != nil || len(body) > answerBytes {
		x.unavailable("answer_cut_off", "")
		return
	}
	x.status, x.stage = status, "complete"
	h := x.w.Header()
	if status != http.StatusNoContent {
		h.Set("Content-Type", kind)
		h.Set("Content-Length", strconv.Itoa(len(body)))
	}
	h.Set("X-Content-Type-Options", "nosniff")
	if status == http.StatusTooManyRequests {
		if x.cause = "too_many"; !seconds.MatchString(retry) {
			retry = "1"
		}
		h.Set("Retry-After", retry)
	}
	x.w.WriteHeader(status)
	_, _ = x.w.Write(body)
}

// doorRefusedMaps tells a refusal of the door itself from one of a service, such as "this booking is over".
func doorRefusedMaps(response *http.Response) bool {
	if response.StatusCode < 400 {
		return false
	}
	body, err := io.ReadAll(io.LimitReader(response.Body, answerBytes+1))
	_ = response.Body.Close()
	response.Body = io.NopCloser(io.MultiReader(bytes.NewReader(body), failing{err}))
	var refusal struct {
		Code string `json:"code"`
	}
	_ = json.Unmarshal(body, &refusal)
	return slices.Contains([]string{"PEER_DENIED", "NOT_AT_THIS_DOOR", "QUERY_REFUSED"}, refusal.Code)
}

// failing repeats how the reading ended, so that a refusal that was cut off is not taken for a whole one.
type failing struct{ err error }

func (f failing) Read([]byte) (int, error) {
	if f.err != nil {
		return 0, f.err
	}
	return 0, io.EOF
}
