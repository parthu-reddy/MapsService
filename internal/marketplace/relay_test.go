package marketplace

import (
	"bytes"
	"context"
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"crypto/x509/pkix"
	"encoding/pem"
	"io"
	"log/slog"
	"math/big"
	"net"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/identity"
	"mapsservice.local/maps/internal/platform/httpapi"
)

const (
	one     = "11111111-1111-4111-8111-111111111111"
	two     = "22222222-2222-4222-8222-222222222222"
	pass    = "aGVhZA.Ym9keQ.c2ln"
	visitor = "abababababababababababababababababababababababababababababababab"
)

// somebody stands for the session check of the edge, which has its own tests.
type somebody struct{ err error }

func (somebody) Wrap(h http.Handler) http.Handler             { return h }
func (somebody) Guard(h http.Handler) http.Handler            { return h }
func (somebody) ForServices(h http.Handler) http.Handler      { return h }
func (somebody) ForServicesFile(h http.Handler) http.Handler  { return h }
func (somebody) Account(r *http.Request) string               { return r.Header.Get("X-Test-Account") }
func (s somebody) ServicesPass(*http.Request) (string, error) { return pass, s.err }

// filesOfDoor are the good files of the last realDoor.
var filesOfDoor Files

type seen struct {
	method, target, body string
	header               http.Header
}

// realDoor is a listener that asks for our certificate, as the one of the platform does.
func realDoor(t *testing.T, answer http.HandlerFunc) (*Door, *[]seen) {
	t.Helper()
	dir, asked := t.TempDir(), &[]seen{}
	dir, _ = filepath.EvalSymlinks(dir)
	caKey, _ := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	authority := &x509.Certificate{SerialNumber: big.NewInt(1), Subject: pkix.Name{CommonName: "test authority"}, NotBefore: time.Now().Add(-time.Hour), NotAfter: time.Now().Add(time.Hour),
		IsCA: true, BasicConstraintsValid: true, KeyUsage: x509.KeyUsageCertSign}
	der, err := x509.CreateCertificate(rand.Reader, authority, authority, &caKey.PublicKey, caKey)
	if err != nil {
		t.Fatal(err)
	}
	ca, _ := x509.ParseCertificate(der)
	file := func(name, kind string, raw []byte) string {
		path := filepath.Join(dir, name)
		if err := os.WriteFile(path, pem.EncodeToMemory(&pem.Block{Type: kind, Bytes: raw}), 0600); err != nil {
			t.Fatal(err)
		}
		return path
	}
	leaf := func(name string, use x509.ExtKeyUsage) (string, string) {
		key, _ := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
		uri, _ := url.Parse("spiffe://maps.local/edge")
		raw, err := x509.CreateCertificate(rand.Reader, &x509.Certificate{SerialNumber: big.NewInt(int64(len(name))), NotBefore: time.Now().Add(-time.Hour), NotAfter: time.Now().Add(time.Hour),
			KeyUsage: x509.KeyUsageDigitalSignature, ExtKeyUsage: []x509.ExtKeyUsage{use}, IPAddresses: []net.IP{net.ParseIP("127.0.0.1")}, URIs: []*url.URL{uri}}, ca, &key.PublicKey, caKey)
		if err != nil {
			t.Fatal(err)
		}
		private, _ := x509.MarshalPKCS8PrivateKey(key)
		return file(name+".pem", "CERTIFICATE", raw), file(name+"-key.pem", "PRIVATE KEY", private)
	}
	authorityFile := file("ca.pem", "CERTIFICATE", der)
	serverFile, serverKey := leaf("server", x509.ExtKeyUsageServerAuth)
	clientFile, clientKey := leaf("the-client", x509.ExtKeyUsageClientAuth)
	pair, err := tls.LoadX509KeyPair(serverFile, serverKey)
	if err != nil {
		t.Fatal(err)
	}
	roots := x509.NewCertPool()
	roots.AddCert(ca)
	var writing sync.Mutex
	server := httptest.NewUnstartedServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		body, _ := io.ReadAll(r.Body)
		writing.Lock()
		*asked = append(*asked, seen{r.Method, r.URL.String(), string(body), r.Header.Clone()})
		writing.Unlock()
		answer(w, r)
	}))
	server.Config.ErrorLog = slog.NewLogLogger(slog.DiscardHandler, slog.LevelError)
	server.TLS = &tls.Config{Certificates: []tls.Certificate{pair}, ClientCAs: roots, ClientAuth: tls.RequireAndVerifyClientCert}
	server.StartTLS()
	t.Cleanup(server.Close)
	filesOfDoor = Files{authorityFile, clientFile, clientKey}
	door, err := NewDoor(server.URL, filesOfDoor)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(door.Close)
	return door, asked
}

func says(status int, body string, headers ...string) http.HandlerFunc {
	return func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Content-Type", "application/json;charset=UTF-8")
		for i := 0; i < len(headers); i += 2 {
			w.Header().Set(headers[i], headers[i+1])
		}
		w.WriteHeader(status)
		_, _ = io.WriteString(w, body)
	}
}

func ask(h http.Handler, method, target, body string, headers ...string) *httptest.ResponseRecorder {
	r := httptest.NewRequest(method, target, strings.NewReader(body))
	if body == "" {
		r = httptest.NewRequest(method, target, nil)
	} else {
		r.Header.Set("Content-Type", "application/json")
	}
	for i := 0; i < len(headers); i += 2 {
		r.Header.Set(headers[i], headers[i+1])
	}
	ctx, cancel := context.WithTimeout(r.Context(), 3*time.Second)
	defer cancel()
	w := httptest.NewRecorder()
	h.ServeHTTP(w, r.WithContext(ctx))
	return w
}

func TestABookingArrivesWithThePassAndNothingElseOfTheBrowser(t *testing.T) {
	door, asked := realDoor(t, says(201, `{"success":true}`, "Set-Cookie", "a=b", "X-Internal", "1", "Server", "x", "Cache-Control", "public"))
	w := ask(Handler(somebody{}, door), "POST", "/api/v1/marketplace/bookings", `{"requestId":"r"}`, "Cookie", "session=1", "Authorization", "Bearer x", "X-CSRF-Token", "t",
		"X-User-Id", "42", passHeader, "forged.by.browser", visitorHeader, visitor, "X-Forwarded-For", "1.2.3.4", "Origin", "https://maps.test", "Referer", "https://maps.test/x")
	if w.Code != 201 || w.Body.String() != `{"success":true}` || len(*asked) != 1 {
		t.Fatal(w.Code, w.Body, len(*asked))
	}
	got := (*asked)[0]
	if got.method != "POST" || got.target != "/api/v1/marketplace/bookings" || got.body != `{"requestId":"r"}` || got.header.Get(passHeader) != pass || len(got.header.Values(passHeader)) != 1 {
		t.Fatal("not the same question", got)
	}
	for name := range got.header {
		switch name {
		case "Accept", "Content-Type", "Content-Length", "User-Agent", passHeader:
		default:
			t.Error("the door also got", name)
		}
	}
	for name := range w.Header() {
		switch name {
		case "Cache-Control", "Content-Type", "Content-Length", "X-Content-Type-Options":
		default:
			t.Error("the browser also got", name)
		}
	}
	if w.Header().Get("Cache-Control") != "private, no-store" {
		t.Error("a private answer may be kept", w.Header().Get("Cache-Control"))
	}
}

func TestAVisitorIsCountedByAPseudonymAndSendsNoPass(t *testing.T) {
	door, asked := realDoor(t, says(200, `{}`))
	h := Handler(somebody{}, door)
	ask(h, "POST", "/api/v1/marketplace/providers/search", `{}`, visitorHeader, visitor, passHeader, "x.y.z")
	ask(h, "GET", "/api/v1/marketplace/categories?q=tap&lang=en", "", visitorHeader, "1.2.3.4")
	if len(*asked) != 2 || (*asked)[0].header.Get(visitorHeader) != visitor || (*asked)[0].header.Get(passHeader) != "" || (*asked)[1].header.Get(visitorHeader) != "" ||
		(*asked)[1].target != "/api/v1/marketplace/categories?lang=en&q=tap" {
		t.Fatal(*asked)
	}
}

func TestTwoCommandsHaveAnotherMethodAtTheDoor(t *testing.T) {
	door, asked := realDoor(t, func(w http.ResponseWriter, _ *http.Request) { w.WriteHeader(204) })
	h := Handler(somebody{}, door)
	for _, tc := range []struct{ path, body, want string }{
		{"/api/v1/chat/sessions/" + one + "/read", `{}`, "PUT /api/v1/chat/sessions/" + one + "/read"},
		{"/api/v1/chat/sessions/" + one + "/unblock", "", "DELETE /api/v1/chat/sessions/" + one + "/block"},
		{"/api/v1/chat/sessions/" + one + "/block", "", "POST /api/v1/chat/sessions/" + one + "/block"},
	} {
		w := ask(h, "POST", tc.path, tc.body)
		last := (*asked)[len(*asked)-1]
		if w.Code != 204 || w.Header().Get("Content-Type") != "" || last.method+" "+last.target != tc.want {
			t.Error(tc.path, "went to", last.method, last.target, w.Code)
		}
	}
}

func TestWhatIsNotOnTheListNeverReachesTheDoor(t *testing.T) {
	door, asked := realDoor(t, says(200, `{}`))
	h := Handler(somebody{}, door)
	for _, tc := range []struct {
		method, target string
		want           int
	}{
		{"GET", "/api/v1/marketplace/provider/application", 404}, {"GET", "/api/v1/marketplace/admin/providers", 404}, {"GET", "/api/v1/marketplace/map-places", 404},
		{"GET", "/api/v1/marketplace/providers/" + strings.ToUpper("abcdef12-1111-4111-8111-111111111111"), 404}, {"GET", "/api/v1/marketplace/providers/1", 404},
		{"GET", "/api/v1/marketplace/providers/" + one + "/", 404}, {"GET", "/api/v1/marketplace/providers/" + one + "%2Fslots", 404}, {"GET", "/api/v1/marketplace//bookings", 404},
		{"GET", "/api/v1/chat/sessions/" + one, 404}, {"POST", "/api/v1/chat/sessions/" + one + "/messages/x", 404},
		{"PUT", "/api/v1/chat/sessions/" + one + "/read", 405}, {"DELETE", "/api/v1/chat/sessions/" + one + "/block", 405}, {"HEAD", "/api/v1/marketplace/categories", 405},
		{"GET", "/api/v1/marketplace/providers/search", 405}, {"POST", "/api/v1/marketplace/bookings/" + one, 405},
		{"GET", "/api/v1/marketplace/bookings?token=x", 400}, {"GET", "/api/v1/marketplace/bookings?page=1&page=2", 400}, {"GET", "/api/v1/marketplace/bookings?%zz", 400},
		{"GET", "/api/v1/marketplace/categories?q=" + strings.Repeat("a", 600), 400}, {"POST", "/api/v1/chat/sessions/" + one + "/block?x=1", 400},
	} {
		if w := ask(h, tc.method, tc.target, ""); w.Code != tc.want {
			t.Error(tc.method, tc.target, w.Code, "want", tc.want)
		}
	}
	if len(*asked) != 0 {
		t.Fatal("the door was asked", *asked)
	}
}

func TestABodyThatIsTooLargeOrOfAnotherKindStaysHere(t *testing.T) {
	door, asked := realDoor(t, says(200, `{}`))
	h := Handler(somebody{}, door)
	streamed := func(path string, size int, kind string) int {
		r := httptest.NewRequest("POST", path, io.LimitReader(rand.Reader, int64(size)))
		r.ContentLength = -1
		r.Header.Set("Content-Type", kind)
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		return w.Code
	}
	book, file := "/api/v1/marketplace/bookings", "/api/v1/chat/sessions/"+one+"/files?clientMessageId="+two
	for _, tc := range []struct {
		path string
		size int
		kind string
		want int
	}{
		{book, commandBytes, "application/json", 200}, {book, commandBytes + 1, "application/json", 413},
		{file, fileBytes, "multipart/form-data; boundary=x", 200}, {file, fileBytes + 1, "multipart/form-data; boundary=x", 413},
		{file, 10, "multipart/form-data", 415}, {file, 10, "application/json", 415}, {book, 10, "text/plain", 415}, {book, 10, "multipart/form-data; boundary=x", 415}, {book, 10, "", 415},
	} {
		if got := streamed(tc.path, tc.size, tc.kind); got != tc.want {
			t.Error(tc.path, tc.size, tc.kind, got, "want", tc.want)
		}
	}
	if len(*asked) != 2 {
		t.Fatal("asked", len(*asked))
	}
}

func TestARefusalOfAServiceIsPassedOnAndOneOfTheDoorIsNot(t *testing.T) {
	for _, tc := range []struct {
		status    int
		body      string
		retry     string
		want      int
		wantRetry string
		same      bool
	}{
		{404, `{"code":"PROVIDER_NOT_FOUND"}`, "", 404, "", true},
		{409, `{"code":"SLOT_TAKEN"}`, "", 409, "", true},
		{403, `{"code":"NOT_YOURS"}`, "", 403, "", true},
		{429, `{"code":"TOO_OFTEN"}`, "7", 429, "7", true},
		{429, `{"code":"TOO_OFTEN"}`, "soon", 429, "1", true},
		{401, `{"code":"PASS_REFUSED"}`, "", 503, "2", false},
		{403, `{"code":"PEER_DENIED"}`, "", 503, "2", false},
		{404, `{"code":"NOT_AT_THIS_DOOR"}`, "", 503, "2", false},
		{400, `{"code":"QUERY_REFUSED"}`, "", 503, "2", false},
		{503, `{"code":"BUSY"}`, "9", 503, "9", false},
		{500, `{"message":"at com.example.Secret"}`, "", 503, "2", false},
		{302, ``, "", 503, "2", false},
	} {
		headers := []string{"Location", "/elsewhere"}
		if tc.retry != "" {
			headers = append(headers, "Retry-After", tc.retry)
		}
		door, asked := realDoor(t, says(tc.status, tc.body, headers...))
		w := ask(Handler(somebody{}, door), "GET", "/api/v1/marketplace/bookings/"+one, "")
		if w.Code != tc.want || w.Header().Get("Retry-After") != tc.wantRetry || (w.Body.String() == tc.body) != tc.same || !tc.same && !strings.Contains(w.Body.String(), `"SERVICES_UNAVAILABLE"`) ||
			w.Header().Get("Location") != "" || len(*asked) != 1 {
			t.Error(tc.status, tc.body, "became", w.Code, w.Header(), w.Body)
		}
	}
}

func TestAnOddAnswerIsNoAnswer(t *testing.T) {
	for name, answer := range map[string]http.HandlerFunc{
		"a page": says(200, "<html>", "Content-Type", "text/html"),
		"huge":   says(200, `"`+strings.Repeat("a", answerBytes)+`"`),
		"cut off": func(w http.ResponseWriter, _ *http.Request) {
			w.Header().Set("Content-Type", "application/json")
			w.Header().Set("Content-Length", "100")
			_, _ = io.WriteString(w, `{"half":`)
		},
		"a refusal cut off": func(w http.ResponseWriter, _ *http.Request) {
			w.Header().Set("Content-Type", "application/json")
			w.Header().Set("Content-Length", "100")
			w.WriteHeader(409)
			_, _ = io.WriteString(w, `{"half":`)
		},
	} {
		door, _ := realDoor(t, answer)
		if w := ask(Handler(somebody{}, door), "GET", "/api/v1/chat/inbox", ""); w.Code != 503 || strings.Contains(w.Body.String(), "half") {
			t.Error(name, w.Code, w.Body.Len())
		}
	}
}

func TestS167ADoorThatIsDownIsSaidPlainlyAndSoon(t *testing.T) {
	door, _ := realDoor(t, func(_ http.ResponseWriter, r *http.Request) { <-r.Context().Done() })
	h := Handler(somebody{}, door)
	started := time.Now()
	w := ask(h, "GET", "/api/v1/marketplace/categories", "")
	if took := time.Since(started); w.Code != 503 || !strings.Contains(w.Body.String(), "Services are not available now.") || took > 2900*time.Millisecond {
		t.Fatal("a door without an answer", w.Code, w.Body, took)
	}
	away, _ := realDoor(t, says(200, `{}`))
	away.base = "https://127.0.0.1:1"
	for range 5 {
		ask(Handler(somebody{}, away), "GET", "/api/v1/marketplace/categories", "")
	}
	started = time.Now()
	if w = ask(Handler(somebody{}, away), "GET", "/api/v1/marketplace/categories", ""); w.Code != 503 || time.Since(started) > 50*time.Millisecond {
		t.Fatal("it keeps knocking", w.Code, time.Since(started))
	}
	if w = ask(Handler(somebody{}, nil), "GET", "/api/v1/marketplace/categories", ""); w.Code != 503 || w.Header().Get("Retry-After") != "60" {
		t.Fatal("no door", w.Code, w.Header())
	}
}

func TestABookingThatMayHaveArrivedIsNotSentTwice(t *testing.T) {
	var calls atomic.Int32
	door, _ := realDoor(t, func(w http.ResponseWriter, _ *http.Request) {
		calls.Add(1)
		connection, _, _ := w.(http.Hijacker).Hijack()
		_ = connection.Close()
	})
	if w := ask(Handler(somebody{}, door), "POST", "/api/v1/marketplace/bookings", `{}`); w.Code != 503 || calls.Load() != 1 {
		t.Fatal(w.Code, "sent", calls.Load())
	}
}

func TestWithoutAPassNobodyIsAskedFor(t *testing.T) {
	door, asked := realDoor(t, says(200, `{}`))
	for err, want := range map[error]string{access.ErrUnauthenticated: "401 SIGN_IN_REQUIRED", access.ErrUnavailable: "503 SERVICES_UNAVAILABLE"} {
		w := ask(Handler(somebody{err}, door), "GET", "/api/v1/chat/inbox", "")
		status, code, _ := strings.Cut(want, " ")
		if http.StatusText(w.Code) == "" || status != map[int]string{401: "401", 503: "503"}[w.Code] || !strings.Contains(w.Body.String(), code) {
			t.Error(err, w.Code, w.Body)
		}
	}
	if len(*asked) != 0 {
		t.Fatal("the door was asked without a pass")
	}
}

func TestOnlyAFewFilesAreHeldAtOnce(t *testing.T) {
	door, _ := realDoor(t, says(200, `{}`))
	h := Handler(somebody{}, door)
	path := "/api/v1/chat/sessions/" + one + "/files?clientMessageId=" + two
	ends, done := []*io.PipeWriter{}, make(chan int, filesAtOnce)
	for i := range filesAtOnce {
		reader, writer := io.Pipe()
		ends = append(ends, writer)
		go func() {
			r := httptest.NewRequest("POST", path, reader)
			r.Header.Set("Content-Type", "multipart/form-data; boundary=x")
			r.Header.Set("X-Test-Account", strconv.Itoa(i))
			w := httptest.NewRecorder()
			h.ServeHTTP(w, r)
			done <- w.Code
		}()
		_, _ = writer.Write([]byte("x")) // returns when the relay reads
	}
	if w := ask(h, "POST", path, "x", "Content-Type", "multipart/form-data; boundary=x"); w.Code != 503 {
		t.Error("one more file was taken", w.Code)
	}
	if w := ask(h, "GET", "/api/v1/chat/inbox", ""); w.Code != 200 {
		t.Error("files stop everything else", w.Code)
	}
	for _, end := range ends {
		_ = end.Close()
	}
	for range filesAtOnce {
		if code := <-done; code != 200 {
			t.Error("a file did not arrive", code)
		}
	}
	if w := ask(h, "POST", path, "x", "Content-Type", "multipart/form-data; boundary=x"); w.Code != 200 {
		t.Error("the places are not given back", w.Code)
	}
}

func TestOnePersonSendsOneFileAtATime(t *testing.T) {
	door, _ := realDoor(t, says(200, `{}`))
	h := Handler(somebody{}, door)
	path := "/api/v1/chat/sessions/" + one + "/files?clientMessageId=" + two
	reader, writer := io.Pipe()
	done := make(chan int, 1)
	go func() {
		r := httptest.NewRequest("POST", path, reader)
		r.Header.Set("Content-Type", "multipart/form-data; boundary=x")
		r.Header.Set("X-Test-Account", "slow")
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		done <- w.Code
	}()
	_, _ = writer.Write([]byte("x"))
	for account, want := range map[string]int{"slow": 503, "another": 200} {
		if w := ask(h, "POST", path, "x", "Content-Type", "multipart/form-data; boundary=x", "X-Test-Account", account); w.Code != want {
			t.Error(account, w.Code, "want", want)
		}
	}
	_ = writer.Close()
	if code := <-done; code != 200 {
		t.Error(code)
	}
}

func TestASlowDoorHoldsOnlyItsShareOfTheEdge(t *testing.T) {
	free := make(chan struct{})
	var there atomic.Int32
	door, _ := realDoor(t, func(w http.ResponseWriter, r *http.Request) { there.Add(1); <-free; says(200, `{}`)(w, r) })
	h, done := Handler(somebody{}, door), make(chan int, callsAtOnce)
	for range callsAtOnce {
		go func() { done <- ask(h, "GET", "/api/v1/marketplace/categories", "").Code }()
	}
	for wait := time.Now(); int(there.Load()) < callsAtOnce && time.Since(wait) < 2*time.Second; {
		time.Sleep(5 * time.Millisecond)
	}
	started := time.Now()
	if w := ask(h, "GET", "/api/v1/marketplace/categories", ""); w.Code != 503 || time.Since(started) > 100*time.Millisecond {
		t.Error("one more waits for a slow door", w.Code, time.Since(started))
	}
	close(free)
	for range callsAtOnce {
		if code := <-done; code != 200 {
			t.Error(code)
		}
	}
	if w := ask(h, "GET", "/api/v1/marketplace/categories", ""); w.Code != 200 {
		t.Error("the places are not given back", w.Code)
	}
}

type endsWith struct{ err error }

func (e endsWith) Read([]byte) (int, error) { return 0, e.err }

func TestTheLogSaysWhyAnUploadEnded(t *testing.T) {
	for err, want := range map[error]string{access.ErrOverloaded: `"error_kind":"uploads_busy"`, identity.ErrUploadTooSlow: `"error_kind":"upload_too_slow"`, io.ErrUnexpectedEOF: `"error_kind":"body_unreadable"`} {
		log := &bytes.Buffer{}
		r := httptest.NewRequest("POST", "/api/v1/marketplace/enquiries", endsWith{err})
		r.Header.Set("Content-Type", "application/json")
		httpapi.NewTelemetry("edge", log).Wrap(Handler(somebody{}, &Door{})).ServeHTTP(httptest.NewRecorder(), r)
		if !strings.Contains(log.String(), want) {
			t.Error(want, log)
		}
	}
}

func TestTheLogNamesTheOperationAndNothingPrivate(t *testing.T) {
	log := &bytes.Buffer{}
	door, _ := realDoor(t, says(200, `{"secret":"answer-words"}`))
	h := httpapi.NewTelemetry("edge", log).Wrap(Handler(somebody{}, door))
	ask(h, "POST", "/api/v1/chat/sessions/"+one+"/messages", `{"text":"my-words"}`, "Cookie", "c=session-secret")
	if !strings.Contains(log.String(), `"operation":"chat-send"`) || !strings.Contains(log.String(), `"status":200`) {
		t.Fatal(log)
	}
	for _, private := range []string{one, "my-words", "answer-words", pass, "session-secret"} {
		if strings.Contains(log.String(), private) {
			t.Error("the log holds", private)
		}
	}
}

func TestADoorNeedsAnAddressAndAllItsFiles(t *testing.T) {
	realDoor(t, says(200, `{}`))
	dir, _ := filepath.EvalSymlinks(t.TempDir())
	empty := filepath.Join(dir, "empty.pem")
	_ = os.WriteFile(empty, nil, 0600)
	for _, address := range []string{"", "http://door.test:8447", "https://door.test:8447/x", "https://u@door.test", "https://door.test?x=1", "https://"} {
		if _, err := NewDoor(address, filesOfDoor); err == nil {
			t.Error("address taken", address)
		}
	}
	if _, err := NewDoor("https://door.test:8447", Files{empty, empty, empty}); err == nil {
		t.Error("a door without certificates")
	}
}
