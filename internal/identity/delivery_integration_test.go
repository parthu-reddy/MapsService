//go:build integration

package identity

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"slices"
	"strings"
	"testing"
	"time"

	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/delivery"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/httpapi"
)

// Actual shared W03 HTTP handler with a tiny SQL fixture domain projection.
// No source admission, P08 editor, rendered journey or live route activation.
func TestNativeRepresentationPermissions(t *testing.T) {
	path := os.Getenv("MAPS_IDENTITY_FIXTURE")
	if path == "" {
		t.Skip("use make delivery-test")
	}
	var material struct {
		Password    string            `json:"password"`
		OTP         string            `json:"otp_secret"`
		Config      string            `json:"config"`
		Subjects    map[string]string `json:"subjects"`
		OperatorDSN string            `json:"operator_dsn"`
		SpatialDSN  string            `json:"spatial_dsn"`
		DeniedDSNs  map[string]string `json:"denied_dsns"`
	}
	raw, e := os.ReadFile(path)
	if e != nil || json.Unmarshal(raw, &material) != nil || material.OperatorDSN == "" {
		t.Fatal("owned permissions fixture missing")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 145*time.Second)
	defer cancel()
	admin, e := pgx.Connect(ctx, material.OperatorDSN)
	if e != nil {
		t.Fatal("owned database unavailable")
	}
	defer admin.Close(context.Background())
	exec := func(t *testing.T, sql string, args ...any) {
		t.Helper()
		if _, err := admin.Exec(ctx, sql, args...); err != nil {
			t.Fatal(err)
		}
	}
	if e = database.Bootstrap(ctx, admin); e != nil {
		t.Fatal(e)
	}
	if _, e = database.Migrate(ctx, admin); e != nil {
		t.Fatal(e)
	}
	for name, dsn := range map[string]string{"spatial": material.SpatialDSN, "martin": material.DeniedDSNs["martin"], "ingest": material.DeniedDSNs["ingest"], "routing": material.DeniedDSNs["routing"]} {
		c, err := pgx.ParseConfig(dsn)
		if err != nil {
			t.Fatal("fixture DSN invalid")
		}
		var sql string
		if err = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, c.User, c.Password).Scan(&sql); err != nil {
			t.Fatal(err)
		}
		exec(t, sql)
		exec(t, `GRANT maps_`+name+` TO `+pgx.Identifier{c.User}.Sanitize())
	}
	exec(t, `CREATE TABLE spatial.permissions_fixture_documents(id uuid PRIMARY KEY,public_label text NOT NULL,private_note text NOT NULL,revision bigint NOT NULL); GRANT SELECT,INSERT,UPDATE ON spatial.permissions_fixture_documents TO maps_spatial`)
	c, e := LoadConfig(material.Config)
	if e != nil {
		t.Fatal(e)
	}
	b, e := New(ctx, c)
	if e != nil {
		t.Fatal(e)
	}
	for name, role := range map[string]string{"viewer": "viewer", "revoked-viewer": "viewer", "editor-a": "editor", "editor-b": "editor", "publisher": "publisher"} {
		exec(t, `INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES($1,$2,$3,$4)`, c.Issuer, material.Subjects[name], role, role != "viewer")
	}
	pool, e := pgxpool.New(ctx, material.SpatialDSN)
	if e != nil {
		t.Fatal("service pool unavailable")
	}
	defer pool.Close()
	s := access.Store{DB: pool}
	exec(t, `ALTER TABLE spatial.permissions_fixture_documents ADD COLUMN geom geometry(Polygon,4326); CREATE TABLE spatial.delivery_fixture_history(id uuid,revision bigint,note text); GRANT SELECT,INSERT ON spatial.delivery_fixture_history TO maps_spatial`)
	h, e := delivery.New(s, deliveryFixtureDomain{}, func(r *http.Request) (access.Identity, error) { return b.Resolve(r) }, c.PublicOrigin)
	if e != nil {
		t.Fatal(e)
	}
	h.AuthorizeMutation = b.AuthorizeMutation
	mux := http.NewServeMux()
	mux.Handle("/api/v1/auth/", b)
	mux.Handle("/", h)
	u, _ := url.Parse(c.PublicOrigin)
	listener, e := net.Listen("tcp", u.Host)
	if e != nil {
		t.Fatal(e)
	}
	server := httptest.NewUnstartedServer(mux)
	server.Listener.Close()
	server.Listener = listener
	server.StartTLS()
	defer server.Close()
	f := &nativeFixture{b: b, server: server, origin: c.PublicOrigin, password: material.Password, otp: material.OTP, subjects: material.Subjects}
	browsers := map[string]*nativeBrowser{"anonymous": f.browser(t)}
	principals := map[string]Principal{}
	for _, name := range []string{"viewer", "editor-a", "editor-b", "revoked-viewer", "publisher"} {
		if name == "publisher" && time.Now().Unix()%30 > 21 {
			select {
			case <-time.After(time.Duration(31-time.Now().Unix()%30) * time.Second):
			case <-ctx.Done():
				t.Fatal("fixture deadline")
			}
		}
		n := f.browser(t)
		f.begin(t, n)
		f.authorize(t, n, name)
		f.complete(t, n, 303)
		browsers[name] = n
		r, _ := http.NewRequest("GET", f.origin+"/", nil)
		for _, cookie := range n.client.Jar.Cookies(u) {
			r.AddCookie(cookie)
		}
		principals[name], e = b.Resolve(r)
		if e != nil {
			t.Fatal(e)
		}
	}
	id := func(n int) string { return fmt.Sprintf("05030000-0000-4000-8000-%012d", n) }
	create := func(t *testing.T, who string, n int) string {
		key := id(n)
		e := s.Create(ctx, principals[who], key, "area", func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
			_, e := tx.Exec(ctx, `INSERT INTO spatial.permissions_fixture_documents(id,public_label,private_note,revision,geom) VALUES($1,$2,$3,1,ST_GeomFromText('POLYGON((76 12,77 12,77 13,76 13,76 12))',4326));`, key, fmt.Sprintf("Visible-%03d", n), "PRIVATE_CANARY_"+key)
			if e != nil {
				return e
			}
			_, e = tx.Exec(ctx, `INSERT INTO spatial.delivery_fixture_history VALUES($1,1,$2)`, key, "HISTORICAL_CANARY_"+key)
			return e
		})
		if e != nil {
			t.Fatal(e)
		}
		return key
	}
	grant := func(t *testing.T, key, who string, perms ...string) {
		if e := s.Grant(ctx, principals["editor-a"], key, 1, c.Issuer, material.Subjects[who], perms); e != nil {
			t.Fatal(e)
		}
	}
	revoke := func(t *testing.T, key, who string) {
		if e := s.Revoke(ctx, principals["editor-a"], key, 1, c.Issuer, material.Subjects[who]); e != nil {
			t.Fatal(e)
		}
	}
	request := func(t *testing.T, who, method, path, token string, want int) []byte {
		t.Helper()
		r, _ := http.NewRequest(method, f.origin+path, nil)
		r.Header.Set("Origin", f.origin)
		if method == "POST" && who != "anonymous" && token == "" {
			r.Header.Set("X-CSRF-Token", f.view(t, browsers[who]).CSRF)
		}
		if token != "" {
			r.Header.Set("Authorization", "Bearer "+token)
		}
		r.Header.Set("X-User-ID", material.Subjects["editor-a"])
		r.Header.Set("X-Role", "publisher")
		r.Header.Set("If-None-Match", "*")
		res, e := browsers[who].client.Do(r)
		if e != nil {
			t.Fatal(e)
		}
		defer res.Body.Close()
		raw, e := io.ReadAll(io.LimitReader(res.Body, delivery.MaxResponse+1))
		if e != nil {
			t.Fatal(e)
		}
		if res.StatusCode != want {
			t.Fatalf("%s %s got %d want %d: %s", who, path, res.StatusCode, want, raw)
		}
		if res.Header.Get("Cache-Control") != "private, no-store" {
			t.Fatal("cache isolation missing")
		}
		return raw
	}
	route := func(key, suffix string) string { return "/api/v1/resources/" + key + suffix }
	enqueue := func(t *testing.T, who, key string) string {
		raw := request(t, who, "POST", route(key, "/export-jobs"), "", 202)
		var j map[string]string
		if json.Unmarshal(raw, &j) != nil || j["id"] == "" {
			t.Fatal("job response")
		}
		return j["id"]
	}
	machineToken := func(t *testing.T, client string, expires time.Time) string {
		raw := make([]byte, 32)
		if _, e := rand.Read(raw); e != nil {
			t.Fatal(e)
		}
		token := hex.EncodeToString(raw)
		sum := sha256.Sum256([]byte(token))
		exec(t, `INSERT INTO spatial.machine_credentials(token_sha256,client_id,scope,expires_at) VALUES($1,$2,'jobs:execute',$3)`, hex.EncodeToString(sum[:]), client, expires)
		return token
	}
	key := create(t, "editor-a", 2)
	pub := create(t, "publisher", 1)
	if e = s.Apply(ctx, principals["publisher"], "publish", pub, 1, nil); e != nil {
		t.Fatal(e)
	}
	t.Run("DirectIDAndAlternateRepresentationsDenyWithoutDisclosure", func(t *testing.T) {
		for _, who := range []string{"anonymous", "viewer", "editor-b", "publisher"} {
			for _, suffix := range []string{"", "/export", "/history", "/tiles/0/0/0.mvt"} {
				a := request(t, who, "GET", route(key, suffix), "", 404)
				z := request(t, who, "GET", route(id(999), suffix), "", 404)
				if string(a) != string(z) || strings.Contains(string(a), key) {
					t.Fatal("existence disclosure")
				}
			}
		}
	})
	t.Run("PublicProjectionAndDecodedTilesExcludePrivateProperties", func(t *testing.T) {
		for _, who := range []string{"anonymous", "viewer", "editor-a", "publisher"} {
			for _, suffix := range []string{"", "/export", "/tiles/0/0/0.mvt"} {
				raw := request(t, who, "GET", route(pub, suffix), "", 200)
				if strings.Contains(string(raw), "CANARY") {
					t.Fatal("public projection leaked")
				}
				if strings.Contains(suffix, "tiles") {
					values := decodeMVTStrings(t, raw)
					if !strings.Contains(strings.Join(values, "|"), pub) || !strings.Contains(strings.Join(values, "|"), "Visible-001") {
						t.Fatal("decoded native tile lacks independent public fixture")
					}
					t.Log("decoded actual PostGIS MVT public keys/values", values)
				}
			}
		}
		request(t, "anonymous", "GET", route(pub, "/history"), "", 404)
	})
	t.Run("ExplicitGrantsAndHistoryReauthorize", func(t *testing.T) {
		grant(t, key, "viewer", "read", "export")
		for _, suffix := range []string{"", "/export", "/history", "/tiles/0/0/0.mvt"} {
			raw := request(t, "viewer", "GET", route(key, suffix), "", 200)
			if !strings.Contains(string(raw), "CANARY") {
				t.Fatal("allowed private projection missing oracle")
			}
		}
		revoke(t, key, "viewer")
		for _, suffix := range []string{"", "/export", "/history", "/tiles/0/0/0.mvt"} {
			request(t, "viewer", "GET", route(key, suffix), "", 404)
		}
	})
	client := id(500)
	exec(t, `INSERT INTO spatial.machine_clients(id,requests_per_minute) VALUES($1,100)`, client)
	token := machineToken(t, client, time.Now().Add(time.Hour))
	t.Run("VisibilityFilteredPaginationCursorIsolationAndSearch", func(t *testing.T) {
		for _, n := range []int{3, 4, 6, 7, 8} {
			create(t, "editor-a", n)
		}
		interleavedPublic := create(t, "publisher", 5)
		if err := s.Apply(ctx, principals["publisher"], "publish", interleavedPublic, 1, nil); err != nil {
			t.Fatal(err)
		}
		grant(t, id(6), "editor-b", "read")
		grant(t, id(6), "revoked-viewer", "read")
		request(t, "revoked-viewer", "GET", route(id(6), ""), "", 200)
		revoke(t, id(6), "revoked-viewer")
		request(t, "revoked-viewer", "GET", route(id(6), ""), "", 404)
		traverse := func(actor, base string, expected []string) string {
			t.Helper()
			path, first := base, ""
			var seen []string
			for n := 0; n < 6; n++ {
				raw := request(t, actor, "GET", path, "", 200)
				for _, hidden := range []string{key, id(3), id(4), id(7), id(8), "PRIVATE_CANARY", "Visible-002", "Visible-003", "Visible-004", "Visible-007", "Visible-008"} {
					if strings.Contains(string(raw), hidden) {
						t.Fatal("hidden resource disclosed by pagination")
					}
				}
				var p struct {
					Items []struct {
						ID    string `json:"id"`
						Label string `json:"label"`
					} `json:"items"`
					Next string `json:"next_cursor"`
				}
				if err := httpapi.StrictObject(raw, &p); err != nil || p.Items == nil {
					t.Fatal("invalid filtered page")
				}
				for _, v := range p.Items {
					if v.Label != map[string]string{pub: "Visible-001", interleavedPublic: "Visible-005", id(6): "Visible-006"}[v.ID] {
						t.Fatal("unexpected summary fields", v)
					}
					seen = append(seen, v.ID)
				}
				if p.Next == "" {
					if !slices.Equal(seen, expected) {
						t.Fatal("filtered sequence", seen)
					}
					return first
				}
				if first == "" {
					first = p.Next
				}
				path = base + "&cursor=" + url.QueryEscape(p.Next)
			}
			t.Fatal("filtered page did not reach an actual terminal cursor")
			return ""
		}
		listPath, searchPath := "/api/v1/resources?limit=1", "/api/v1/search/resources?q=Visible-&limit=1"
		expected := []string{pub, interleavedPublic, id(6)}
		first := traverse("editor-b", listPath, expected)
		traverse("editor-b", searchPath, expected)
		for _, actor := range []string{"revoked-viewer", "anonymous"} {
			traverse(actor, listPath, expected[:2])
			traverse(actor, searchPath, expected[:2])
		}
		for _, path := range []string{listPath, searchPath} {
			request(t, "anonymous", "GET", path, token, 401)
		}
		if strings.Contains(first, key) {
			t.Fatal("cursor plaintext")
		}
		request(t, "viewer", "GET", listPath+"&cursor="+first, "", 400)
		for _, path := range []string{"/api/v1/resources?limit=2", searchPath} {
			request(t, "editor-b", "GET", path+"&cursor="+first, "", 400)
		}
		request(t, "editor-b", "GET", "/api/v1/resources?limit=1&cursor="+first[:len(first)-2]+"XX", "", 400)
		raw := request(t, "editor-b", "GET", "/api/v1/search/resources?q=Visible-002&limit=1", "", 200)
		if strings.Contains(string(raw), key) || strings.Contains(string(raw), "CANARY") {
			t.Fatal("search leaked")
		}
		revoke(t, id(6), "editor-b")
		raw = request(t, "editor-b", "GET", "/api/v1/resources?limit=1&cursor="+first, "", 200)
		if strings.Contains(string(raw), id(6)) {
			t.Fatal("cursor restored revoked grant")
		}
		t.Logf("original P05-T016: editor B ordered list and search %v, terminal response; anonymous and separately revoked %v; scoped machine denied; all fixtures use the same bounds", expected, expected[:2])
	})
	t.Run("ForgedRolesIdentifiersPathsAndConditionalRequestsDoNotGrant", func(t *testing.T) {
		for _, n := range []int{0, 1, 50, 51} {
			want := 200
			if n == 0 || n == 51 {
				want = 400
			}
			request(t, "editor-b", "GET", fmt.Sprintf("/api/v1/resources?limit=%d", n), "", want)
		}
		for _, n := range []int{127, 128, 129} {
			want := 200
			if n == 129 {
				want = 400
			}
			request(t, "editor-b", "GET", "/api/v1/search/resources?q="+strings.Repeat("x", n), "", want)
		}
		request(t, "anonymous", "GET", route(pub, "/tiles/22/0/0.mvt"), "", 200)
		request(t, "anonymous", "GET", route(pub, "/tiles/23/0/0.mvt"), "", 400)

		for _, q := range []string{"?role=publisher", "?owner=" + material.Subjects["editor-a"], "?api_key=public-browser", "?limit=1&limit=2"} {
			request(t, "editor-b", "GET", route(key, "")+q, "", 400)
		}
		request(t, "anonymous", "GET", route(key, ""), strings.Repeat("a", 64), 401)
		for _, path := range []string{"/catalog", "/functions/private", "/api/v1/resources/" + key + "/tiles/0/1/0.mvt", "/api/v1/resources/%30" + key[1:]} {
			want := 404
			if strings.Contains(path, "tiles") || strings.Contains(path, "%30") {
				want = 400
			}
			request(t, "anonymous", "GET", path, "", want)
		}
	})
	execute := func(t *testing.T, j, token string, want int) {
		request(t, "anonymous", "POST", "/api/v1/machine/resource-jobs/"+j+"/execute", token, want)
	}
	checkJobAudit := func(t *testing.T, j string, queued, completed int) {
		t.Helper()
		var counts, completions int
		var revisionsValid, actorsMatch bool
		actor, _ := json.Marshal([]string{c.Issuer, material.Subjects["viewer"]})
		sum := sha256.Sum256(actor)
		e := admin.QueryRow(ctx, `SELECT count(*) FILTER (WHERE event='queued'),
			count(*) FILTER (WHERE event='completed'), bool_and(revision=1 AND epoch>0), bool_and(actor_hash=$2)
			FROM spatial.delivery_job_audit WHERE job_id=$1`, j, hex.EncodeToString(sum[:])).
			Scan(&counts, &completions, &revisionsValid, &actorsMatch)
		if e != nil || counts != queued || completions != completed || !revisionsValid || !actorsMatch {
			t.Fatal("job audit missing or inconsistent", counts, completions, revisionsValid, actorsMatch, e)
		}
	}
	t.Run("JobsRecheckAtExecutionAndNeverProduceRevokedArtifacts", func(t *testing.T) {
		grant(t, key, "viewer", "export")
		j := enqueue(t, "viewer", key)
		revoke(t, key, "viewer")
		execute(t, j, token, 404)
		request(t, "viewer", "GET", "/api/v1/resource-jobs/"+j, "", 404)
		request(t, "viewer", "GET", "/api/v1/resource-jobs/"+j+"/download", "", 404)
		var count int
		if e := admin.QueryRow(ctx, `SELECT count(*) FROM spatial.delivery_jobs WHERE id=$1 AND result IS NOT NULL`, j).Scan(&count); e != nil || count != 0 {
			t.Fatal("revoked job artifact exists")
		}
		checkJobAudit(t, j, 1, 0)
	})
	t.Run("JobCompletionRetryDownloadAndEpochReauthorization", func(t *testing.T) {
		grant(t, key, "viewer", "export")
		j := enqueue(t, "viewer", key)
		request(t, "viewer", "GET", "/api/v1/resource-jobs/"+j, "", 200)
		request(t, "viewer", "GET", "/api/v1/resource-jobs/"+j+"/download", "", 404)
		execute(t, j, token, 200)
		execute(t, j, token, 200)
		checkJobAudit(t, j, 1, 1)
		raw := request(t, "viewer", "GET", "/api/v1/resource-jobs/"+j+"/download", "", 200)
		if !strings.Contains(string(raw), "PRIVATE_CANARY_") {
			t.Fatal("job oracle")
		}
		request(t, "editor-b", "GET", "/api/v1/resource-jobs/"+j, "", 404)
		revoke(t, key, "viewer")
		request(t, "viewer", "GET", "/api/v1/resource-jobs/"+j+"/download", "", 404)
		grant(t, key, "viewer", "export")
		request(t, "viewer", "GET", "/api/v1/resource-jobs/"+j+"/download", "", 404)
		execute(t, j, token, 200)
		request(t, "viewer", "GET", "/api/v1/resource-jobs/"+j+"/download", "", 200)
		checkJobAudit(t, j, 1, 2)
	})
	t.Run("CurrentPersonJobsUseFreshAuthorityAndAcceptEmptyStreamingCommands", func(t *testing.T) {
		h.CurrentPersonJobs = true
		defer func() { h.CurrentPersonJobs = false }()
		grant(t, key, "viewer", "export")
		paths := func(j string) string { return "/api/v1/resource-jobs/" + j }
		post := func(path string, body string, want int) string {
			t.Helper()
			r, err := http.NewRequest("POST", f.origin+path, io.NopCloser(strings.NewReader(body)))
			if err != nil {
				t.Fatal(err)
			}
			r.ContentLength = -1
			r.Header.Set("Origin", f.origin)
			r.Header.Set("X-CSRF-Token", f.view(t, browsers["viewer"]).CSRF)
			response, err := browsers["viewer"].client.Do(r)
			if err != nil {
				t.Fatal(err)
			}
			defer response.Body.Close()
			raw, err := io.ReadAll(io.LimitReader(response.Body, 4096))
			if err != nil || response.StatusCode != want {
				t.Fatalf("streamed job command got %d want %d: %s", response.StatusCode, want, raw)
			}
			var result map[string]string
			if want == 202 && (json.Unmarshal(raw, &result) != nil || result["id"] == "") {
				t.Fatal("job identity missing")
			}
			return result["id"]
		}
		post(route(key, "/export-jobs"), "x", 400)
		j := post(route(key, "/export-jobs"), "", 202)
		jobsPath := "/api/v1/resource-jobs"
		listed := func(who, want string) {
			t.Helper()
			raw := request(t, who, "GET", jobsPath, "", 200)
			var jobs []map[string]string
			if json.Unmarshal(raw, &jobs) != nil || jobs == nil {
				t.Fatalf("invalid job list: %s", raw)
			}
			for _, row := range jobs {
				if row["id"] == j {
					if want == "" || row["state"] != want || row["resource_id"] != key {
						t.Fatalf("job list exposed wrong summary: %v", row)
					}
					return
				}
			}
			if want != "" {
				t.Fatalf("expected job in state %s, got %s", want, raw)
			}
		}
		listed("viewer", "queued")
		listed("editor-a", "")
		request(t, "anonymous", "GET", jobsPath, "", 401)
		request(t, "viewer", "GET", jobsPath+"?subject=other", "", 400)
		post(paths(j)+"/execute", "x", 400)
		revoke(t, key, "viewer")
		listed("viewer", "")
		post(paths(j)+"/execute", "", 404)
		request(t, "viewer", "GET", paths(j), "", 404)
		request(t, "viewer", "GET", paths(j)+"/download", "", 404)
		var resultPresent bool
		if e := admin.QueryRow(ctx, `SELECT result IS NOT NULL FROM spatial.delivery_jobs WHERE id=$1`, j).Scan(&resultPresent); e != nil || resultPresent {
			t.Fatal("revoked person job produced an artifact", e)
		}
		checkJobAudit(t, j, 1, 0)
		grant(t, key, "viewer", "export")
		j = post(route(key, "/export-jobs"), "", 202)
		status := func(want string) {
			t.Helper()
			raw := request(t, "viewer", "GET", paths(j), "", 200)
			var result map[string]string
			if json.Unmarshal(raw, &result) != nil || result["id"] != j || result["state"] != want {
				t.Fatalf("job status = %s, want %s", raw, want)
			}
		}
		status("queued")
		post(paths(j)+"/execute", "", 200)
		post(paths(j)+"/execute", "", 200)
		checkJobAudit(t, j, 1, 1)
		status("complete")
		listed("viewer", "complete")
		request(t, "viewer", "GET", paths(j)+"/download", "", 200)
		revoke(t, key, "viewer")
		listed("viewer", "")
		request(t, "viewer", "GET", paths(j), "", 404)
		request(t, "viewer", "GET", paths(j)+"/download", "", 404)
		grant(t, key, "viewer", "export")
		status("queued")
		listed("viewer", "queued")
		request(t, "viewer", "GET", paths(j)+"/download", "", 404)
		post(paths(j)+"/execute", "", 200)
		status("complete")
		request(t, "viewer", "GET", paths(j)+"/download", "", 200)
		checkJobAudit(t, j, 1, 2)
		lock, err := admin.Begin(ctx)
		if err != nil {
			t.Fatal(err)
		}
		defer lock.Rollback(ctx)
		if _, err := lock.Exec(ctx, `SELECT 1 FROM spatial.delivery_jobs WHERE id=$1 FOR UPDATE`, j); err != nil {
			t.Fatal(err)
		}
		unavailable := request(t, "viewer", "GET", jobsPath, "", 503)
		if strings.Contains(string(unavailable), j) {
			t.Fatal("partial job data escaped on dependency failure")
		}
		if err := lock.Rollback(ctx); err != nil {
			t.Fatal(err)
		}
		listed("viewer", "complete")
		exec(t, `UPDATE spatial.delivery_jobs SET expires_at=clock_timestamp()-interval '1 second' WHERE id=$1`, j)
		listed("viewer", "")
		revoke(t, key, "viewer")
		publicJob := post(route(pub, "/export-jobs"), "", 202)
		exec(t, `UPDATE spatial.actor_authorities SET active=false WHERE issuer=$1 AND subject=$2`, c.Issuer, material.Subjects["viewer"])
		defer exec(t, `UPDATE spatial.actor_authorities SET active=true WHERE issuer=$1 AND subject=$2`, c.Issuer, material.Subjects["viewer"])
		request(t, "viewer", "GET", jobsPath, "", 403)
		const unknownJob = "05050000-0000-4000-8000-00000000dead"
		for _, suffix := range []string{"", "/download"} {
			known := request(t, "viewer", "GET", paths(publicJob)+suffix, "", 404)
			absent := request(t, "viewer", "GET", paths(unknownJob)+suffix, "", 404)
			if string(known) != string(absent) {
				t.Fatal("inactive and unknown jobs gave different refusals")
			}
		}
		post(paths(publicJob)+"/execute", "", 404)
		post(paths(unknownJob)+"/execute", "", 404)
		post(route(pub, "/export-jobs"), "", 403)
		request(t, "anonymous", "GET", route(pub, "/export"), "", 200)
	})
	t.Run("OwnerGrantChangesAreBoundedIdempotentAndReauthorizeReads", func(t *testing.T) {
		h.CurrentPersonJobs = true
		defer func() { h.CurrentPersonJobs = false }()
		resource := create(t, "editor-a", 115)
		change := func(who, kind, key, command string, status int) []byte {
			t.Helper()
			r, err := http.NewRequest("POST", f.origin+"/api/v1/resource-grants/"+kind+"/"+resource, strings.NewReader(command))
			if err != nil {
				t.Fatal(err)
			}
			r.Header.Set("Content-Type", "application/json")
			r.Header.Set("Origin", f.origin)
			r.Header.Set("X-CSRF-Token", f.view(t, browsers[who]).CSRF)
			r.Header.Set("Idempotency-Key", key)
			res, err := browsers[who].client.Do(r)
			if err != nil {
				t.Fatal(err)
			}
			defer res.Body.Close()
			raw, err := io.ReadAll(io.LimitReader(res.Body, 4096))
			if err != nil || res.StatusCode != status {
				t.Fatalf("grant mutation status %d want %d", res.StatusCode, status)
			}
			return raw
		}
		grant := fmt.Sprintf(`{"action":"grant","subject":%q,"revision":1,"permissions":["read"]}`, material.Subjects["viewer"])
		revoke := fmt.Sprintf(`{"action":"revoke","subject":%q,"revision":1}`, material.Subjects["viewer"])
		change("editor-b", "area", "non-owner-write-01", grant, 404)
		change("editor-a", "saved_route", "wrong-kind-write-01", grant, 404)
		change("editor-a", "area", "stale-owner-write-01", strings.Replace(grant, `"revision":1`, `"revision":2`, 1), 412)
		change("editor-a", "area", "foreign-authority-01", strings.Replace(grant, `"revision":1`, `"revision":1,"issuer":"not-selected-by-client"`, 1), 400)
		first := change("editor-a", "area", "owner-grant-write-01", grant, 200)
		if retry := change("editor-a", "area", "owner-grant-write-01", grant, 200); string(first) != string(retry) {
			t.Fatal("grant retry did not reuse the receipt")
		}
		change("editor-a", "area", "owner-grant-write-01", revoke, 409)
		request(t, "viewer", "GET", route(resource, ""), "", 200)
		change("editor-a", "area", "owner-revoke-write-01", revoke, 200)
		request(t, "viewer", "GET", route(resource, ""), "", 404)
		var events int
		err := admin.QueryRow(ctx, `SELECT count(*) FROM spatial.permission_events WHERE resource_id=$1 AND operation IN ('grant','revoke')`, resource).Scan(&events)
		if err != nil || events != 2 {
			t.Fatal("wrong number of audited grant mutations", events, err)
		}
	})
	t.Run("MachineScopeCannotReadUserDataOrMixCookies", func(t *testing.T) {
		for _, path := range []string{route(key, ""), route(key, "/history"), "/api/v1/resources", "/api/v1/resource-jobs/" + id(950)} {
			request(t, "anonymous", "GET", path, token, 401)
		}
		request(t, "viewer", "POST", "/api/v1/machine/resource-jobs/"+id(950)+"/execute", token, 401)
		request(t, "anonymous", "POST", "/api/v1/machine/resource-jobs/"+id(950)+"/execute", "", 401)
	})
	t.Run("JobAuditWriteFailureRollsBackJob", func(t *testing.T) {
		// The application role can append, while the operator alone can
		// inspect receipts and inject a database failure on this owned fixture.
		if _, err := pool.Exec(ctx, `SELECT * FROM spatial.delivery_job_audit`); err == nil {
			t.Fatal("application role can read the audit ledger")
		}
		j := enqueue(t, "editor-a", key)
		exec(t, `REVOKE INSERT ON spatial.delivery_job_audit FROM maps_spatial`)
		defer exec(t, `GRANT INSERT ON spatial.delivery_job_audit TO maps_spatial`)
		request(t, "editor-a", "POST", route(key, "/export-jobs"), "", 503)
		execute(t, j, token, 503)
		var queued, finished int
		err := admin.QueryRow(ctx, `SELECT count(*), count(result) FROM spatial.delivery_jobs
			WHERE id=$1 OR id NOT IN (SELECT job_id FROM spatial.delivery_job_audit WHERE event='queued')`, j).Scan(&queued, &finished)
		if err != nil || queued != 1 || finished != 0 {
			t.Fatal("job without its audit committed", queued, finished, err)
		}
	})
	t.Run("MachineExpiryDuringExecutionRollsBackResultAndAudit", func(t *testing.T) {
		grant(t, key, "viewer", "export")
		j := enqueue(t, "viewer", key)
		// PostgreSQL injects bounded delay after result generation, while
		// the real machine request still holds its credential and job locks.
		exec(t, `CREATE FUNCTION spatial.delay_job_audit() RETURNS trigger LANGUAGE plpgsql AS $$
			BEGIN IF NEW.event='completed' THEN PERFORM pg_sleep(2); END IF; RETURN NEW; END $$;
			CREATE TRIGGER integration_delay_job_audit BEFORE INSERT ON spatial.delivery_job_audit
			FOR EACH ROW EXECUTE FUNCTION spatial.delay_job_audit()`)
		defer exec(t, `DROP TRIGGER integration_delay_job_audit ON spatial.delivery_job_audit; DROP FUNCTION spatial.delay_job_audit()`)
		expiresSoon := machineToken(t, client, time.Now().Add(time.Second))
		started := time.Now()
		execute(t, j, expiresSoon, 401)
		if time.Since(started) < 2*time.Second {
			t.Fatal("machine credential expired before the intended write boundary")
		}
		request(t, "viewer", "GET", "/api/v1/resource-jobs/"+j+"/download", "", 404)
		checkJobAudit(t, j, 1, 0)
	})
	t.Run("MachineRotationExpiryRevocationAndSharedQuota", func(t *testing.T) {
		client := id(501)
		exec(t, `INSERT INTO spatial.machine_clients(id,requests_per_minute) VALUES($1,2)`, client)
		old := machineToken(t, client, time.Now().Add(time.Hour))
		fresh := machineToken(t, client, time.Now().Add(time.Hour))
		j := enqueue(t, "editor-a", key)
		execute(t, j, old, 200)
		execute(t, j, fresh, 200)
		execute(t, j, fresh, 429)
		exec(t, `UPDATE spatial.machine_clients SET window_start=clock_timestamp()-interval '61 seconds' WHERE id=$1`, client)
		execute(t, j, fresh, 200)
		hash := sha256.Sum256([]byte(old))
		exec(t, `UPDATE spatial.machine_credentials SET revoked=true WHERE token_sha256=$1`, hex.EncodeToString(hash[:]))
		execute(t, j, old, 401)
		exp := machineToken(t, client, time.Now().Add(350*time.Millisecond))
		time.Sleep(400 * time.Millisecond)
		execute(t, j, exp, 401)
		exec(t, `UPDATE spatial.machine_clients SET active=false WHERE id=$1`, client)
		execute(t, j, fresh, 401)
	})
	t.Run("ServiceRolesCannotDiscoverPrivateSourcesOrProvisionMachines", func(t *testing.T) {
		for name, dsn := range material.DeniedDSNs {
			conn, e := pgx.Connect(ctx, dsn)
			if e != nil {
				t.Fatal(e)
			}
			for _, sql := range []string{`SELECT * FROM spatial.delivery_jobs`, `SELECT * FROM spatial.machine_credentials`, `SELECT * FROM spatial.permissions_fixture_documents`} {
				if _, e = conn.Exec(ctx, sql); e == nil {
					t.Fatal(name + " bypass")
				}
			}
			conn.Close(context.Background())
		}
		for _, sql := range []string{`UPDATE spatial.machine_credentials SET revoked=false`, `UPDATE spatial.machine_clients SET requests_per_minute=600`, `INSERT INTO spatial.machine_clients(id,requests_per_minute) VALUES(gen_random_uuid(),600)`} {
			if _, e = pool.Exec(ctx, sql); e == nil {
				t.Fatal("service provisioned machine authority")
			}
		}
	})
	t.Run("CurrentInactiveActorAndExpiredQueuedIdentityFailClosed", func(t *testing.T) {
		j := enqueue(t, "editor-a", key)
		exec(t, `UPDATE spatial.delivery_jobs SET expires_at=clock_timestamp()-interval '1 second' WHERE id=$1`, j)
		execute(t, j, token, 401)
		exec(t, `UPDATE spatial.actor_authorities SET active=false WHERE issuer=$1 AND subject=$2`, c.Issuer, material.Subjects["editor-a"])
		request(t, "editor-a", "GET", route(key, ""), "", 404)
		request(t, "anonymous", "GET", route(pub, ""), "", 200)
		exec(t, `UPDATE spatial.actor_authorities SET active=true WHERE issuer=$1 AND subject=$2`, c.Issuer, material.Subjects["editor-a"])
	})
	t.Run("ResponseAuthorizationSerializesBothRevokeOrders", func(t *testing.T) {
		key := create(t, "editor-a", 90)
		grant(t, key, "viewer", "read")
		waiters := func(want int) {
			t.Helper()
			until := time.Now().Add(3 * time.Second)
			for time.Now().Before(until) {
				var n int
				exec(t, `SELECT pg_stat_clear_snapshot()`)
				if e := admin.QueryRow(ctx, `SELECT count(*) FROM pg_stat_activity WHERE wait_event_type='Lock' AND query LIKE 'SELECT id::text,kind,owner_issuer%'`).Scan(&n); e != nil {
					t.Fatal(e)
				}
				if n >= want {
					return
				}
				time.Sleep(10 * time.Millisecond)
			}
			t.Fatal("SQL lock barrier not reached")
		}
		// Revoke is enqueued before the actual HTTP read at a held SQL row lock.
		gate, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		defer gate.Rollback(context.Background())
		if _, e = gate.Exec(ctx, `SELECT id FROM spatial.resource_authorities WHERE id=$1 FOR UPDATE`, key); e != nil {
			t.Fatal(e)
		}
		revoked := make(chan error, 1)
		read := make(chan []byte, 1)
		go func() {
			revoked <- s.Revoke(ctx, principals["editor-a"], key, 1, c.Issuer, material.Subjects["viewer"])
		}()
		waiters(1)
		go func() { read <- request(t, "viewer", "GET", route(key, ""), "", 404) }()
		waiters(2)
		if e = gate.Commit(ctx); e != nil {
			t.Fatal(e)
		}
		if e = <-revoked; e != nil {
			t.Fatal(e)
		}
		select {
		case raw := <-read:
			if strings.Contains(string(raw), "CANARY") {
				t.Fatal("revoke-first bytes")
			}
		case <-ctx.Done():
			t.Fatal("read deadline")
		}
		// The response projection holds the authorization lock before first bytes.
		grant(t, key, "viewer", "read")
		entered := make(chan struct{})
		release := make(chan struct{})
		h.Domain = gatedDeliveryDomain{entered: entered, release: release}
		go func() { read <- request(t, "viewer", "GET", route(key, ""), "", 200) }()
		select {
		case <-entered:
		case <-ctx.Done():
			t.Fatal("projection barrier")
		}
		go func() {
			revoked <- s.Revoke(ctx, principals["editor-a"], key, 1, c.Issuer, material.Subjects["viewer"])
		}()
		waiters(1)
		close(release)
		select {
		case raw := <-read:
			if !strings.Contains(string(raw), "PRIVATE_CANARY_") {
				t.Fatal("authorized snapshot absent")
			}
		case <-ctx.Done():
			t.Fatal("read deadline")
		}
		if e = <-revoked; e != nil {
			t.Fatal(e)
		}
		h.Domain = deliveryFixtureDomain{}
		request(t, "viewer", "GET", route(key, ""), "", 404)
		t.Log("observed actual HTTP revoke-before-projection denial and projection-before-revoke snapshot, using SQL waiters before emitting bytes")
	})
	t.Run("QueueRequiresCSRFAndResponseFailureRollsBack", func(t *testing.T) {
		r, _ := http.NewRequest("POST", f.origin+route(key, "/export-jobs"), nil)
		r.Header.Set("Origin", f.origin)
		res, e := browsers["editor-a"].client.Do(r)
		if e != nil {
			t.Fatal(e)
		}
		res.Body.Close()
		if res.StatusCode != 403 {
			t.Fatal("missing csrf")
		}
		broken, e := delivery.New(s, deliveryFixtureDomain{oversize: true}, func(r *http.Request) (access.Identity, error) { return principals["editor-a"], nil }, c.PublicOrigin)
		if e != nil {
			t.Fatal(e)
		}
		recorder := httptest.NewRecorder()
		r = httptest.NewRequest("GET", route(key, ""), nil)
		broken.ServeHTTP(recorder, r)
		if recorder.Code != 503 || strings.Contains(recorder.Body.String(), "CANARY") {
			t.Fatal("unbounded response")
		}
	})
	t.Run("UnexportableResourceIsNeverQueued", func(t *testing.T) {
		// A resource the actor may export but the domain has no export projection for
		// (a published metadata record in the product) is refused before any job row.
		h.Domain = unexportableDomain{}
		defer func() { h.Domain = deliveryFixtureDomain{} }()
		count := func() string {
			var n string
			if e := admin.QueryRow(ctx, `SELECT count(*)::text FROM spatial.delivery_jobs WHERE resource_id=$1`, pub).Scan(&n); e != nil {
				t.Fatal(e)
			}
			return n
		}
		before := count()
		refused := request(t, "editor-a", "POST", route(pub, "/export-jobs"), "", 404)
		absent := request(t, "editor-a", "POST", route(id(999), "/export-jobs"), "", 404)
		code := func(raw []byte) string {
			var v struct{ Error struct{ Code string } }
			_ = json.Unmarshal(raw, &v)
			return v.Error.Code
		}
		if code(refused) != "NOT_FOUND" || code(refused) != code(absent) || strings.Contains(string(refused), pub) || count() != before {
			t.Fatal("an unexportable resource was queued or disclosed")
		}
	})
	t.Log("16 shared representation inventories exercise real BFF, native decoded MVT, transactional jobs and audit, and scoped machine lifecycle.")
}

type deliveryFixtureDomain struct{ oversize bool }

func (d deliveryFixtureDomain) Project(ctx context.Context, tx pgx.Tx, r access.Resource, v delivery.View) (delivery.Payload, error) {
	if d.oversize {
		return delivery.Payload{Type: "application/json", Data: make([]byte, delivery.MaxResponse+1)}, nil
	}
	public := r.Visibility == "public" && r.Publication == "published"
	var raw []byte
	kind := "application/json"
	switch v.Name {
	case "tile":
		// SQL selects the exact allowed properties before native MVT encoding.
		if public {
			err := tx.QueryRow(ctx, `SELECT ST_AsMVT(t,'resources',4096,'geom') FROM (SELECT id::text,public_label AS label,ST_AsMVTGeom(ST_Transform(geom,3857),ST_TileEnvelope($2,$3,$4),4096,64,true) geom FROM spatial.permissions_fixture_documents WHERE id=$1) t`, r.ID, v.Z, v.X, v.Y).Scan(&raw)
			return delivery.Payload{Type: "application/vnd.mapbox-vector-tile", Data: raw}, err
		}
		err := tx.QueryRow(ctx, `SELECT ST_AsMVT(t,'resources',4096,'geom') FROM (SELECT id::text,public_label AS label,private_note,ST_AsMVTGeom(ST_Transform(geom,3857),ST_TileEnvelope($2,$3,$4),4096,64,true) geom FROM spatial.permissions_fixture_documents WHERE id=$1) t`, r.ID, v.Z, v.X, v.Y).Scan(&raw)
		return delivery.Payload{Type: "application/vnd.mapbox-vector-tile", Data: raw}, err
	case "history":
		err := tx.QueryRow(ctx, `SELECT COALESCE(jsonb_agg(jsonb_build_object('revision',revision,'note',note) ORDER BY revision),'[]') FROM spatial.delivery_fixture_history WHERE id=$1`, r.ID).Scan(&raw)
		return delivery.Payload{Type: kind, Data: raw}, err
	default:
		sql := `SELECT jsonb_build_object('id',id,'label',public_label) FROM spatial.permissions_fixture_documents WHERE id=$1`
		if !public {
			sql = `SELECT jsonb_build_object('id',id,'label',public_label,'note',private_note) FROM spatial.permissions_fixture_documents WHERE id=$1`
		}
		err := tx.QueryRow(ctx, sql, r.ID).Scan(&raw)
		return delivery.Payload{Type: kind, Data: raw}, err
	}
}
func (d deliveryFixtureDomain) Summary(ctx context.Context, tx pgx.Tx, r access.Resource, q string) (json.RawMessage, error) {
	var raw []byte
	err := tx.QueryRow(ctx, `SELECT jsonb_build_object('id',id,'label',public_label) FROM spatial.permissions_fixture_documents WHERE id=$1 AND strpos(lower(public_label),lower($2))>0`, r.ID, q).Scan(&raw)
	if errors.Is(err, pgx.ErrNoRows) {
		return nil, nil
	}
	return raw, err
}

// Decode actual MVT Layer keys and Value.string_value fields independently of
// its native encoder, including correct protobuf length/wire framing.
func decodeMVTStrings(t *testing.T, raw []byte) []string {
	t.Helper()
	type field struct {
		number int
		wire   int
		data   []byte
	}
	var parse func([]byte) []field
	parse = func(raw []byte) []field {
		out := []field{}
		read := func() uint64 {
			var v uint64
			for shift := 0; shift < 64; shift += 7 {
				if len(raw) == 0 {
					t.Fatal("truncated protobuf")
				}
				b := raw[0]
				raw = raw[1:]
				v |= uint64(b&127) << shift
				if b < 128 {
					return v
				}
			}
			t.Fatal("protobuf varint")
			return 0
		}
		for len(raw) > 0 {
			key := read()
			f := field{number: int(key >> 3), wire: int(key & 7)}
			switch f.wire {
			case 0:
				read()
			case 1:
				if len(raw) < 8 {
					t.Fatal("fixed64")
				}
				raw = raw[8:]
			case 2:
				n := read()
				if n > uint64(len(raw)) {
					t.Fatal("protobuf length")
				}
				f.data = raw[:n]
				raw = raw[n:]
			case 5:
				if len(raw) < 4 {
					t.Fatal("fixed32")
				}
				raw = raw[4:]
			default:
				t.Fatal("unsupported wire")
			}
			out = append(out, f)
		}
		return out
	}
	out := []string{}
	for _, tile := range parse(raw) {
		if tile.number != 3 || tile.wire != 2 {
			continue
		}
		for _, layer := range parse(tile.data) {
			if layer.number == 3 && layer.wire == 2 {
				out = append(out, string(layer.data))
			}
			if layer.number == 4 && layer.wire == 2 {
				for _, value := range parse(layer.data) {
					if value.number == 1 && value.wire == 2 {
						out = append(out, string(value.data))
					}
				}
			}
		}
	}
	if len(out) == 0 {
		t.Fatal("empty MVT")
	}
	return out
}

type unexportableDomain struct{}

func (unexportableDomain) Project(ctx context.Context, tx pgx.Tx, r access.Resource, v delivery.View) (delivery.Payload, error) {
	if v.Name == "export" {
		return delivery.Payload{}, access.ErrNotFound
	}
	return (deliveryFixtureDomain{}).Project(ctx, tx, r, v)
}
func (unexportableDomain) Summary(ctx context.Context, tx pgx.Tx, r access.Resource, q string) (json.RawMessage, error) {
	return (deliveryFixtureDomain{}).Summary(ctx, tx, r, q)
}

type gatedDeliveryDomain struct {
	entered chan struct{}
	release chan struct{}
}

func (d gatedDeliveryDomain) Project(ctx context.Context, tx pgx.Tx, r access.Resource, v delivery.View) (delivery.Payload, error) {
	close(d.entered)
	select {
	case <-d.release:
	case <-ctx.Done():
		return delivery.Payload{}, ctx.Err()
	}
	return (deliveryFixtureDomain{}).Project(ctx, tx, r, v)
}
func (d gatedDeliveryDomain) Summary(ctx context.Context, tx pgx.Tx, r access.Resource, q string) (json.RawMessage, error) {
	return (deliveryFixtureDomain{}).Summary(ctx, tx, r, q)
}
