// Command maps-machine-credential is the operator procedure that rotates or
// revokes the internal export worker credential. It connects with an operator
// database login read from a private file, writes a new token once to a new
// private file and prints only digests, timestamps and counts.
//
//	maps-machine-credential rotate --database-file F --client UUID --lifetime 1h --overlap 5m --token-out FILE
//	maps-machine-credential revoke --database-file F --token-sha256 HEX
package main

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"log/slog"
	"os"
	"path/filepath"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/machinecredentials"
	"mapsservice.local/maps/internal/platform/runtimefile"
)

func main() { os.Exit(run(os.Args[1:])) }

func run(args []string) int {
	started := time.Now()
	var entropy [16]byte
	_, _ = rand.Read(entropy[:])
	runID := hex.EncodeToString(entropy[:])
	logger := slog.New(slog.NewJSONHandler(os.Stderr, nil))
	refuse := func(operation, stage string, err error) int {
		kind := "dependency_unavailable"
		switch {
		case errors.Is(err, machinecredentials.ErrInput):
			kind = "input_invalid"
		case errors.Is(err, machinecredentials.ErrNotFound):
			kind = "credential_not_found"
		case errors.Is(err, machinecredentials.ErrInactive):
			kind = "client_inactive"
		case errors.Is(err, context.DeadlineExceeded):
			kind = "context_unavailable"
		}
		logger.Error("machine_credential_refused", "operation", operation, "stage", stage, "run_id", runID, "duration_seconds", time.Since(started).Seconds(), "error_kind", kind)
		return 1
	}
	if len(args) < 1 || (args[0] != "rotate" && args[0] != "revoke") {
		return refuse("machine_credential", "arguments", machinecredentials.ErrInput)
	}
	operation := "machine_credential_" + args[0]
	flags := flag.NewFlagSet(args[0], flag.ContinueOnError)
	flags.SetOutput(os.Stderr)
	database := flags.String("database-file", "", "absolute private file holding the operator database URL")
	client := flags.String("client", "", "machine client id (rotate)")
	lifetime := flags.Duration("lifetime", time.Hour, "new credential lifetime (rotate)")
	overlap := flags.Duration("overlap", 5*time.Minute, "how long older credentials keep working (rotate)")
	tokenOut := flags.String("token-out", "", "absolute path of a new private file for the token (rotate)")
	tokenHash := flags.String("token-sha256", "", "SHA-256 of the credential to revoke (revoke)")
	if flags.Parse(args[1:]) != nil || flags.NArg() != 0 {
		return refuse(operation, "arguments", machinecredentials.ErrInput)
	}
	raw, err := runtimefile.Read(*database, 8192, true)
	if err != nil {
		return refuse(operation, "database_configuration", machinecredentials.ErrInput)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
	defer cancel()
	conn, err := pgx.Connect(ctx, strings.TrimSpace(string(raw)))
	clear(raw)
	if err != nil {
		return refuse(operation, "database_connect", err)
	}
	defer conn.Close(context.Background())
	var report any
	switch args[0] {
	case "rotate":
		out := filepath.Clean(*tokenOut)
		if !filepath.IsAbs(*tokenOut) || out != *tokenOut {
			return refuse(operation, "arguments", machinecredentials.ErrInput)
		}
		// Create the destination first, so a failed write never leaves a
		// credential issued whose only copy was lost.
		f, err := os.OpenFile(out, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0o600)
		if err != nil {
			return refuse(operation, "token_destination", machinecredentials.ErrInput)
		}
		token, rotation, err := machinecredentials.Rotate(ctx, conn, *client, *lifetime, *overlap)
		if err != nil {
			_ = f.Close()
			_ = os.Remove(out)
			return refuse(operation, "rotate", err)
		}
		_, werr := f.WriteString(token + "\n")
		cerr := f.Close()
		if werr != nil || cerr != nil {
			// The only copy is lost: end the new credential rather than leave it live.
			_ = os.Remove(out)
			_ = machinecredentials.Revoke(ctx, conn, rotation.TokenSHA256)
			return refuse(operation, "token_write", errors.New("write"))
		}
		report = rotation
	case "revoke":
		if err = machinecredentials.Revoke(ctx, conn, *tokenHash); err != nil {
			return refuse(operation, "revoke", err)
		}
		report = map[string]any{"token_sha256": *tokenHash, "revoked": true}
	}
	logger.Info("machine_credential_changed", "operation", operation, "stage", "commit", "run_id", runID, "duration_seconds", time.Since(started).Seconds())
	_ = json.NewEncoder(os.Stdout).Encode(report)
	return 0
}
