// maps-ingest is an operator/worker command with no public HTTP endpoint.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"flag"
	"github.com/jackc/pgx/v5"
	"io"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/database"
	"os"
	"os/signal"
	"syscall"
	"time"
)

func run(args []string, out io.Writer) int {
	f := flag.NewFlagSet("maps-ingest", flag.ContinueOnError)
	f.SetOutput(io.Discard)
	var rootPath, manifestPath, format, compression, release, dsnFile string
	var insecure bool
	f.StringVar(&rootPath, "root", "", "acquired object root, read-only in worker")
	f.StringVar(&manifestPath, "manifest", "", "P01 manifest path within root")
	f.StringVar(&format, "format", "", "explicit geojson format")
	f.StringVar(&compression, "compression", "none", "none or gzip")
	f.StringVar(&release, "release", "", "inactive candidate UUID")
	f.StringVar(&dsnFile, "dsn-file", "", "private staging DSN file")
	f.BoolVar(&insecure, "local-insecure", false, "isolated local fixture database only")
	observed := ingestion.Observation{Stages: []string{}}
	reply := func(err error) int {
		if err == nil {
			_ = json.NewEncoder(out).Encode(struct {
				Status             string                `json:"status"`
				ProductionAdmitted bool                  `json:"production_admitted"`
				Observation        ingestion.Observation `json:"observation"`
			}{"staged", false, observed})
			return 0
		}
		i := &ingestion.Issue{Status: 503, Code: "STAGING_UNAVAILABLE", Field: "worker"}
		_ = errors.As(err, &i)
		_ = json.NewEncoder(out).Encode(struct {
			Status      string                `json:"status"`
			Issue       *ingestion.Issue      `json:"issue"`
			Observation ingestion.Observation `json:"observation"`
		}{"rejected", i, observed})
		return 1
	}
	if f.Parse(args) != nil || f.NArg() != 0 || rootPath == "" || manifestPath == "" || dsnFile == "" || !ingestion.ReleaseID.MatchString(release) {
		return reply(&ingestion.Issue{Status: 400, Code: "INVALID_ARGUMENT", Field: "command"})
	}
	root, err := os.OpenRoot(rootPath)
	if err != nil {
		return reply(&ingestion.Issue{Status: 400, Code: "ROOT_UNAVAILABLE", Field: "root"})
	}
	defer root.Close()
	file, err := root.Open(manifestPath)
	if err != nil {
		return reply(&ingestion.Issue{Status: 400, Code: "MANIFEST_UNAVAILABLE", Field: "manifest"})
	}
	defer file.Close()
	info, err := file.Stat()
	if err != nil || !info.Mode().IsRegular() {
		return reply(&ingestion.Issue{Status: 400, Code: "INVALID_MANIFEST", Field: "manifest"})
	}
	raw, err := io.ReadAll(io.LimitReader(file, ingestion.ManifestLimit+1))
	if err != nil {
		return reply(err)
	}
	parent, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	ctx, cancel := context.WithTimeout(parent, 20*time.Second)
	defer cancel()
	object, err := ingestion.Validate(ctx, root, raw, format, compression, &observed)
	if err != nil {
		return reply(err)
	}
	config, err := database.ToolConfig(dsnFile, "maps-ingest", insecure)
	if err != nil {
		return reply(err)
	}
	conn, err := pgx.ConnectConfig(ctx, config)
	if err != nil {
		return reply(err)
	}
	defer func() {
		cleanup, cancel := context.WithTimeout(context.Background(), time.Second)
		defer cancel()
		_ = conn.Close(cleanup)
	}()
	if err = ingestion.Stage(ctx, conn, release, object); err != nil {
		return reply(err)
	}
	observed.Stages = append(observed.Stages, "staged")
	return reply(nil)
}
func main() { os.Exit(run(os.Args[1:], os.Stdout)) }
