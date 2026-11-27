// maps-postal-graph builds an explicit bounded synthetic snapshot, never an
// active release. Actual source admission requires the separate release gate.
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
	"mapsservice.local/maps/internal/postalgraph"
)

func run(args []string, out io.Writer) int {
	f := flag.NewFlagSet("maps-postal-graph", flag.ContinueOnError)
	f.SetOutput(io.Discard)
	var release, dsn string
	var synthetic, insecure bool
	f.StringVar(&release, "release", "", "explicit inactive synthetic read snapshot UUID")
	f.StringVar(&dsn, "dsn-file", "", "private operator DSN file")
	f.BoolVar(&synthetic, "synthetic", false, "acknowledge engineering fixture scope")
	f.BoolVar(&insecure, "local-insecure", false, "owned local fixture only")
	fail := func(err error) int {
		code := "GRAPH_BUILD_UNAVAILABLE"
		var issue postalgraph.Issue
		if errors.As(err, &issue) {
			code = string(issue)
		}
		_ = json.NewEncoder(out).Encode(map[string]any{"status": "failed", "code": code, "production_admitted": false})
		return 1
	}
	if f.Parse(args) != nil || f.NArg() != 0 || !postalgraph.ValidRelease(release) || dsn == "" || !synthetic {
		return fail(postalgraph.Issue("INVALID_ARGUMENT"))
	}
	cfg, err := readConfig(dsn, insecure)
	if err != nil {
		return fail(err)
	}
	parent, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	ctx, cancel := context.WithTimeout(parent, 25*time.Second)
	defer cancel()
	conn, err := pgx.ConnectConfig(ctx, cfg)
	if err != nil {
		return fail(err)
	}
	defer func() {
		c, stop := context.WithTimeout(context.Background(), time.Second)
		defer stop()
		_ = conn.Close(c)
	}()
	r, err := postalgraph.Build(ctx, conn, release)
	if err != nil {
		return fail(err)
	}
	_ = json.NewEncoder(out).Encode(r)
	if r.Status != "built" {
		return 1
	}
	return 0
}
func main() { os.Exit(run(os.Args[1:], os.Stdout)) }
