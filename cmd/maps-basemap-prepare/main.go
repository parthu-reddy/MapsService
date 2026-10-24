// maps-basemap-prepare exports bounded, validated synthetic basemap inputs.
// It reuses the P04 validator without staging or publishing a database release.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"flag"
	"io"
	"mapsservice.local/maps/internal/ingestion"
	"os"
	"os/signal"
	"syscall"
	"time"
)

func run(args []string, out io.Writer) int {
	f := flag.NewFlagSet("maps-basemap-prepare", flag.ContinueOnError)
	f.SetOutput(io.Discard)
	var rootPath, manifestPath, configPath, release, output string
	f.StringVar(&rootPath, "root", "", "acquired object root")
	f.StringVar(&manifestPath, "manifest", "", "source manifest under root")
	f.StringVar(&configPath, "config", "", "OSM config under root")
	f.StringVar(&release, "release", "", "inactive candidate UUID")
	f.StringVar(&output, "output-root", "", "owned output root")
	fail := func(err error) int {
		i := &ingestion.Issue{Status: 503, Code: "INPUT_UNAVAILABLE", Field: "worker"}
		_ = errors.As(err, &i)
		_ = json.NewEncoder(out).Encode(map[string]any{"status": "rejected", "issue": i})
		return 1
	}
	if f.Parse(args) != nil || f.NArg() != 0 || rootPath == "" || manifestPath == "" || configPath == "" || output == "" || !ingestion.ReleaseID.MatchString(release) {
		return fail(&ingestion.Issue{Status: 400, Code: "INVALID_ARGUMENT", Field: "command"})
	}
	root, err := os.OpenRoot(rootPath)
	if err != nil {
		return fail(err)
	}
	defer root.Close()
	read := func(path string) ([]byte, error) {
		file, err := root.Open(path)
		if err != nil {
			return nil, err
		}
		defer file.Close()
		info, err := file.Stat()
		if err != nil || !info.Mode().IsRegular() {
			return nil, os.ErrInvalid
		}
		return io.ReadAll(io.LimitReader(file, ingestion.ManifestLimit+1))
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
	// No production adapter/admission gate exists for this source engineering tool.
	if !input.Source.Synthetic {
		return fail(&ingestion.Issue{Status: 422, Code: "SOURCE_NOT_ADMITTED", Field: "source"})
	}
	dest, err := os.OpenRoot(output)
	if err != nil {
		return fail(err)
	}
	defer dest.Close()
	bundle, err := ingestion.WriteOSMBundle(dest, release, input)
	if err != nil {
		return fail(err)
	}
	_ = json.NewEncoder(out).Encode(input.Summary(release, bundle))
	return 0
}

func main() { os.Exit(run(os.Args[1:], os.Stdout)) }
