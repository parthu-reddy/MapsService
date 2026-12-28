// maps-jobs is an operator-only inactive job command, not a public upload API.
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
	"mapsservice.local/maps/internal/jobs"
	"mapsservice.local/maps/internal/platform/database"
)

func run(args []string, out io.Writer) int {
	var state jobs.State
	reply := func(err error) int {
		var problem *ingestion.Issue
		if err != nil {
			problem = &ingestion.Issue{Status: 503, Code: "JOB_UNAVAILABLE", Field: "job"}
			_ = errors.As(err, &problem)
		}
		_ = json.NewEncoder(out).Encode(struct {
			State              jobs.State       `json:"state"`
			Issue              *ingestion.Issue `json:"issue,omitempty"`
			ProductionAdmitted bool             `json:"production_admitted"`
		}{state, problem, false})
		if err != nil {
			return 1
		}
		return 0
	}
	if len(args) == 0 {
		return reply(&ingestion.Issue{Status: 400, Code: "INVALID_ARGUMENT", Field: "command"})
	}
	f := flag.NewFlagSet("maps-jobs", flag.ContinueOnError)
	f.SetOutput(io.Discard)
	var c jobs.Config
	var dsnFile string
	var insecure bool
	var timeout time.Duration
	f.StringVar(&c.Workspace, "workspace", "", "private initialized job workspace")
	f.StringVar(&c.Owner, "owner", "", "operator workspace identity, not a credential")
	f.StringVar(&c.Release, "release", "", "inactive candidate UUID")
	f.StringVar(&c.SourceRoot, "root", "", "read-only acquired object root")
	f.StringVar(&c.Manifest, "manifest", "", "acquired manifest within root")
	f.StringVar(&c.Format, "format", "geojson", "explicit enabled adapter")
	f.StringVar(&c.Compression, "compression", "none", "none or gzip")
	f.Int64Var(&c.ScratchBytes, "scratch-bytes", jobs.DefaultScratch, "candidate scratch including checkpoint/history and atomic write overlap")
	f.IntVar(&c.Steps, "steps", 0, "pause after N newly accepted checkpoints, zero completes")
	f.StringVar(&dsnFile, "dsn-file", "", "private ingestion DSN file")
	f.BoolVar(&insecure, "local-insecure", false, "isolated local fixture database only")
	f.DurationVar(&timeout, "timeout", 20*time.Second, "overall worker deadline, at most 20s")
	f.DurationVar(&c.ParseTimeout, "parse-timeout", 5*time.Second, "parser deadline, at most 20s")
	if f.Parse(args[1:]) != nil || f.NArg() != 0 || c.Workspace == "" || c.Owner == "" || timeout <= 0 || timeout > 20*time.Second {
		return reply(&ingestion.Issue{Status: 400, Code: "INVALID_ARGUMENT", Field: "command"})
	}
	var err error
	switch args[0] {
	case "init":
		err = jobs.Init(c.Workspace, c.Owner)
	case "status":
		state, err = jobs.Inspect(c.Workspace, c.Owner, c.Release)
	case "cleanup":
		state, err = jobs.Cleanup(c.Workspace, c.Owner, c.Release)
	case "run":
		config, e := database.ToolConfig(dsnFile, "maps-jobs", insecure)
		if e != nil {
			return reply(e)
		}
		config.RuntimeParams["application_name"] = "maps-jobs"
		c.Connect = func(ctx context.Context) (*pgx.Conn, error) { return pgx.ConnectConfig(ctx, config) }
		parent, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
		defer stop()
		ctx, cancel := context.WithTimeout(parent, timeout)
		defer cancel()
		state, err = jobs.Run(ctx, c)
	default:
		err = &ingestion.Issue{Status: 400, Code: "INVALID_ARGUMENT", Field: "command"}
	}
	return reply(err)
}
func main() { os.Exit(run(os.Args[1:], os.Stdout)) }
