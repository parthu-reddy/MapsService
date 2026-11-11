package identity

import (
	"bytes"
	"context"
	"crypto/aes"
	"crypto/cipher"
	"crypto/rand"
	"encoding/base64"
	"path/filepath"
	"regexp"

	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

const relayEnvelopeMagic = "MAPS-RELAY-V2\x00\x00\x00\x00"

var relayKeyID = regexp.MustCompile(`^[A-Za-z0-9_-]{1,64}$`)

type relayKeyringConfig struct {
	Version     int               `json:"version"`
	Active      string            `json:"active_key_id"`
	Keys        map[string]string `json:"key_files"`
	Legacy      string            `json:"legacy_key_file,omitempty"`
	WriteLegacy bool              `json:"write_legacy,omitempty"`
}

func relayCipher(path string) (cipher.AEAD, error) {
	key, err := protectedFile(path, 64)
	if err != nil {
		return nil, err
	}
	defer func() {
		for i := range key {
			key[i] = 0
		}
	}()
	decoded, err := base64.RawURLEncoding.DecodeString(string(key))
	if err != nil || len(decoded) != 32 {
		return nil, access.ErrUnavailable
	}
	block, err := aes.NewCipher(decoded)
	for i := range decoded {
		decoded[i] = 0
	}
	if err != nil {
		return nil, access.ErrUnavailable
	}
	result, err := cipher.NewGCM(block)
	if err != nil {
		return nil, access.ErrUnavailable
	}
	return result, nil
}

// Key paths are protected operator inputs, never a value taken from ciphertext.
// Readers receive the overlap set before writers switch. write_legacy allows
// rolling out those readers without creating frames older binaries cannot read.
func NewPostgresRelayStoreWithKeyring(pool *pgxpool.Pool, path string, capacity int) (*PostgresRelayStore, error) {
	if pool == nil || capacity < 1 || capacity > 10000 {
		return nil, access.ErrUnavailable
	}
	data, err := protectedFile(path, 8192)
	if err != nil {
		return nil, err
	}
	var config relayKeyringConfig
	if httpapi.StrictObject(data, &config) != nil || config.Version != 1 || !relayKeyID.MatchString(config.Active) || len(config.Keys) < 1 || len(config.Keys) > 4 || config.Keys[config.Active] == "" || config.WriteLegacy && config.Legacy == "" {
		return nil, access.ErrUnavailable
	}
	store := &PostgresRelayStore{pool: pool, capacity: capacity, keyID: config.Active, keys: map[string]cipher.AEAD{}, writeLegacy: config.WriteLegacy}
	for id, path := range config.Keys {
		if !relayKeyID.MatchString(id) || !filepath.IsAbs(path) {
			return nil, access.ErrUnavailable
		}
		key, err := relayCipher(path)
		if err != nil {
			return nil, err
		}
		store.keys[id] = key
	}
	if config.Legacy != "" {
		if !filepath.IsAbs(config.Legacy) {
			return nil, access.ErrUnavailable
		}
		store.cipher, err = relayCipher(config.Legacy)
		if err != nil {
			return nil, err
		}
	}
	return store, nil
}

func relayHeader(id string) []byte {
	return append(append([]byte(relayEnvelopeMagic), byte(len(id))), []byte(id)...)
}
func relayAssociatedData(id string, header []byte) []byte {
	return append([]byte("maps-relay-v2:"+id+":"), header...)
}
func (s *PostgresRelayStore) encrypt(id string, plain []byte) ([]byte, error) {
	key, header, aad := s.cipher, []byte(nil), []byte("maps-relay-v1:"+id)
	if s.keyID != "" && !s.writeLegacy {
		key = s.keys[s.keyID]
		header = relayHeader(s.keyID)
		aad = relayAssociatedData(id, header)
	}
	if key == nil {
		return nil, access.ErrUnavailable
	}
	nonce := make([]byte, key.NonceSize())
	if _, err := rand.Read(nonce); err != nil {
		return nil, access.ErrUnavailable
	}
	prefix := append(header, nonce...)
	return key.Seal(prefix, nonce, plain, aad), nil
}
func (s *PostgresRelayStore) decrypt(id string, sealed []byte) ([]byte, error) {
	if len(sealed) > 16384 {
		return nil, access.ErrUnavailable
	}
	key, aad := s.cipher, []byte("maps-relay-v1:"+id)
	if bytes.HasPrefix(sealed, []byte(relayEnvelopeMagic)) {
		offset := len(relayEnvelopeMagic)
		if len(sealed) <= offset {
			return nil, access.ErrUnavailable
		}
		size := int(sealed[offset])
		end := offset + 1 + size
		if size < 1 || size > 64 || len(sealed) < end || !relayKeyID.Match(sealed[offset+1:end]) {
			return nil, access.ErrUnavailable
		}
		key = s.keys[string(sealed[offset+1:end])]
		aad = relayAssociatedData(id, sealed[:end])
		sealed = sealed[end:]
	}
	if key == nil || len(sealed) < key.NonceSize()+key.Overhead() {
		return nil, access.ErrUnavailable
	}
	plain, err := key.Open(nil, sealed[:key.NonceSize()], sealed[key.NonceSize():], aad)
	if err != nil {
		return nil, access.ErrUnavailable
	}
	return plain, nil
}

type RelayRewrapResult struct {
	Rewrapped int `json:"rewrapped"`
	Remaining int `json:"remaining"`
}

// Rewrap is one explicit bounded crypto-only transaction, after old writers have
// been drained. It never changes identity generation, activity, expiry or logout.
// Reads do not opportunistically rewrap: mixed active writers must not oscillate.
func (s *PostgresRelayStore) Rewrap(ctx context.Context, limit int) (RelayRewrapResult, error) {
	result := RelayRewrapResult{}
	if s.keyID == "" || s.writeLegacy || limit < 1 || limit > 32 {
		return result, access.ErrUnavailable
	}
	header := relayHeader(s.keyID)
	tx, err := s.pool.Begin(ctx)
	if err != nil {
		return result, access.ErrUnavailable
	}
	defer func() {
		cleanup, cancel := context.WithTimeout(context.Background(), javaCallLimit)
		defer cancel()
		_ = tx.Rollback(cleanup)
	}()
	if _, err = tx.Exec(ctx, `SET LOCAL lock_timeout='250ms'; SET LOCAL statement_timeout='500ms'`); err != nil {
		return result, access.ErrUnavailable
	}
	rows, err := tx.Query(ctx, `SELECT lookup_hash,generation,sealed FROM platform.browser_identity_relays WHERE retain_until>clock_timestamp() AND substring(sealed FROM 1 FOR $1)<>$2 ORDER BY lookup_hash LIMIT $3 FOR UPDATE SKIP LOCKED`, len(header), header, limit)
	if err != nil {
		return result, access.ErrUnavailable
	}
	type record struct {
		id, generation string
		sealed         []byte
	}
	records := []record{}
	for rows.Next() {
		var row record
		if rows.Scan(&row.id, &row.generation, &row.sealed) != nil {
			rows.Close()
			return result, access.ErrUnavailable
		}
		records = append(records, row)
	}
	err = rows.Err()
	rows.Close()
	if err != nil {
		return result, access.ErrUnavailable
	}
	for _, row := range records {
		state, err := s.open(row.id, row.generation, row.sealed)
		if err != nil {
			return RelayRewrapResult{}, err
		}
		sealed, err := s.seal(row.id, state)
		if err != nil {
			return RelayRewrapResult{}, err
		}
		tag, err := tx.Exec(ctx, `UPDATE platform.browser_identity_relays SET sealed=$3 WHERE lookup_hash=$1 AND generation=$2`, row.id, row.generation, sealed)
		if err != nil || tag.RowsAffected() != 1 {
			return RelayRewrapResult{}, access.ErrUnavailable
		}
		result.Rewrapped++
	}
	if tx.QueryRow(ctx, `SELECT count(*) FROM platform.browser_identity_relays WHERE retain_until>clock_timestamp() AND substring(sealed FROM 1 FOR $1)<>$2`, len(header), header).Scan(&result.Remaining) != nil || tx.Commit(ctx) != nil {
		return RelayRewrapResult{}, access.ErrUnavailable
	}
	return result, nil
}

func (a *JavaAdapter) RewrapRelays(ctx context.Context, limit int) (RelayRewrapResult, error) {
	store, ok := a.store.(*PostgresRelayStore)
	if !ok {
		return RelayRewrapResult{}, access.ErrUnavailable
	}
	return store.Rewrap(ctx, limit)
}
