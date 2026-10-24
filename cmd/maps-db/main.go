// maps-db is an operator tool, never an HTTP endpoint or application-start hook.
package main

import (
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"net/url"
	"os"
	"os/signal"
	"strings"
	"syscall"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/platform/database"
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
	var dsnFile string
	var insecure, synthetic bool
	flags.StringVar(&dsnFile, "dsn-file", "", "private file containing operator or migrator DSN")
	flags.BoolVar(&insecure, "local-insecure", false, "allow plaintext only in an isolated local fixture network")
	flags.BoolVar(&synthetic, "synthetic", false, "acknowledge synthetic-only fixtures in a dedicated development database")
	if flags.Parse(os.Args[1:]) != nil || flags.NArg() != 1 || dsnFile == "" {
		return 2
	}
	action := flags.Arg(0)
	if action != "bootstrap" && action != "migrate" && action != "fixtures" {
		return 2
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
		result, err = database.Migrate(ctx, conn)
	case "fixtures":
		result, err = database.Fixtures(ctx, conn, synthetic)
	}
	if err != nil {
		return fail()
	}
	if json.NewEncoder(os.Stdout).Encode(result) != nil {
		return 1
	}
	return 0
}

func main() { os.Exit(run()) }
