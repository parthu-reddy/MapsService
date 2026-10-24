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

	"mapsservice.local/maps/internal/searchindex"
)

func run(ctx context.Context, args []string, out io.Writer) int {
	fail := func(err error) int {
		code := "INVALID_SEARCH_CANDIDATE"
		if errors.Is(err, searchindex.ErrUnavailable) {
			code = "SEARCH_UNAVAILABLE"
		}
		if errors.Is(err, searchindex.ErrStale) {
			code = "STALE_SEARCH_CONTEXT"
		}
		_ = json.NewEncoder(out).Encode(map[string]string{"status": "rejected", "code": code})
		return 1
	}
	if len(args) == 0 {
		return fail(searchindex.ErrInvalid)
	}
	flags := flag.NewFlagSet("maps-search-index", flag.ContinueOnError)
	flags.SetOutput(io.Discard)
	rootPath := flags.String("root", "", "owned inactive candidate root")
	acq := flags.String("acquired-root", "", "P04 acquired object root")
	expected := flags.String("expected-release", "", "required immutable index identity")
	if flags.Parse(args[1:]) != nil || flags.NArg() != 0 || *rootPath == "" {
		return fail(searchindex.ErrInvalid)
	}
	root, e := os.OpenRoot(*rootPath)
	if e != nil {
		return fail(e)
	}
	defer root.Close()
	var result any
	switch args[0] {
	case "prepare":
		a, err := os.OpenRoot(*acq)
		if err != nil {
			return fail(err)
		}
		defer a.Close()
		// Operator paths are fixed to prevent an accidental URL/import-source API.
		get := func(name string) ([]byte, error) {
			f, err := a.Open(name)
			if err != nil {
				return nil, err
			}
			defer f.Close()
			b, err := io.ReadAll(io.LimitReader(f, searchindex.MetadataLimit+1))
			if len(b) > searchindex.MetadataLimit {
				return nil, searchindex.ErrInvalid
			}
			return b, err
		}
		m, err := get("source-manifest.json")
		if err != nil {
			return fail(err)
		}
		c, err := get("osm-config.json")
		if err != nil {
			return fail(err)
		}
		cfg, err := get("config.json")
		if err != nil {
			return fail(err)
		}
		result, e = searchindex.Prepare(ctx, a, m, c, cfg, root)
	case "seal":
		result, e = searchindex.Seal(ctx, root)
	case "verify":
		result, e = searchindex.Verify(ctx, root)
	case "probe":
		result, e = searchindex.Probe(ctx, root, *expected)
	default:
		return fail(searchindex.ErrInvalid)
	}
	if e != nil {
		return fail(e)
	}
	_ = json.NewEncoder(out).Encode(result)
	return 0
}
func main() {
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	ctx, cancel := context.WithTimeout(ctx, 60*time.Second)
	defer cancel()
	os.Exit(run(ctx, os.Args[1:], os.Stdout))
}
