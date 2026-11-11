package identity

import (
	"bytes"
	"context"
	"crypto/cipher"
	"crypto/rand"
	"encoding/base64"
	"encoding/json"
	"os"
	"path/filepath"
	"testing"

	"github.com/jackc/pgx/v5/pgxpool"
)

func fixtureRelayKey(t *testing.T, directory, name string) string {
	t.Helper()
	key := make([]byte, 32)
	if _, err := rand.Read(key); err != nil {
		t.Fatal(err)
	}
	path := filepath.Join(directory, name)
	if os.WriteFile(path, []byte(base64.RawURLEncoding.EncodeToString(key)), 0600) != nil {
		t.Fatal("fixture key")
	}
	return path
}
func fixtureRelayRing(t *testing.T, directory string, config relayKeyringConfig) string {
	t.Helper()
	data, err := json.Marshal(config)
	if err != nil {
		t.Fatal(err)
	}
	path := filepath.Join(directory, "keyring.json")
	if os.WriteFile(path, data, 0600) != nil {
		t.Fatal("fixture keyring")
	}
	return path
}

func TestJavaRelayKeyOverlapPreservesLegacyAndAuthenticatesTheEnvelope(t *testing.T) {
	_, _, _, _, state := adapterFixture(t)
	directory := t.TempDir()
	old := fixtureRelayKey(t, directory, "old")
	next := fixtureRelayKey(t, directory, "next")
	legacy, err := NewPostgresRelayStore(&pgxpool.Pool{}, old, 2)
	if err != nil {
		t.Fatal(err)
	}
	config := relayKeyringConfig{Version: 1, Active: "old", Keys: map[string]string{"old": old, "next": next}, Legacy: old, WriteLegacy: true}
	path := fixtureRelayRing(t, directory, config)
	readers, err := NewPostgresRelayStoreWithKeyring(&pgxpool.Pool{}, path, 2)
	if err != nil {
		t.Fatal(err)
	}
	original, err := legacy.seal("lookup-a", state)
	if err != nil {
		t.Fatal(err)
	}
	if _, err = readers.open("lookup-a", state.Generation, original); err != nil {
		t.Fatal("overlap reader lost legacy row")
	}
	prepared, err := readers.seal("lookup-a", state)
	if err != nil || bytes.HasPrefix(prepared, []byte(relayEnvelopeMagic)) {
		t.Fatal("reader rollout changed write format")
	}
	if _, err = legacy.open("lookup-a", state.Generation, prepared); err != nil {
		t.Fatal("old readers stranded before writer switch")
	}
	if _, err = readers.Rewrap(context.Background(), 1); err == nil {
		t.Fatal("legacy writers permitted migration")
	}
	config.Active = "next"
	config.WriteLegacy = false
	fixtureRelayRing(t, directory, config)
	writers, err := NewPostgresRelayStoreWithKeyring(&pgxpool.Pool{}, path, 2)
	if err != nil {
		t.Fatal(err)
	}
	sealed, err := writers.seal("lookup-a", state)
	if err != nil || !bytes.HasPrefix(sealed, relayHeader("next")) {
		t.Fatal("new writer did not label key")
	}
	if _, err = readers.open("lookup-a", state.Generation, sealed); err != nil {
		t.Fatal("previous overlap readers lost new frame")
	}
	// Loaded configuration is immutable even when the operator replaces its file.
	again, _ := readers.seal("lookup-a", state)
	if _, err = legacy.open("lookup-a", state.Generation, again); err != nil {
		t.Fatal("configuration changed live")
	}
	for _, test := range []struct {
		name, id, generation string
		data                 []byte
	}{
		{"lookup", "lookup-b", state.Generation, sealed}, {"generation", "lookup-a", "foreign", sealed},
		{"truncated", "lookup-a", state.Generation, sealed[:len(relayEnvelopeMagic)]},
	} {
		t.Run(test.name, func(t *testing.T) {
			if _, err := writers.open(test.id, test.generation, test.data); err == nil {
				t.Fatal("altered frame accepted")
			}
		})
	}
	tampered := bytes.Clone(sealed)
	tampered[len(tampered)-1] ^= 1
	if _, err = writers.open("lookup-a", state.Generation, tampered); err == nil {
		t.Fatal("tampered ciphertext")
	}
	// Bind the key ID even if two trusted labels happen to reference the same key.
	same := *writers
	same.keys = map[string]cipher.AEAD{"next": writers.keys["next"], "same": writers.keys["next"]}
	tampered = bytes.Clone(sealed)
	copy(tampered[len(relayEnvelopeMagic)+1:], []byte("same"))
	if _, err = same.open("lookup-a", state.Generation, tampered); err == nil {
		t.Fatal("key identifier was not authenticated")
	}
	config.Keys = map[string]string{"next": next}
	config.Legacy = ""
	fixtureRelayRing(t, directory, config)
	retired, err := NewPostgresRelayStoreWithKeyring(&pgxpool.Pool{}, path, 2)
	if err != nil {
		t.Fatal(err)
	}
	if _, err = retired.open("lookup-a", state.Generation, original); err == nil {
		t.Fatal("retired legacy key accepted")
	}
	if _, err = retired.open("lookup-a", state.Generation, sealed); err != nil {
		t.Fatal("current key refused after retirement")
	}
}

func TestJavaRelayKeyringRefusesUnsafeConfigurationBeforeDatabaseWork(t *testing.T) {
	directory := t.TempDir()
	old := fixtureRelayKey(t, directory, "old")
	for _, config := range []relayKeyringConfig{
		{Version: 2, Active: "old", Keys: map[string]string{"old": old}},
		{Version: 1, Active: "missing", Keys: map[string]string{"old": old}},
		{Version: 1, Active: "../old", Keys: map[string]string{"../old": old}},
		{Version: 1, Active: "old", Keys: map[string]string{"old": "relative"}},
		{Version: 1, Active: "old", Keys: map[string]string{"old": old}, WriteLegacy: true},
		{Version: 1, Active: "a", Keys: map[string]string{"a": old, "b": old, "c": old, "d": old, "e": old}},
	} {
		if _, err := NewPostgresRelayStoreWithKeyring(&pgxpool.Pool{}, fixtureRelayRing(t, directory, config), 2); err == nil {
			t.Fatal("unsafe configuration admitted")
		}
	}
	path := fixtureRelayRing(t, directory, relayKeyringConfig{Version: 1, Active: "old", Keys: map[string]string{"old": old}})
	if os.Chmod(path, 0644) != nil {
		t.Fatal("fixture permissions")
	}
	if _, err := NewPostgresRelayStoreWithKeyring(&pgxpool.Pool{}, path, 2); err == nil {
		t.Fatal("world-readable configuration")
	}
}
