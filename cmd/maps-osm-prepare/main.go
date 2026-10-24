// maps-osm-prepare validates acquired bounded OSM XML and stages inactive inputs.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"flag"
	"github.com/jackc/pgx/v5"
	"io"
	"mapsservice.local/maps/internal/ingestion"
	"os"
	"os/signal"
	"syscall"
	"time"
)

func run(args []string, out io.Writer) int {
	flags := flag.NewFlagSet("maps-osm-prepare", flag.ContinueOnError)
	flags.SetOutput(io.Discard)
	var rootPath, manifestPath, configPath, release, dsn, output string
	var insecure bool
	flags.StringVar(&rootPath, "root", "", "acquisition root")
	flags.StringVar(&manifestPath, "manifest", "", "P01 manifest under root")
	flags.StringVar(&configPath, "config", "", "transform config under root")
	flags.StringVar(&release, "release", "", "inactive candidate UUID")
	flags.StringVar(&dsn, "dsn-file", "", "private ingestion DSN file")
	flags.StringVar(&output, "output-root", "", "owned bundle output directory")
	flags.BoolVar(&insecure, "local-insecure", false, "local fixture only")
	fail := func(err error) int {
		i := &ingestion.Issue{Status: 503, Code: "STAGING_UNAVAILABLE", Field: "worker"}
		_ = errors.As(err, &i)
		_ = json.NewEncoder(out).Encode(map[string]any{"status": "rejected", "issue": i})
		return 1
	}
	if flags.Parse(args) != nil || flags.NArg() != 0 || rootPath == "" || output == "" || dsn == "" || !ingestion.ReleaseID.MatchString(release) {
		return fail(&ingestion.Issue{Status: 400, Code: "INVALID_ARGUMENT", Field: "command"})
	}
	root, err := os.OpenRoot(rootPath)
	if err != nil {
		return fail(err)
	}
	defer root.Close()
	read := func(path string) ([]byte, error) {
		f, e := root.Open(path)
		if e != nil {
			return nil, e
		}
		defer f.Close()
		info, e := f.Stat()
		if e != nil || !info.Mode().IsRegular() {
			return nil, os.ErrInvalid
		}
		return io.ReadAll(io.LimitReader(f, ingestion.ManifestLimit+1))
	}
	manifest, err := read(manifestPath)
	if err != nil {
		return fail(err)
	}
	config, err := read(configPath)
	if err != nil {
		return fail(err)
	}
	parent, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	ctx, cancel := context.WithTimeout(parent, 20*time.Second)
	defer cancel()
	input, err := ingestion.ValidateOSM(ctx, root, manifest, config)
	if err != nil {
		return fail(err)
	}
	dbcfg, err := readConfig(dsn, insecure)
	if err != nil {
		return fail(err)
	}
	conn, err := pgx.ConnectConfig(ctx, dbcfg)
	if err != nil {
		return fail(err)
	}
	defer func() {
		c, cancel := context.WithTimeout(context.Background(), time.Second)
		defer cancel()
		_ = conn.Close(c)
	}()
	// A validated export is still inactive. If staging fails, retain the bundle as
	// evidence; W05 owns job/checkpoint/orphan cleanup, not this preparation step.
	dest, err := os.OpenRoot(output)
	if err != nil {
		return fail(err)
	}
	defer dest.Close()
	bundle, err := ingestion.WriteOSMBundle(dest, release, input)
	if err != nil {
		return fail(err)
	}
	if err = ingestion.StageOSM(ctx, conn, release, input); err != nil {
		return fail(err)
	}
	_ = json.NewEncoder(out).Encode(input.Summary(release, bundle))
	return 0
}
func main() { os.Exit(run(os.Args[1:], os.Stdout)) }
