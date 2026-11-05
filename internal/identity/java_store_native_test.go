package identity

import (
	"bytes"
	"context"
	"encoding/base64"
	"encoding/json"
	"errors"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/platform/database"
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
	config.ConnConfig.RuntimeParams["role"] = "maps_spatial"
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
			ok, err := two.AdmitActor(ctx, actor, "read", 17)
			if err != nil {
				t.Error("shared quota failure")
			}
			if ok {
				admitted.Add(1)
			}
		}()
	}
	group.Wait()
	if admitted.Load() != 17 {
		t.Fatal("replica actor admission exceeded")
	}
	if one.Create(ctx, strings.Repeat("b", 64), state) != nil {
		t.Fatal("second relay")
	}
	if !errors.Is(two.Create(ctx, strings.Repeat("c", 64), state), ErrIdentityOverload) {
		t.Fatal("global capacity exceeded")
	}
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
