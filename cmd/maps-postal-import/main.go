// maps-postal-import builds an inactive candidate from explicit source adapters.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"flag"
	"io"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/ingestion"
)

func run(args []string, out io.Writer) int {
	flags := flag.NewFlagSet("maps-postal-import", flag.ContinueOnError)
	flags.SetOutput(io.Discard)
	var rootPath, release, dsn string
	var insecure bool
	paths := map[string]*string{}
	flags.StringVar(&rootPath, "root", "", "read-only acquisition root")
	flags.StringVar(&release, "release", "", "inactive candidate UUID")
	flags.StringVar(&dsn, "dsn-file", "", "private staging DSN file")
	flags.BoolVar(&insecure, "local-insecure", false, "isolated local fixture only")
	for _, role := range []string{"directory", "boundaries", "coverage"} {
		paths[role] = flags.String(role+"-manifest", "", "P01 manifest relative to root")
	}
	reply := func(counts ingestion.PostalCounts, err error) int {
		if err == nil {
			_ = json.NewEncoder(out).Encode(map[string]any{"status": "staged", "production_admitted": false, "counts": counts})
			return 0
		}
		issue := &ingestion.Issue{Status: 503, Code: "STAGING_UNAVAILABLE", Field: "worker"}
		_ = errors.As(err, &issue)
		_ = json.NewEncoder(out).Encode(map[string]any{"status": "rejected", "issue": issue})
		return 1
	}
	fail := func(err error) int { return reply(ingestion.PostalCounts{}, err) }
	if flags.Parse(args) != nil || flags.NArg() != 0 || rootPath == "" || dsn == "" || !ingestion.ReleaseID.MatchString(release) {
		return fail(&ingestion.Issue{Status: 400, Code: "INVALID_ARGUMENT", Field: "command"})
	}
	root, err := os.OpenRoot(rootPath)
	if err != nil {
		return fail(&ingestion.Issue{Status: 400, Code: "ROOT_UNAVAILABLE", Field: "root"})
	}
	defer root.Close()
	manifests := map[string]json.RawMessage{}
	for _, role := range []string{"directory", "boundaries", "coverage"} {
		f, e := root.Open(*paths[role])
		if e != nil {
			return fail(&ingestion.Issue{Status: 400, Code: "MANIFEST_UNAVAILABLE", Field: role})
		}
		info, e := f.Stat()
		if e != nil || !info.Mode().IsRegular() {
			_ = f.Close()
			return fail(&ingestion.Issue{Status: 400, Code: "INVALID_MANIFEST", Field: role})
		}
		raw, e := io.ReadAll(io.LimitReader(f, ingestion.ManifestLimit+1))
		_ = f.Close()
		if e != nil {
			return fail(e)
		}
		manifests[role] = raw
	}
	parent, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	ctx, cancel := context.WithTimeout(parent, 20*time.Second)
	defer cancel()
	candidate, err := ingestion.ValidatePostal(ctx, root, manifests)
	if err != nil {
		return fail(err)
	}
	config, err := readConfig(dsn, insecure)
	if err != nil {
		return fail(err)
	}
	conn, err := pgx.ConnectConfig(ctx, config)
	if err != nil {
		return fail(err)
	}
	defer func() {
		c, cancel := context.WithTimeout(context.Background(), time.Second)
		defer cancel()
		_ = conn.Close(c)
	}()
	counts, err := ingestion.StagePostal(ctx, conn, release, candidate)
	return reply(counts, err)
}
func main() { os.Exit(run(os.Args[1:], os.Stdout)) }
