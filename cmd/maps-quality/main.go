// maps-quality is an operator evidence tool; it cannot import or activate data.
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
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/quality"
)

func readBounded(root *os.Root, path string, limit int) ([]byte, error) {
	f, e := root.Open(path)
	if e != nil {
		return nil, e
	}
	defer f.Close()
	info, e := f.Stat()
	if e != nil || !info.Mode().IsRegular() {
		return nil, errors.New("regular input required")
	}
	raw, e := io.ReadAll(io.LimitReader(f, int64(limit)+1))
	if len(raw) > limit {
		return nil, &ingestion.Issue{Status: 413, Code: "PAYLOAD_TOO_LARGE", Field: "file"}
	}
	return raw, e
}
func run(args []string, out io.Writer) int {
	fail := func(err error) int {
		issue := &ingestion.Issue{Status: 503, Code: "QUALITY_UNAVAILABLE", Field: "worker"}
		_ = errors.As(err, &issue)
		_ = json.NewEncoder(out).Encode(map[string]any{"status": "rejected", "issue": issue})
		return 1
	}
	invalid := func() int { return fail(&ingestion.Issue{Status: 400, Code: "INVALID_ARGUMENT", Field: "command"}) }
	if len(args) == 0 {
		return invalid()
	}
	flags := flag.NewFlagSet("maps-quality", flag.ContinueOnError)
	flags.SetOutput(io.Discard)
	var rootPath, output, manifest, release, dsn, baseline, baselineSHA, reportPath, expected, decision, reviewer, reason string
	var insecure bool
	flags.StringVar(&rootPath, "root", "", "confined read-only input root")
	flags.StringVar(&output, "output-root", "", "existing owned report directory")
	switch args[0] {
	case "inspect":
		flags.StringVar(&manifest, "manifest", "", "P01 GeoJSON manifest relative to input root")
		flags.StringVar(&release, "release", "", "candidate UUID")
		flags.StringVar(&dsn, "dsn-file", "", "private DSN file")
		flags.BoolVar(&insecure, "local-insecure", false, "isolated local fixture only")
		flags.StringVar(&baseline, "baseline", "", "optional prior report relative to input root")
		flags.StringVar(&baselineSHA, "baseline-sha", "", "expected reviewed baseline report hash")
	case "review":
		flags.StringVar(&reportPath, "report", "", "report relative to input root")
		flags.StringVar(&expected, "expected-sha", "", "exact inspected report SHA-256")
		flags.StringVar(&decision, "decision", "", "approve or decline")
		flags.StringVar(&reviewer, "reviewer", "", "local operator audit identifier")
		flags.StringVar(&reason, "reason", "", "review reason")
	default:
		return invalid()
	}
	if flags.Parse(args[1:]) != nil || flags.NArg() != 0 || rootPath == "" || output == "" {
		return invalid()
	}
	root, err := os.OpenRoot(rootPath)
	if err != nil {
		return invalid()
	}
	defer root.Close()
	dest, err := os.OpenRoot(output)
	if err != nil {
		return invalid()
	}
	defer dest.Close()
	var artifact any
	var name string
	if args[0] == "review" {
		if reportPath == "" {
			return invalid()
		}
		raw, e := readBounded(root, reportPath, quality.ReportLimit)
		if e != nil {
			return fail(e)
		}
		d, e := quality.Review(raw, expected, decision, reviewer, reason)
		if e != nil {
			return fail(e)
		}
		artifact = d
		name = expected + ".decision.json"
	} else {
		if manifest == "" || dsn == "" || !ingestion.ReleaseID.MatchString(release) || (baseline == "") != (baselineSHA == "") {
			return invalid()
		}
		raw, e := readBounded(root, manifest, ingestion.ManifestLimit)
		if e != nil {
			return fail(e)
		}
		parent, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
		defer stop()
		ctx, cancel := context.WithTimeout(parent, 20*time.Second)
		defer cancel()
		obj, e := ingestion.Validate(ctx, root, raw, "geojson", "none", &ingestion.Observation{})
		if e != nil {
			return fail(e)
		}
		var before *quality.Report
		if baseline != "" {
			b, e := readBounded(root, baseline, quality.ReportLimit)
			if e != nil {
				return fail(e)
			}
			before, e = quality.DecodeReport(b, baselineSHA)
			if e != nil {
				return fail(e)
			}
		}
		config, e := database.ToolConfig(dsn, "maps-quality", insecure)
		if e != nil {
			return fail(e)
		}
		conn, e := pgx.ConnectConfig(ctx, config)
		if e != nil {
			return fail(e)
		}
		defer func() {
			c, cancel := context.WithTimeout(context.Background(), time.Second)
			defer cancel()
			_ = conn.Close(c)
		}()
		r, e := quality.Inspect(ctx, conn, release, obj, before, baselineSHA)
		if e != nil {
			return fail(e)
		}
		artifact = r
		name = release + ".quality.json"
	}
	raw, err := json.MarshalIndent(artifact, "", "  ")
	if err != nil {
		return fail(err)
	}
	raw = append(raw, '\n')
	if err = quality.WriteImmutable(dest, name, raw); err != nil {
		return fail(err)
	}
	_ = json.NewEncoder(out).Encode(map[string]any{"status": "recorded", "artifact": name, "sha256": digest.Hex(raw), "production_admitted": false})
	return 0
}
func main() { os.Exit(run(os.Args[1:], os.Stdout)) }
