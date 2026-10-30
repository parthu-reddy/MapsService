package main

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"io"
	"os"
	"path/filepath"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/releasestartup"
)

func retentionPolicy(path, expected string) (releases.RetentionPolicy, releases.RetentionRules, error) {
	invalid := func() (releases.RetentionPolicy, releases.RetentionRules, error) {
		return releases.RetentionPolicy{}, releases.RetentionRules{}, releases.ErrInput
	}
	decoded, err := hex.DecodeString(expected)
	if err != nil || len(decoded) != 32 || hex.EncodeToString(decoded) != expected || !filepath.IsAbs(path) {
		return invalid()
	}
	resolved, err := filepath.EvalSymlinks(path)
	if err != nil || resolved != path {
		return invalid()
	}
	f, err := os.Open(path)
	if err != nil {
		return invalid()
	}
	defer f.Close()
	info, err := f.Stat()
	if err != nil || !info.Mode().IsRegular() || info.Size() < 1 || info.Size() > releases.MaxManifestBytes {
		return invalid()
	}
	raw, err := io.ReadAll(io.LimitReader(f, releases.MaxManifestBytes+1))
	if err != nil || len(raw) > releases.MaxManifestBytes {
		return invalid()
	}
	hash := sha256.Sum256(raw)
	if hex.EncodeToString(hash[:]) != expected {
		return invalid()
	}
	return releases.DecodeRetentionPolicy(raw)
}

type nativeInspection struct {
	config  releasestartup.Config
	sha     string
	reserve uint64
	private []string
}

func inspectRetention(ctx context.Context, config *pgx.ConnConfig, rules releases.RetentionRules, native *nativeInspection) (releases.RetentionInventory, *releasestartup.NativeInventory, error) {
	// Preserve the exact verified DSN/TLS configuration; no ambient PG settings
	// or second pool with different connection policy are consulted.
	pc, err := pgxpool.ParseConfig(config.ConnString())
	if err != nil {
		return releases.RetentionInventory{}, nil, releases.ErrInput
	}
	pc.ConnConfig = config.Copy()
	pc.MaxConns, pc.MinConns = 1, 0
	pc.MaxConnLifetime = time.Minute
	db, err := pgxpool.NewWithConfig(ctx, pc)
	if err != nil {
		return releases.RetentionInventory{}, nil, err
	}
	defer db.Close()
	var result releases.RetentionInventory
	var files *releasestartup.NativeInventory
	store := releases.Store{DB: db, Engineering: true}
	inspect := store.InspectRetention
	if native != nil {
		inspect = store.InspectRetentionWithSavedReferences
	}
	err = inspect(ctx, rules, func(ctx context.Context, out releases.RetentionInventory) error {
		result = out
		if native != nil {
			inventory, e := releasestartup.InspectNativeFiles(ctx, native.config, releasestartup.InventoryLimits{MaxFiles: 4096, MaxBytes: 256 << 20, ReserveBytes: native.reserve, PrivateFiles: native.private})
			if e != nil {
				return e
			}
			files = &inventory
		}
		return nil
	})
	return result, files, err
}

func writeRetention(out io.Writer, policy releases.RetentionPolicy, expected string, result releases.RetentionInventory, files *releasestartup.NativeInventory, configSHA string) error {
	return json.NewEncoder(out).Encode(struct {
		Status             string                          `json:"status"`
		PolicyID           string                          `json:"policy_id"`
		PolicySHA256       string                          `json:"policy_sha256"`
		Scope              string                          `json:"scope"`
		Inventory          releases.RetentionInventory     `json:"inventory"`
		NativeFiles        *releasestartup.NativeInventory `json:"native_files,omitempty"`
		NativeConfigSHA256 string                          `json:"native_config_sha256,omitempty"`
	}{"inspected", policy.ID, expected, "read_only_rollback_policy_inventory_not_deletion_eligibility", result, files, configSHA})
}
