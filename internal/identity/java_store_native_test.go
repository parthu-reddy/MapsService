package identity

import (
	"bytes"
	"context"
	"encoding/base64"
	"encoding/json"
	"errors"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/httpapi"
	"net/http"
	"net/http/httptest"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func TestJavaRelayPostgres(t *testing.T) {
	path := os.Getenv("MAPS_JAVA_RELAY_TEST_DSN")
	if path == "" {
		t.Skip("requires owned disposable PostGIS fixture")
	}
	data, err := os.ReadFile(path)
	if err != nil {
		t.Fatal("fixture DSN unavailable")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 12*time.Second)
	defer cancel()
	config, err := pgxpool.ParseConfig(strings.TrimSpace(string(data)))
	if err != nil {
		t.Fatal("fixture configuration")
	}
	config.MaxConns = 4
	config.ConnConfig.RuntimeParams["role"] = "maps_relay"
	database.ProtectPool(config)
	pool, err := pgxpool.NewWithConfig(ctx, config)
	if err != nil {
		t.Fatal("pool configuration")
	}
	defer pool.Close()
	if pool.Ping(ctx) != nil {
		t.Fatal("runtime schema/role connection")
	}
	key := filepath.Join(t.TempDir(), "key")
	if os.WriteFile(key, []byte(base64.RawURLEncoding.EncodeToString(make([]byte, 32))), 0600) != nil {
		t.Fatal("fixture key")
	}
	one, err := NewPostgresRelayStore(pool, key, 2)
	if err != nil {
		t.Fatal("relay store")
	}
	two, err := NewPostgresRelayStore(pool, key, 2)
	if err != nil {
		t.Fatal("second store")
	}
	now := time.Now().UTC()
	state := RelayState{Generation: strings.Repeat("g", 43), Credential: "private-credential-fixture", CredentialExpires: now.Add(10 * time.Minute), Subject: "11111111-1111-4111-8111-111111111111", SessionID: "22222222-2222-4222-8222-222222222222", CSRF: strings.Repeat("c", 43), Created: now, Expires: now.Add(10 * time.Minute), LastActivity: now}
	id := strings.Repeat("a", 64)
	if one.Create(ctx, id, state) != nil {
		t.Fatal("create")
	}
	loaded, ok, err := two.Load(ctx, id)
	if err != nil || !ok || loaded.Credential != state.Credential {
		t.Fatal("cross-store persisted relay")
	}
	var sealed []byte
	if pool.QueryRow(ctx, `SELECT sealed FROM platform.browser_identity_relays WHERE lookup_hash=$1`, id).Scan(&sealed) != nil || strings.Contains(string(sealed), state.Credential) {
		t.Fatal("credential plaintext persisted")
	}
	// Two replicas racing the same generation cannot both win or resurrect it.
	var won atomic.Int32
	var group sync.WaitGroup
	for i, store := range []*PostgresRelayStore{one, two} {
		group.Add(1)
		go func(i int, store *PostgresRelayStore) {
			defer group.Done()
			next := state
			next.Generation = strings.Repeat(string(rune('h'+i)), 43)
			next.PendingLogout = true
			ok, err := store.Replace(ctx, id, state.Generation, next)
			if err != nil {
				t.Error("CAS failure")
			}
			if ok {
				won.Add(1)
			}
		}(i, store)
	}
	group.Wait()
	if won.Load() != 1 {
		t.Fatal("generation race")
	}
	pending, err := one.Pending(ctx, 1)
	if err != nil || len(pending) != 1 {
		t.Fatal("pending persisted")
	}
	again, err := two.Pending(ctx, 1)
	if err != nil || len(again) != 0 {
		t.Fatal("replica lease amplification")
	}
	receipt := pending[id]
	expected := receipt.Generation
	receipt.Generation = strings.Repeat("r", 43)
	receipt.UpstreamRevoked = true
	receipt.Credential = ""
	if ok, err := two.Replace(ctx, id, expected, receipt); err != nil || !ok {
		t.Fatal("logout receipt")
	}
	receipt, ok, err = one.Load(ctx, id)
	if err != nil || !ok || !receipt.PendingLogout || !receipt.UpstreamRevoked || receipt.Credential != "" {
		t.Fatal("logout receipt restart")
	}
	// The non-evictable actor counter is shared across replicas/connections.
	actor := strings.Repeat("f", 64)
	var admitted atomic.Int32
	for i := 0; i < 40; i++ {
		group.Add(1)
		go func() {
			defer group.Done()
			retry, err := two.AdmitActor(ctx, actor, "read", 17)
			if err != nil {
				t.Error("shared quota failure")
			}
			if retry == 0 {
				admitted.Add(1)
			} else if retry > 60 {
				t.Error("retry hint beyond the one-minute window")
			}
		}()
	}
	group.Wait()
	if admitted.Load() != 17 {
		t.Fatal("replica actor admission exceeded")
	}
	// The refusal names the remaining seconds of the database's fixed minute window.
	var remaining float64
	if err := pool.QueryRow(ctx, `SELECT extract(epoch FROM date_trunc('minute',clock_timestamp())+interval '1 minute'-clock_timestamp())`).Scan(&remaining); err != nil {
		t.Fatal("window oracle unavailable")
	}
	if retry, err := one.AdmitActor(ctx, actor, "read", 17); err != nil || retry < 1 || retry > 60 || float64(retry) < remaining-1 || float64(retry) > remaining+1 {
		t.Fatalf("refused actor retry %d does not match the %.1fs window reset", retry, remaining)
	}
	// Heavy-operation budgets are shared across replicas the same way.
	var heavy atomic.Int32
	for i := 0; i < 40; i++ {
		group.Add(1)
		store := one
		if i%2 == 1 {
			store = two
		}
		go func() {
			defer group.Done()
			retry, err := store.AdmitHeavy(ctx, "scoped:matrix:"+strings.Repeat("e", 64), 9)
			if err != nil {
				t.Error("shared heavy admission failure")
				return
			}
			if retry == 0 {
				heavy.Add(1)
			} else if retry > 60 {
				t.Error("heavy retry hint beyond the one-minute window")
			}
		}()
	}
	group.Wait()
	if heavy.Load() != 9 {
		t.Fatal("replica heavy admission exceeded", heavy.Load())
	}
	if one.Create(ctx, strings.Repeat("b", 64), state) != nil {
		t.Fatal("second relay")
	}
	if !errors.Is(two.Create(ctx, strings.Repeat("c", 64), state), access.ErrOverloaded) {
		t.Fatal("global capacity exceeded")
	}
	t.Run("DedicatedRelayRoleIsolation", func(t *testing.T) {
		var role string
		if pool.QueryRow(ctx, `SELECT current_user`).Scan(&role) != nil || role != "maps_relay" {
			t.Fatal("relay pool does not use its dedicated role")
		}
		raw, err := os.ReadFile(os.Getenv("MAPS_JAVA_RELAY_TEST_OPERATOR_DSN"))
		if err != nil {
			t.Fatal("owned operator fixture unavailable")
		}
		operator, err := pgxpool.New(ctx, strings.TrimSpace(string(raw)))
		for i := range raw {
			raw[i] = 0
		}
		if err != nil {
			t.Fatal("owned operator connection unavailable")
		}
		defer operator.Close()
		for _, other := range []string{"maps_spatial", "maps_routing", "maps_ingest", "maps_martin"} {
			for _, table := range []string{"platform.browser_identity_relays", "platform.browser_identity_admission"} {
				for _, privilege := range []string{"SELECT", "INSERT", "UPDATE", "DELETE"} {
					var allowed bool
					if operator.QueryRow(ctx, `SELECT has_table_privilege($1,$2,$3)`, other, table, privilege).Scan(&allowed) != nil || allowed {
						t.Fatal("unrelated capability can access relay state", other, privilege)
					}
				}
			}
		}
		// Verify the actual shared service role receives permission denied, not just metadata.
		connection, err := operator.Acquire(ctx)
		if err != nil {
			t.Fatal("owned role probe")
		}
		defer connection.Release()
		if _, err = connection.Exec(ctx, `SET ROLE maps_spatial`); err != nil {
			t.Fatal("owned role selection")
		}
		for _, query := range []string{`SELECT sealed FROM platform.browser_identity_relays LIMIT 1`, `UPDATE platform.browser_identity_relays SET retain_until=retain_until WHERE false`, `DELETE FROM platform.browser_identity_admission WHERE false`} {
			_, err = connection.Exec(ctx, query)
			var denied *pgconn.PgError
			if !errors.As(err, &denied) || denied.Code != "42501" {
				t.Fatal("shared domain role was not refused")
			}
		}
		// Dedicated relay login cannot acquire domain authority or read domain actor tables.
		if _, err = pool.Exec(ctx, `SET ROLE maps_spatial`); err == nil {
			t.Fatal("relay login acquired domain role")
		}
		if _, err = pool.Exec(ctx, `SELECT * FROM spatial.actor_authorities LIMIT 0`); err == nil {
			t.Fatal("relay role read domain authority")
		}
	})
	t.Run("CorruptPendingRowsAreQuarantinedWithoutStarvingValidRows", func(t *testing.T) {
		singleConfig := config.Copy()
		singleConfig.MaxConns = 1
		single, err := pgxpool.NewWithConfig(ctx, singleConfig)
		if err != nil {
			t.Fatal("single-connection fixture")
		}
		defer single.Close()
		store, err := NewPostgresRelayStore(single, key, 10)
		if err != nil {
			t.Fatal("pending store")
		}
		ids := []string{strings.Repeat("c", 64), strings.Repeat("d", 64), strings.Repeat("e", 64)}
		defer func() {
			for _, id := range ids {
				_, _ = pool.Exec(context.Background(), `DELETE FROM platform.browser_identity_relays WHERE lookup_hash=$1`, id)
			}
		}()
		for i, id := range ids {
			row := state
			row.Generation = strings.Repeat(string(rune('s'+i)), 43)
			row.PendingLogout = true
			if i == 2 {
				row.PendingLogout = false
			}
			if store.Create(ctx, id, row) != nil {
				t.Fatal("pending row fixture")
			}
			if i == 1 {
				var frame []byte
				if pool.QueryRow(ctx, `SELECT sealed FROM platform.browser_identity_relays WHERE lookup_hash=$1`, id).Scan(&frame) != nil {
					t.Fatal("owned frame read")
				}
				frame[len(frame)-1] ^= 1
				if _, err = pool.Exec(ctx, `UPDATE platform.browser_identity_relays SET sealed=$2 WHERE lookup_hash=$1`, id, frame); err != nil {
					t.Fatal("owned frame corruption")
				}
			}
			if i == 2 {
				if _, err = pool.Exec(ctx, `UPDATE platform.browser_identity_relays SET pending_logout=true WHERE lookup_hash=$1`, id); err != nil {
					t.Fatal("owned pending mismatch")
				}
			}
		}
		work, stop := context.WithTimeout(ctx, time.Second)
		defer stop()
		var diagnostics bytes.Buffer
		var pending map[string]RelayState
		handler := httpapi.NewTelemetry("edge", &diagnostics).Wrap(http.HandlerFunc(func(_ http.ResponseWriter, r *http.Request) { pending, err = store.Pending(r.Context(), 3) }))
		handler.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest("GET", "http://internal/", nil).WithContext(work))
		if err != nil || len(pending) != 1 || pending[ids[0]].Credential != state.Credential {
			t.Fatal("corrupt row discarded or blocked valid leased row")
		}
		records := identityRecords(t, diagnostics.String())
		for i, cause := range []string{"invalid_envelope", "invalid_pending_state"} {
			if !hasIdentityRecord(records, "reconcile", "quarantine", cause) {
				t.Fatal("invalid pending row was not safely logged")
			}

			var got string
			var revoked bool
			if pool.QueryRow(ctx, `SELECT quarantine_cause,upstream_revoked FROM platform.browser_identity_relays WHERE lookup_hash=$1`, ids[i+1]).Scan(&got, &revoked) != nil || got != cause || revoked {
				t.Fatal("bad pending row not explicitly quarantined, or revoke fabricated")
			}
			if _, active, err := store.Load(ctx, ids[i+1]); err != nil || active {
				t.Fatal("quarantined relay became active")
			}
		}
		again, err := store.Pending(ctx, 3)
		if err != nil || len(again) != 0 {
			t.Fatal("quarantined rows re-entered pending leases")
		}
	})

	t.Run("KeyOverlapRetirementAndAtomicRewrap", func(t *testing.T) {
		directory := t.TempDir()
		next := fixtureRelayKey(t, directory, "next")
		configuration := relayKeyringConfig{Version: 1, Active: "old", Keys: map[string]string{"old": key, "next": next}, Legacy: key, WriteLegacy: true}
		path := fixtureRelayRing(t, directory, configuration)
		readers, err := NewPostgresRelayStoreWithKeyring(pool, path, 2)
		if err != nil {
			t.Fatal(err)
		}
		second := strings.Repeat("b", 64)
		original := map[string][]byte{}
		for _, id := range []string{id, second} {
			var raw []byte
			if pool.QueryRow(ctx, `SELECT sealed FROM platform.browser_identity_relays WHERE lookup_hash=$1`, id).Scan(&raw) != nil {
				t.Fatal("original frame")
			}
			original[id] = bytes.Clone(raw)
		}
		loaded, ok, err := readers.Load(ctx, second)
		if err != nil || !ok {
			t.Fatal("prepared reader lost legacy row")
		}
		configuration.Active = "next"
		configuration.WriteLegacy = false
		fixtureRelayRing(t, directory, configuration)
		writers, err := NewPostgresRelayStoreWithKeyring(pool, path, 2)
		if err != nil {
			t.Fatal(err)
		}
		if ok, err := writers.Replace(ctx, second, loaded.Generation, loaded); err != nil || !ok {
			t.Fatal("new writer")
		}
		var before, after []byte
		if pool.QueryRow(ctx, `SELECT sealed FROM platform.browser_identity_relays WHERE lookup_hash=$1`, second).Scan(&before) != nil || !bytes.HasPrefix(before, relayHeader("next")) {
			t.Fatal("new frame not stored")
		}
		if _, ok, err := readers.Load(ctx, second); err != nil || !ok {
			t.Fatal("overlap reader lost new frame")
		}
		if pool.QueryRow(ctx, `SELECT sealed FROM platform.browser_identity_relays WHERE lookup_hash=$1`, second).Scan(&after) != nil || !bytes.Equal(before, after) {
			t.Fatal("passive read rewrote encryption/activity")
		}
		result, err := writers.Rewrap(ctx, 1)
		if err != nil || result.Rewrapped != 1 || result.Remaining != 0 {
			t.Fatal("bounded migration", result)
		}
		configuration.Keys = map[string]string{"next": next}
		configuration.Legacy = ""
		fixtureRelayRing(t, directory, configuration)
		retired, err := NewPostgresRelayStoreWithKeyring(pool, path, 2)
		if err != nil {
			t.Fatal(err)
		}
		for _, id := range []string{id, second} {
			if _, ok, err := retired.Load(ctx, id); err != nil || !ok {
				t.Fatal("retired configuration lost migrated row")
			}
		}
		if _, err := retired.open(id, receipt.Generation, original[id]); err == nil {
			t.Fatal("retired legacy ciphertext accepted")
		}
		// A later corrupt row rolls back an earlier successful rewrap in the same batch.
		configuration.Keys = map[string]string{"old": key, "next": next}
		configuration.Legacy = key
		fixtureRelayRing(t, directory, configuration)
		bad := bytes.Clone(original[second])
		bad[len(bad)-1] ^= 1
		for id, raw := range map[string][]byte{id: original[id], second: bad} {
			if _, err = pool.Exec(ctx, `UPDATE platform.browser_identity_relays SET sealed=$2 WHERE lookup_hash=$1`, id, raw); err != nil {
				t.Fatal("owned corruption fixture")
			}
		}
		if _, err := writers.Rewrap(ctx, 2); err == nil {
			t.Fatal("corrupt frame did not refuse whole batch")
		}
		if pool.QueryRow(ctx, `SELECT sealed FROM platform.browser_identity_relays WHERE lookup_hash=$1`, id).Scan(&after) != nil || !bytes.Equal(after, original[id]) {
			t.Fatal("partial migration escaped rollback")
		}
		if _, err = pool.Exec(ctx, `UPDATE platform.browser_identity_relays SET sealed=$2 WHERE lookup_hash=$1`, second, original[second]); err != nil {
			t.Fatal("owned restore")
		}
		// A locked relay cannot block an unrelated encryption batch.
		lock, err := pool.Begin(ctx)
		if err != nil {
			t.Fatal(err)
		}
		if _, err = lock.Exec(ctx, `SELECT lookup_hash FROM platform.browser_identity_relays WHERE lookup_hash=$1 FOR UPDATE`, id); err != nil {
			_ = lock.Rollback(ctx)
			t.Fatal(err)
		}
		result, err = writers.Rewrap(ctx, 1)
		_ = lock.Rollback(ctx)
		if err != nil || result.Rewrapped != 1 || result.Remaining != 1 {
			t.Fatal("locked relay blocked unrelated migration", result)
		}
		if cli := os.Getenv("MAPS_RELAY_KEY_CLI"); cli != "" {
			f, client := javaTLS(t)
			_ = f
			config := JavaAdapterConfig{Identity: client, PublicOrigin: "https://maps.test", BasePath: "/", GatewayPeerURI: "spiffe://gateway/maps", RelayDSNFile: os.Getenv("MAPS_JAVA_RELAY_TEST_DSN"), RelayKeyringFile: path, Capacity: 2}
			data, _ := json.Marshal(config)
			configPath := filepath.Join(directory, "adapter.json")
			if os.WriteFile(configPath, data, 0600) != nil {
				t.Fatal("owned CLI config")
			}
			output, err := exec.CommandContext(ctx, cli, "--config", configPath, "--batch-size", "1").CombinedOutput()
			var result struct {
				Code                 string `json:"code"`
				Rewrapped, Remaining int
				Guard                bool `json:"retirement_requires_drained_old_writers"`
			}
			if err != nil || json.Unmarshal(output, &result) != nil || result.Code != "COMPLETED" || result.Rewrapped != 1 || result.Remaining != 0 || !result.Guard || bytes.Contains(output, []byte(state.Credential)) || bytes.Contains(output, []byte("postgres://")) {
				t.Fatal("bounded operator CLI failed or exposed a private value")
			}
		} else {
			if _, err := writers.Rewrap(ctx, 1); err != nil {
				t.Fatal(err)
			}
		}
	})
	// Runtime identity cannot change schemas or inspect the migration ledger.
	if _, err = pool.Exec(ctx, `CREATE TABLE platform.forbidden_identity_test(x int)`); err == nil {
		t.Fatal("runtime schema mutation")
	}
	if _, err = pool.Exec(ctx, `SELECT * FROM maps_migrations.versions`); err == nil {
		t.Fatal("private migration ledger exposed")
	}
}
