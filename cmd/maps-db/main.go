// maps-db is an operator tool, never an HTTP endpoint or application-start hook.
package main

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"log/slog"
	"net/url"
	"os"
	"os/signal"
	"strings"
	"syscall"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/releasestartup"
)

func readConfig(path string, insecure bool) (*pgx.ConnConfig, error) {
	file, err := os.Open(path)
	if err != nil {
		return nil, fmt.Errorf("private DSN file unavailable")
	}
	defer file.Close()
	raw, err := io.ReadAll(io.LimitReader(file, 8193))
	if err != nil || len(raw) > 8192 {
		return nil, fmt.Errorf("private DSN file exceeds limit")
	}
	dsn := strings.TrimSuffix(string(raw), "\n")
	target, err := url.Parse(dsn)
	if err != nil || (target.Scheme != "postgres" && target.Scheme != "postgresql") || target.Hostname() == "" || target.User == nil || target.User.Username() == "" || target.Path == "" || target.Path == "/" || target.Fragment != "" {
		return nil, fmt.Errorf("explicit database URL required")
	}
	config, err := pgx.ParseConfig(dsn)
	if err != nil {
		return nil, fmt.Errorf("invalid private DSN")
	}
	if !insecure {
		if config.TLSConfig == nil || config.TLSConfig.InsecureSkipVerify || config.TLSConfig.ServerName == "" {
			return nil, fmt.Errorf("verified database TLS required")
		}
		for _, fallback := range config.Fallbacks {
			if fallback.TLSConfig == nil || fallback.TLSConfig.InsecureSkipVerify || fallback.TLSConfig.ServerName == "" {
				return nil, fmt.Errorf("unverified database fallback rejected")
			}
		}
	}
	config.ConnectTimeout = 3 * time.Second
	config.RuntimeParams["application_name"] = "maps-db"
	return config, nil
}

func run() int {
	flags := flag.NewFlagSet("maps-db", flag.ContinueOnError)
	flags.SetOutput(io.Discard)
	var dsnFile, policyPath, policySHA, nativePath, nativeSHA string
	var reserve uint64
	var insecure, synthetic bool
	flags.StringVar(&dsnFile, "dsn-file", "", "private file containing operator or migrator DSN")
	flags.BoolVar(&insecure, "local-insecure", false, "allow plaintext only in an isolated local fixture network")
	flags.BoolVar(&synthetic, "synthetic", false, "acknowledge synthetic-only fixtures in a dedicated development database")
	flags.StringVar(&policyPath, "retention-policy", "", "absolute operator policy file for inspect-only retention")
	flags.StringVar(&policySHA, "policy-sha256", "", "expected exact operator policy SHA256")
	flags.StringVar(&nativePath, "native-config", "", "optional canonical serving configuration for read-only file inventory")
	flags.StringVar(&nativeSHA, "native-config-sha256", "", "expected exact serving configuration SHA256")
	flags.Uint64Var(&reserve, "storage-reserve-bytes", 64<<20, "minimum measured available bytes on each configured filesystem")
	if flags.Parse(os.Args[1:]) != nil || flags.NArg() != 1 || dsnFile == "" {
		return 2
	}
	action := flags.Arg(0)
	if action != "bootstrap" && action != "migrate" && action != "fixtures" && action != "retention" && action != "schema-check" {
		return 2
	}
	reserveSet := false
	flags.Visit(func(f *flag.Flag) {
		if f.Name == "storage-reserve-bytes" {
			reserveSet = true
		}
	})
	if action != "retention" && (policyPath != "" || policySHA != "" || nativePath != "" || nativeSHA != "" || reserveSet) || nativePath == "" && (nativeSHA != "" || reserveSet) {
		return 2
	}
	if action == "retention" {
		return runRetention(dsnFile, insecure, synthetic, policyPath, policySHA, nativePath, nativeSHA, reserve)
	}
	fail := func() int { fmt.Println(`{"status":"failed","code":"DATABASE_COMMAND_FAILED"}`); return 1 }
	if action == "fixtures" && !synthetic {
		return fail()
	}
	config, err := readConfig(dsnFile, insecure)
	if err != nil {
		return fail()
	}
	parent, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	ctx, cancel := context.WithTimeout(parent, 45*time.Second)
	defer cancel()
	conn, err := pgx.ConnectConfig(ctx, config)
	if err != nil {
		return fail()
	}
	defer conn.Close(context.Background())
	result := database.Result{Action: action, Applied: []int{}}
	switch action {
	case "bootstrap":
		err = database.Bootstrap(ctx, conn)
	case "migrate":
		started := time.Now()
		result, err = database.Migrate(ctx, conn)
		if errors.Is(err, database.ErrSchemaCompatibility) {
			var entropy [16]byte
			_, _ = rand.Read(entropy[:])
			slog.Error("schema_contract_refused", "operation", "application_schema", "stage", "migration_fence", "run_id", hex.EncodeToString(entropy[:]), "duration_seconds", time.Since(started).Seconds(), "error_kind", "schema_or_consumer_unsupported")
		}
	case "fixtures":
		result, err = database.Fixtures(ctx, conn, synthetic)
	case "schema-check":
		started := time.Now()
		result, err = database.CheckSchema(ctx, conn)
		if err != nil {
			var entropy [16]byte
			_, _ = rand.Read(entropy[:])
			slog.New(slog.NewJSONHandler(os.Stderr, nil)).Error("schema_check_refused", "operation", "application_schema", "stage", "compatibility", "run_id", hex.EncodeToString(entropy[:]), "duration_seconds", time.Since(started).Seconds(), "error_kind", "schema_unsupported")
		}
	}
	if err != nil {
		return fail()
	}
	if json.NewEncoder(os.Stdout).Encode(result) != nil {
		return 1
	}
	return 0
}

func runRetention(dsn string, insecure, synthetic bool, path, expected, nativePath, nativeSHA string, reserve uint64) int {
	started := time.Now()
	var entropy [16]byte
	if _, err := rand.Read(entropy[:]); err != nil {
		return 1
	}
	runID := hex.EncodeToString(entropy[:])
	stage := "policy"
	fail := func() int {
		slog.New(slog.NewJSONHandler(os.Stderr, nil)).Error("retention_inspection_failed", "operation", "release_retention_inspection", "stage", stage, "run_id", runID, "duration_seconds", time.Since(started).Seconds(), "error_kind", "inspection_refused")
		fmt.Println(`{"status":"rejected","code":"RETENTION_INSPECTION_REFUSED"}`)
		return 1
	}
	if !synthetic {
		return fail()
	}
	p, rules, err := retentionPolicy(path, expected)
	if err != nil {
		return fail()
	}
	var native *nativeInspection
	if nativePath != "" {
		stage = "native_configuration"
		c, e := releasestartup.LoadPinned(nativePath, nativeSHA)
		if e != nil || reserve < 1<<20 || reserve > releasestartup.MaxNativeReserveBytes {
			return fail()
		}
		native = &nativeInspection{config: c, sha: nativeSHA, reserve: reserve}
	}
	stage = "database_configuration"
	config, err := readConfig(dsn, insecure)
	if err != nil {
		return fail()
	}
	if native != nil {
		stage = "native_private_files"
		native.private, err = retentionPrivateFiles(dsn, config)
		if err != nil || releasestartup.ValidateNativePrivateFiles(native.config, native.private) != nil {
			return fail()
		}
	}
	config.RuntimeParams["application_name"] = "maps-retention-inspect"
	parent, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	ctx, cancel := context.WithTimeout(parent, 10*time.Second)
	defer cancel()
	stage = "inventory"
	result, files, err := inspectRetention(ctx, config, rules, native)
	if err != nil {
		return fail()
	}
	stage = "receipt"
	if writeRetention(os.Stdout, p, expected, result, files, nativeSHA) != nil {
		return fail()
	}
	return 0
}

func main() { os.Exit(run()) }
